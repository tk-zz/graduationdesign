from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.serializers import rec_to_dict
from app.db.session import get_db
from app.models import Account, Event, Recommendation
from app.services.recommend.scoring import latest_metric, recommend_for_account

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


class RecommendIn(BaseModel):
    account_id: int
    top_k: int = 4


@router.post("")
def create_recommendations(body: RecommendIn, db: Session = Depends(get_db)) -> dict:
    account = db.get(Account, body.account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="account not found")
    recs = recommend_for_account(db, account, top_k=body.top_k)
    items = []
    for rec in recs:
        ev = db.get(Event, rec.event_id)
        items.append(rec_to_dict(db, rec, ev, latest_metric(db, ev.id)))
    return {"batch_id": recs[0].batch_id if recs else None, "items": items}


@router.get("")
def list_recommendations(
    account_id: int | None = None,
    limit: int = Query(4, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(Recommendation).order_by(Recommendation.id.desc())
    if account_id is not None:
        stmt = stmt.where(Recommendation.account_id == account_id)
    latest = db.execute(stmt.limit(1)).scalar_one_or_none()
    if latest is None:
        return {"batch_id": None, "items": []}
    recs = db.execute(
        select(Recommendation)
        .where(Recommendation.batch_id == latest.batch_id)
        .order_by(Recommendation.rank)
        .limit(limit)
    ).scalars().all()
    items = []
    for rec in recs:
        ev = db.get(Event, rec.event_id)
        items.append(rec_to_dict(db, rec, ev, latest_metric(db, ev.id)))
    return {"batch_id": latest.batch_id, "items": items}
