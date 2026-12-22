from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Account

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


class AccountIn(BaseModel):
    name: str
    domain: str | None = None
    formats: list[str] = Field(default_factory=list)
    duration_s: int | None = None
    posting_window: str | None = None
    followers: int | None = None
    avg_views: int | None = None
    profile_json: dict = Field(default_factory=dict)


class AccountPatch(BaseModel):
    name: str | None = None
    domain: str | None = None
    formats: list[str] | None = None
    duration_s: int | None = None
    posting_window: str | None = None
    followers: int | None = None
    avg_views: int | None = None
    profile_json: dict | None = None


def _dict(a: Account) -> dict:
    return {
        "id": a.id,
        "name": a.name,
        "domain": a.domain,
        "formats": a.formats or [],
        "duration_s": a.duration_s,
        "posting_window": a.posting_window,
        "followers": a.followers,
        "avg_views": a.avg_views,
        "profile_json": a.profile_json or {},
    }


@router.get("")
def list_accounts(db: Session = Depends(get_db)) -> list[dict]:
    return [_dict(a) for a in db.execute(select(Account)).scalars().all()]


@router.post("")
def create_account(body: AccountIn, db: Session = Depends(get_db)) -> dict:
    a = Account(**body.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return _dict(a)


@router.get("/{account_id}")
def get_account(account_id: int, db: Session = Depends(get_db)) -> dict:
    a = db.get(Account, account_id)
    if a is None:
        raise HTTPException(status_code=404, detail="account not found")
    return _dict(a)


@router.put("/{account_id}")
def update_account(account_id: int, body: AccountPatch, db: Session = Depends(get_db)) -> dict:
    a = db.get(Account, account_id)
    if a is None:
        raise HTTPException(status_code=404, detail="account not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(a, k, v)
    db.commit()
    db.refresh(a)
    return _dict(a)
