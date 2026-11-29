"""Sarvam Voice Agents CRM integration.

- Bearer-authenticated API tools are called by the Sarvam agent during a call.
- Signed webhook stores the final inbound interaction after the call.
Secrets are configured in the hosting environment, never committed.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.catalog import PRODUCTS
from app.db import get_db
from app.models import Lead, SarvamInteraction

router = APIRouter(prefix="/integrations/sarvam", tags=["sarvam-crm"])


def require_sarvam_tool_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("SARVAM_CRM_API_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Sarvam CRM API token is not configured.")
    supplied = (authorization or "").removeprefix("Bearer ").strip()
    if not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid integration token.")


class ProductSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=120)


class LeadUpsertRequest(BaseModel):
    phone: str = Field(pattern=r"^\+?[1-9]\d{7,14}$")
    name: str = Field(default="Customer", max_length=120)
    language: str = Field(default="English", max_length=20)
    product_interest: str = Field(default="Not specified", max_length=120)
    budget: str = Field(default="Not specified", max_length=80)
    notes: str = Field(default="", max_length=2000)
    status: str = Field(default="warm", pattern=r"^(new|warm|hot|cold|converted)$")
    interaction_id: str | None = Field(default=None, max_length=160)


def _normalise_transcript(value: Any) -> str:
    if not isinstance(value, list):
        return ""
    turns: list[str] = []
    for item in value[:1000]:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role", "unknown"))[:20]
        text = item.get("en_text") or item.get("indic_text") or item.get("text") or ""
        if text:
            turns.append(f"{role}: {str(text)[:4000]}")
    return "\n".join(turns)[:50000]


@router.post("/tools/product-search", dependencies=[Depends(require_sarvam_tool_token)])
def product_search(payload: ProductSearchRequest):
    """Search the current furniture catalogue for the voice agent."""
    query = payload.query.casefold().strip()
    terms = [term for term in query.split() if len(term) > 1]
    matches = []
    for product in PRODUCTS:
        haystack = " ".join(str(product.get(key, "")) for key in ("id", "name", "category", "description")).casefold()
        if query in haystack or (terms and all(term in haystack for term in terms)):
            matches.append(product)
    return {"items": matches[:10], "count": len(matches[:10]), "currency": "INR"}


@router.post("/tools/lead-upsert", dependencies=[Depends(require_sarvam_tool_token)])
def lead_upsert(payload: LeadUpsertRequest, db: Session = Depends(get_db)):
    """Create or update a CRM lead using the caller's E.164 phone number."""
    lead = db.query(Lead).filter(Lead.phone == payload.phone).order_by(Lead.id.desc()).first()
    created = lead is None
    if lead is None:
        lead = Lead(phone=payload.phone, source="sarvam-inbound")
        db.add(lead)

    lead.name = payload.name.strip() or "Customer"
    lead.language = payload.language
    lead.product_interest = payload.product_interest
    lead.budget = payload.budget
    lead.status = payload.status
    lead.notes = payload.notes
    lead.source = "sarvam-inbound"
    db.commit()
    db.refresh(lead)
    return {
        "success": True,
        "created": created,
        "lead_id": lead.id,
        "name": lead.name,
        "phone": lead.phone,
        "message": "Lead saved to FurniCall CRM.",
    }


def _verify_sarvam_signature(secret: str, timestamp: str, raw_body: bytes, signature: str) -> bool:
    try:
        sent_at = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(int(time.time()) - sent_at) > 300:
        return False
    digest = hmac.new(
        secret.encode("utf-8"),
        timestamp.encode("utf-8") + b"." + raw_body,
        hashlib.sha256,
    ).hexdigest()
    expected = f"sha256={digest}"
    return hmac.compare_digest(expected, signature.strip())


@router.post("/webhooks/call-ended")
async def sarvam_call_ended(request: Request, db: Session = Depends(get_db)):
    """Persist Sarvam inbound call results. Requires a saved, signed Sarvam webhook."""
    secret = os.getenv("SARVAM_WEBHOOK_SIGNING_SECRET", "").strip()
    if not secret:
        raise HTTPException(status_code=503, detail="Sarvam webhook signing secret is not configured.")

    timestamp = request.headers.get("Sarvam-Timestamp", "")
    signature = request.headers.get("Sarvam-Signature", "")
    raw_body = await request.body()
    if not _verify_sarvam_signature(secret, timestamp, raw_body, signature):
        raise HTTPException(status_code=401, detail="Invalid or expired Sarvam webhook signature.")

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Webhook body must be valid JSON.") from exc

    interaction_id = str(payload.get("interaction_id") or "").strip()
    phone = str(payload.get("user_phone_number") or "").strip()
    if not interaction_id or not phone:
        raise HTTPException(status_code=422, detail="interaction_id and user_phone_number are required.")

    variables = payload.get("output_agent_variables") or payload.get("final_agent_variables") or {}
    if not isinstance(variables, dict):
        variables = {}
    transcript = _normalise_transcript(payload.get("interaction_transcript"))
    duration = max(0, min(int(float(payload.get("duration") or 0)), 86400))

    interaction = db.query(SarvamInteraction).filter(
        SarvamInteraction.interaction_id == interaction_id
    ).first()
    if interaction is None:
        interaction = SarvamInteraction(interaction_id=interaction_id, phone=phone)
        db.add(interaction)

    interaction.phone = phone
    interaction.agent_phone_number = str(payload.get("agent_phone_number") or "")[:32]
    interaction.deployment_id = str(payload.get("deployment_id") or "")[:120]
    interaction.app_id = str(payload.get("app_id") or "")[:120]
    interaction.duration_seconds = duration
    interaction.transcript = transcript
    interaction.agent_variables = json.dumps(variables, ensure_ascii=False)[:20000]
    interaction.started_at = str(payload.get("start_datetime") or "")[:64]
    interaction.ended_at = str(payload.get("end_datetime") or "")[:64]
    interaction.status = str(variables.get("call_outcome") or variables.get("call_disposition") or "completed")[:40]

    # If the agent collected qualified lead details, sync them automatically.
    name = str(variables.get("customer_name") or variables.get("name") or "").strip()
    interest = str(variables.get("product_interest") or variables.get("product") or "").strip()
    if name or interest:
        lead = db.query(Lead).filter(Lead.phone == phone).order_by(Lead.id.desc()).first()
        if lead is None:
            lead = Lead(phone=phone, source="sarvam-inbound")
            db.add(lead)
        lead.name = name[:120] if name else lead.name
        lead.language = str(variables.get("language") or "English")[:20]
        lead.product_interest = interest[:120] if interest else lead.product_interest
        lead.budget = str(variables.get("budget") or lead.budget)[:80]
        lead.status = str(variables.get("lead_status") or "warm")[:20]
        lead.notes = (str(variables.get("notes") or "") + ("\n" + transcript if transcript else ""))[:10000]
        lead.source = "sarvam-inbound"

    db.commit()
    return {"received": True, "saved": True, "interaction_id": interaction_id}
