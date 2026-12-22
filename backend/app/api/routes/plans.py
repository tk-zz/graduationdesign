from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Plan, Recommendation
from app.services.generate.service import generate_plan

router = APIRouter(prefix="/api/plans", tags=["plans"])


class PlanIn(BaseModel):
    recommendation_id: int


def _dict(db: Session, p: Plan) -> dict:
    rec = db.get(Recommendation, p.recommendation_id)
    return {
        "id": p.id,
        "recommendation_id": p.recommendation_id,
        "event_id": rec.event_id if rec else None,
        "account_id": rec.account_id if rec else None,
        "titles": p.titles or [],
        "angle": p.angle,
        "hook": p.hook,
        "storyboard": p.storyboard or [],
        "evidence": p.evidence or {},
        "quality": p.quality or {},
        "risk": p.risk or [],
        "model": p.model,
        "prompt_version": p.prompt_version,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.post("")
def create_plan(body: PlanIn, db: Session = Depends(get_db)) -> dict:
    rec = db.get(Recommendation, body.recommendation_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="recommendation not found")
    return _dict(db, generate_plan(db, rec))


@router.get("/{plan_id}")
def get_plan(plan_id: int, db: Session = Depends(get_db)) -> dict:
    p = db.get(Plan, plan_id)
    if p is None:
        raise HTTPException(status_code=404, detail="plan not found")
    return _dict(db, p)
