"""Admin-protected telephony endpoints. Live dialing is disabled until media is ready."""
from __future__ import annotations

import hmac
import os
from typing import Literal
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import TelephonyCall
from app.telephony.exotel import place_voice_ai_call, readiness

router = APIRouter(prefix="/telephony", tags=["telephony"])


class OutboundCallRequest(BaseModel):
    to_number: str = Field(pattern=r"^\+91[6-9]\d{9}$", description="Indian mobile number in +91 E.164 format")
    customer_name: str = Field(default="Customer", max_length=120)
    language: Literal["Kannada", "Hindi", "English"] = "Kannada"
    purpose: Literal["customer_requested_callback", "promotional"] = "customer_requested_callback"
    consent_confirmed: bool
    consent_reference: str = Field(min_length=4, max_length=120, description="CRM reference proving the customer's opt-in")
    campaign_id: str | None = Field(default=None, max_length=80)


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    expected = os.getenv("FURNICALL_ADMIN_TOKEN", "")
    if not expected:
        raise HTTPException(status_code=503, detail="FURNICALL_ADMIN_TOKEN is not configured.")
    if not x_admin_token or not hmac.compare_digest(x_admin_token, expected):
        raise HTTPException(status_code=401, detail="Invalid admin token.")


@router.get("/readiness")
def telephony_readiness():
    return readiness()


@router.post("/outbound", dependencies=[Depends(require_admin)])
async def outbound_call(payload: OutboundCallRequest, db: Session = Depends(get_db)):
    if not payload.consent_confirmed:
        raise HTTPException(status_code=422, detail="Explicit customer consent is required before placing an outbound call.")

    if payload.purpose == "promotional":
        required = (
            os.getenv("EXOTEL_DLT_REGISTERED", "false").lower() == "true"
            and os.getenv("EXOTEL_DND_SCRUBBING_ENABLED", "false").lower() == "true"
            and bool(os.getenv("EXOTEL_PROMOTIONAL_CALLER_ID", "").strip())
            and os.getenv("EXOTEL_PROMOTIONAL_CALLS_ENABLED", "false").lower() == "true"
        )
        if not required:
            raise HTTPException(
                status_code=403,
                detail="Promotional dialing is disabled. Complete sender/telemarketer registration, DND preference scrubbing and provider-approved 140-series caller ID onboarding first.",
            )
        caller_id = os.getenv("EXOTEL_PROMOTIONAL_CALLER_ID", "").strip()
    else:
        caller_id = None

    result = await place_voice_ai_call(
        payload.to_number,
        purpose=payload.purpose,
        custom_field=f"fc:{payload.campaign_id or 'manual'}:{payload.consent_reference}",
        caller_id=caller_id,
    )
    call = TelephonyCall(
        provider="exotel",
        provider_call_id=result["provider_call_id"],
        phone=payload.to_number,
        customer_name=payload.customer_name,
        language=payload.language,
        purpose=payload.purpose,
        consent_reference=payload.consent_reference,
        status=result["status"],
        direction="outbound",
    )
    db.add(call)
    db.commit()
    db.refresh(call)
    return {"id": call.id, **result, "message": "Call request accepted by Exotel."}


@router.post("/exotel/status")
async def exotel_status(
    request: Request,
    token: str = Query(default=""),
    db: Session = Depends(get_db),
):
    expected = os.getenv("EXOTEL_STATUS_TOKEN", "")
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Invalid callback token.")

    raw = (await request.body()).decode("utf-8", errors="replace")
    form = {key: values[-1] for key, values in parse_qs(raw).items() if values}
    call_sid = form.get("CallSid") or form.get("call_sid")
    status = form.get("CallStatus") or form.get("Status") or form.get("status")
    if not call_sid or not status:
        return {"received": True, "updated": False, "reason": "missing_call_id_or_status"}

    call = db.query(TelephonyCall).filter(TelephonyCall.provider_call_id == call_sid).first()
    if call:
        call.status = status[:40]
        db.commit()
    return {"received": True, "updated": bool(call)}


@router.get("/calls", dependencies=[Depends(require_admin)])
def list_telephony_calls(db: Session = Depends(get_db)):
    rows = db.query(TelephonyCall).order_by(TelephonyCall.id.desc()).limit(100).all()
    return {"items": [
        {
            "id": row.id,
            "provider": row.provider,
            "provider_call_id": row.provider_call_id,
            "phone": row.phone,
            "customer_name": row.customer_name,
            "language": row.language,
            "purpose": row.purpose,
            "status": row.status,
            "direction": row.direction,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]}
