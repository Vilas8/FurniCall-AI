from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import DemoCall
from app.schemas import CallCreate

router = APIRouter(tags=["calls"])

@router.get("/calls")
def list_calls(db: Session = Depends(get_db)):
    return {"items": [dict(id=x.id, direction=x.direction, customer=x.customer,
        language=x.language, outcome=x.outcome, transcript=x.transcript,
        duration_seconds=x.duration_seconds, created_at=x.created_at.isoformat())
        for x in db.query(DemoCall).order_by(DemoCall.id.desc()).all()]}

@router.post("/calls")
def create_call(payload: CallCreate, db: Session = Depends(get_db)):
    call = DemoCall(**payload.model_dump())
    db.add(call)
    db.commit()
    db.refresh(call)
    return {"id": call.id, "message": "Demo call saved", "call_type": "browser-simulation"}
