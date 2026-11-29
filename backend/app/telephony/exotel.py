"""Exotel Connect Voice AI adapter.

This module only places calls after the realtime media bridge has been deployed
and explicitly enabled. It never exposes provider credentials to API responses.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import httpx
from fastapi import HTTPException


@dataclass(frozen=True)
class ExotelConfig:
    account_sid: str
    api_key: str
    api_token: str
    caller_id: str
    stream_url: str
    status_token: str
    media_ready: bool
    base_url: str = "https://api.in.exotel.com"

    @classmethod
    def from_env(cls) -> "ExotelConfig":
        return cls(
            account_sid=os.getenv("EXOTEL_ACCOUNT_SID", "").strip(),
            api_key=os.getenv("EXOTEL_API_KEY", "").strip(),
            api_token=os.getenv("EXOTEL_API_TOKEN", "").strip(),
            caller_id=os.getenv("EXOTEL_CALLER_ID", "").strip(),
            stream_url=os.getenv("EXOTEL_STREAM_URL", "").strip(),
            status_token=os.getenv("EXOTEL_STATUS_TOKEN", "").strip(),
            media_ready=os.getenv("EXOTEL_MEDIA_READY", "false").lower() == "true",
        )

    @property
    def credentials_ready(self) -> bool:
        return all((self.account_sid, self.api_key, self.api_token, self.caller_id))

    @property
    def can_place_calls(self) -> bool:
        return self.credentials_ready and bool(self.stream_url) and self.media_ready


def readiness() -> dict:
    cfg = ExotelConfig.from_env()
    return {
        "provider": "exotel",
        "credentials_configured": cfg.credentials_ready,
        "media_bridge_configured": bool(cfg.stream_url),
        "media_bridge_enabled": cfg.media_ready,
        "outbound_ready": cfg.can_place_calls,
        "inbound_setup": "Configure the ExoPhone incoming route to an App Bazaar Voicebot flow using the same secure WebSocket URL, or use ExoML/AgentStream.",
        "note": "No calls are placed by the readiness endpoint.",
    }


async def place_voice_ai_call(
    to_number: str,
    *,
    purpose: str,
    custom_field: str,
    caller_id: str | None = None,
) -> dict:
    cfg = ExotelConfig.from_env()
    if not cfg.can_place_calls:
        raise HTTPException(
            status_code=409,
            detail="Telephony is not call-ready. Configure Exotel credentials and deploy/test the bidirectional media bridge before enabling live calls. No call was placed.",
        )
    if not cfg.status_token:
        raise HTTPException(status_code=503, detail="EXOTEL_STATUS_TOKEN is not configured.")

    callback = os.getenv("EXOTEL_STATUS_CALLBACK_URL", "").strip()
    if not callback:
        raise HTTPException(status_code=503, detail="EXOTEL_STATUS_CALLBACK_URL is not configured.")

    data = {
        "From": to_number,
        "CallerId": caller_id or cfg.caller_id,
        "StreamUrl": cfg.stream_url,
        "StreamType": "bidirectional",
        "TimeLimit": str(min(max(int(os.getenv("EXOTEL_MAX_CALL_SECONDS", "600")), 1), 14400)),
        "CustomField": custom_field[:128],
        "StatusCallback": f"{callback}?token={cfg.status_token}",
        "StatusCallbackEvents[]": "terminal",
    }
    url = f"{cfg.base_url}/v1/Accounts/{cfg.account_sid}/Calls/connect"
    try:
        async with httpx.AsyncClient(
            auth=(cfg.api_key, cfg.api_token), timeout=20.0
        ) as client:
            response = await client.post(url, files=[(key, (None, value)) for key, value in data.items()])
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPStatusError as exc:
        # Do not return provider response bodies: they may contain account details.
        raise HTTPException(
            status_code=502,
            detail=f"Exotel rejected the call request (HTTP {exc.response.status_code}). Check provider account, caller ID and API permissions.",
        ) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not reach Exotel or parse its response. No successful call was confirmed.",
        ) from exc

    call = payload.get("Call") or {}
    if not call.get("Sid"):
        raise HTTPException(status_code=502, detail="Exotel response did not contain a call ID.")
    return {
        "provider": "exotel",
        "provider_call_id": call.get("Sid"),
        "status": call.get("Status", "queued"),
        "direction": call.get("Direction", "outbound-api"),
        "purpose": purpose,
    }
