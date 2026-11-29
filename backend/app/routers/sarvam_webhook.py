"""Sarvam Voice Agents inbound-call webhook and CRM sync."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import DemoCall, Lead, SarvamInteraction

router = APIRouter(prefix="/webhooks/sarvam", tags=["Sarvam CRM webhook"])


def _text(value: Any, default: str = "", limit: int = 500) -> str:
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return str(value).strip()[:limit] or default


def _first(mapping: dict[str, Any], *keys: str, default: str = "", limit: int = 500) -> str:
    for key in keys:
        value = mapping.get(key)
        if value is not None and str(value).strip():
            return _text(value, default=default, limit=limit)
    return default


def _verify_signature(secret: str, timestamp: str, raw_body: bytes, signature: str) -> bool:
    try:
        sent_at = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(time.time() - sent_at) > 300:
        return False
    digest = hmac.new(
        secret.encode("utf-8"),
        timestamp.encode("utf-8") + b"." + raw_body,
        hashlib.sha256,
    ).hexdigest()
    expected = f"sha256={digest}"
    return hmac.compare_digest(expected, signature.strip())


def _authenticate(
    raw_body: bytes,
    signature: str | None,
    timestamp: str | None,
    token: str,
) -> None:
    signing_secret = os.getenv("SARVAM_WEBHOOK_SIGNING_SECRET", "").strip()
    shared_token = os.getenv("SARVAM_WEBHOOK_TOKEN", "").strip()

    if signing_secret and signature and timestamp:
        if _verify_signature(signing_secret, timestamp, raw_body, signature):
            return
        raise HTTPException(status_code=401, detail="Invalid or expired Sarvam webhook signature.")

    if shared_token and token and hmac.compare_digest(shared_token, token):
        return

    raise HTTPException(
        status_code=401,
        detail="Webhook authentication failed. Configure a Sarvam signing secret or shared webhook token.",
    )


def _transcript_text(turns: Any) -> str:
    if not isinstance(turns, list):
        return ""
    lines: list[str] = []
    for turn in turns:
        if not isinstance(turn, dict):
            continue
        role = _text(turn.get("role"), default="unknown", limit=20).capitalize()
        english = _text(turn.get("en_text"), limit=2000)
        native = _text(turn.get("indic_text"), limit=2000)
        content = " / ".join(part for part in (english, native) if part)
        if content:
            lines.append(f"{role}: {content}")
    return "\n".join(lines)[:20000]


@router.post("/inbound")
async def receive_inbound_call(
    request: Request,
    token: str = Query(default=""),
    signature: str | None = Header(default=None, alias="Sarvam-Signature"),
    timestamp: str | None = Header(default=None, alias="Sarvam-Timestamp"),
    db: Session = Depends(get_db),
):
    """Receive a completed inbound Sarvam call and sync it into FurniCall CRM."""
    raw_body = await request.body()
    _authenticate(raw_body, signature, timestamp, token)

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Request body must be valid JSON.")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Webhook payload must be a JSON object.")

    interaction_id = _first(payload, "interaction_id", limit=160)
    phone = _first(payload, "user_phone_number", "phone", limit=32)
    if not interaction_id or not phone:
        raise HTTPException(status_code=422, detail="interaction_id and user_phone_number are required.")

    final_vars = payload.get("final_agent_variables")
    output_vars = payload.get("output_agent_variables")
    variables: dict[str, Any] = {}
    if isinstance(final_vars, dict):
        variables.update(final_vars)
    if isinstance(output_vars, dict):
        variables.update(output_vars)

    customer_name = _first(variables, "customer_name", "name", "full_name", default="Customer", limit=120)
    language = _first(variables, "language", "preferred_language", "call_language", default="English", limit=20)
    product = _first(variables, "product_interest", "interested_product", "product", "item", default="Not specified", limit=120)
    budget = _first(variables, "budget", "budget_range", "price_range", default="Not specified", limit=80)
    outcome = _first(variables, "call_outcome", "call_disposition", "outcome", default="completed", limit=40)
    follow_up = variables.get("follow_up_required", False)
    transcript = _transcript_text(payload.get("interaction_transcript"))
    duration = max(0, int(float(payload.get("duration") or 0)))

    existing = db.query(SarvamInteraction).filter(
        SarvamInteraction.interaction_id == interaction_id
    ).first()
    if existing:
        existing.phone = phone
        existing.customer_name = customer_name
        existing.language = language
        existing.product_interest = product
        existing.budget = budget
        existing.outcome = outcome
        existing.duration_seconds = duration
        existing.transcript = transcript
        existing.agent_variables = json.dumps(variables, ensure_ascii=False)
        existing.raw_payload = raw_body.decode("utf-8", errors="replace")
        db.commit()
        return {"received": True, "duplicate": True, "interaction_id": interaction_id, "crm_synced": True}

    interaction = SarvamInteraction(
        interaction_id=interaction_id,
        phone=phone,
        customer_name=customer_name,
        language=language,
        product_interest=product,
        budget=budget,
        outcome=outcome,
        duration_seconds=duration,
        transcript=transcript,
        agent_variables=json.dumps(variables, ensure_ascii=False),
        raw_payload=raw_body.decode("utf-8", errors="replace"),
    )
    db.add(interaction)

    # Keep the CRM lead current for repeat callers instead of creating duplicates.
    lead = db.query(Lead).filter(Lead.phone == phone).order_by(Lead.id.desc()).first()
    notes = f"Sarvam inbound call: {outcome}. Follow-up required: {bool(follow_up)}."
    if transcript:
        notes += f"\n\nTranscript:\n{transcript}"
    if lead:
        if customer_name != "Customer":
            lead.name = customer_name
        lead.language = language
        lead.product_interest = product
        lead.budget = budget
        lead.source = "sarvam-inbound"
        lead.notes = (lead.notes + "\n\n" + notes).strip()[-10000:]
        if follow_up:
            lead.status = "warm"
    else:
        lead = Lead(
            name=customer_name,
            phone=phone,
            language=language,
            product_interest=product,
            budget=budget,
            status="warm" if follow_up else "cold",
            notes=notes,
            source="sarvam-inbound",
        )
        db.add(lead)

    # Existing dashboard call-history endpoint reads DemoCall records.
    db.add(DemoCall(
        direction="inbound",
        customer=customer_name,
        language=language,
        outcome=outcome,
        transcript=transcript,
        duration_seconds=duration,
    ))
    db.commit()
    return {
        "received": True,
        "duplicate": False,
        "interaction_id": interaction_id,
        "crm_synced": True,
        "lead_id": lead.id,
    }
