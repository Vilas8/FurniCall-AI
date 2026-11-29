from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Lead
from app.schemas import LeadCreate

router = APIRouter(tags=["leads"])

@router.get("/leads")
def list_leads(db: Session = Depends(get_db)):
    return {"items": [dict(id=x.id, name=x.name, phone=x.phone, language=x.language,
        product_interest=x.product_interest, budget=x.budget, status=x.status,
        notes=x.notes, source=x.source, created_at=x.created_at.isoformat()) for x in db.query(Lead).order_by(Lead.id.desc()).all()]}

@router.post("/leads")
def create_lead(payload: LeadCreate, db: Session = Depends(get_db)):
    lead = Lead(**payload.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"id": lead.id, "message": "Lead saved"}
