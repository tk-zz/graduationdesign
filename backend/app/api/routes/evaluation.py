from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Account
from app.services.evaluate.backtest import evaluate_recommendations

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("")
def get_evaluation(
    account_id: int | None = None,
    horizon_hours: int = Query(24, ge=1, le=72),
    top_k: int = Query(4, ge=1, le=10),
    db: Session = Depends(get_db),
) -> dict:
    if account_id is None:
        account = db.execute(select(Account).order_by(Account.id)).scalars().first()
    else:
        account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="account not found")

    result = evaluate_recommendations(
        db,
        account,
        horizon_hours=horizon_hours,
        top_k=top_k,
    )
    return {
        "account_id": account.id,
        "account_name": account.name,
        **result,
    }
