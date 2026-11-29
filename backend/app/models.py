from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

def now_utc():
    return datetime.now(timezone.utc)

class Lead(Base):
    __tablename__ = "leads"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="Demo customer")
    phone: Mapped[str] = mapped_column(String(32), default="")
    language: Mapped[str] = mapped_column(String(20), default="English")
    product_interest: Mapped[str] = mapped_column(String(120), default="Not specified")
    budget: Mapped[str] = mapped_column(String(80), default="Not specified")
    status: Mapped[str] = mapped_column(String(20), default="warm")
    notes: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(20), default="browser-demo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

class DemoCall(Base):
    __tablename__ = "demo_calls"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    direction: Mapped[str] = mapped_column(String(20), default="inbound")
    customer: Mapped[str] = mapped_column(String(120), default="Demo customer")
    language: Mapped[str] = mapped_column(String(20), default="English")
    outcome: Mapped[str] = mapped_column(String(40), default="in-progress")
    transcript: Mapped[str] = mapped_column(Text, default="")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

class TelephonyCall(Base):
    __tablename__ = "telephony_calls"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(30), default="exotel")
    provider_call_id: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(20))
    customer_name: Mapped[str] = mapped_column(String(120), default="Customer")
    language: Mapped[str] = mapped_column(String(20), default="Kannada")
    purpose: Mapped[str] = mapped_column(String(40))
    consent_reference: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(40), default="queued")
    direction: Mapped[str] = mapped_column(String(20), default="outbound")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class CallConsent(Base):
    __tablename__ = "call_consents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    consent_reference: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(20), index=True)
    purpose: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(40))
    evidence_note: Mapped[str] = mapped_column(String(300), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)


class SarvamInteraction(Base):
    __tablename__ = "sarvam_interactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    interaction_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(32), index=True)
    agent_phone_number: Mapped[str] = mapped_column(String(32), default="")
    deployment_id: Mapped[str] = mapped_column(String(120), default="")
    app_id: Mapped[str] = mapped_column(String(120), default="")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(40), default="completed")
    transcript: Mapped[str] = mapped_column(Text, default="")
    agent_variables: Mapped[str] = mapped_column(Text, default="{}")
    started_at: Mapped[str] = mapped_column(String(64), default="")
    ended_at: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
