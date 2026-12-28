from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Feedback, Plan, Recommendation
from app.services.generate.service import generate_plan

router = APIRouter(prefix="/api/plans", tags=["plans"])


class PlanIn(BaseModel):
    recommendation_id: int


class FeedbackIn(BaseModel):
    action: Literal["accept", "reject", "favorite"]
    note: str | None = None


def _feedback_dict(f: Feedback) -> dict:
    return {
        "id": f.id,
        "plan_id": f.plan_id,
        "action": f.action,
        "note": f.note,
        "created_at": f.created_at.isoformat() if f.created_at else None,
    }


def _dict(db: Session, p: Plan) -> dict:
    rec = db.get(Recommendation, p.recommendation_id)
    feedback = db.execute(
        select(Feedback).where(Feedback.plan_id == p.id).order_by(Feedback.id)
    ).scalars().all()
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
        "citations": (p.evidence or {}).get("citations", []),
        "evidence_ids": (p.evidence or {}).get("evidence_ids", []),
        "model": p.model,
        "prompt_version": p.prompt_version,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "feedback": [_feedback_dict(f) for f in feedback],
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


@router.post("/{plan_id}/feedback")
def create_feedback(
    plan_id: int,
    body: FeedbackIn,
    db: Session = Depends(get_db),
) -> dict:
    if db.get(Plan, plan_id) is None:
        raise HTTPException(status_code=404, detail="plan not found")
    feedback = Feedback(plan_id=plan_id, action=body.action, note=body.note)
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return _feedback_dict(feedback)


@router.get("/{plan_id}/feedback")
def list_feedback(plan_id: int, db: Session = Depends(get_db)) -> list[dict]:
    if db.get(Plan, plan_id) is None:
        raise HTTPException(status_code=404, detail="plan not found")
    rows = db.execute(
        select(Feedback).where(Feedback.plan_id == plan_id).order_by(Feedback.id)
    ).scalars().all()
    return [_feedback_dict(f) for f in rows]
