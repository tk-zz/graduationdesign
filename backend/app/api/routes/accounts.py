from collections import Counter
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Account, AccountWork, utcnow
from app.services.clean.normalize import extract_keywords, normalize_title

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


class WorkIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    views: int = 0
    likes: int = 0
    published_at: datetime | None = None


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


def _work_dict(w: AccountWork) -> dict:
    return {
        "id": w.id,
        "account_id": w.account_id,
        "title": w.title,
        "views": w.views,
        "likes": w.likes,
        "published_at": w.published_at.isoformat() if w.published_at else None,
    }


def _derive_tags(titles: list[str]) -> list[str]:
    """从历史标题里抽一个轻量标签集；后续可替换成 LLM 抽取。"""
    counts: Counter[str] = Counter()
    for title in titles:
        for keyword in extract_keywords(title):
            keyword = keyword.strip()
            if 2 <= len(keyword) <= 16:
                counts[keyword] += 1
    return [keyword for keyword, _ in counts.most_common(8)]


def _refresh_derived_tags(db: Session, account: Account) -> list[str]:
    works = db.execute(
        select(AccountWork).where(AccountWork.account_id == account.id)
    ).scalars().all()
    tags = _derive_tags([work.title for work in works])
    profile = dict(account.profile_json or {})
    profile["derived_tags"] = tags
    account.profile_json = profile
    return tags


def _naive_utc(value: datetime | None) -> datetime:
    if value is None:
        return utcnow()
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _get_account(db: Session, account_id: int) -> Account:
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="account not found")
    return account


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
    return _dict(_get_account(db, account_id))


@router.put("/{account_id}")
def update_account(account_id: int, body: AccountPatch, db: Session = Depends(get_db)) -> dict:
    a = _get_account(db, account_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(a, k, v)
    db.commit()
    db.refresh(a)
    return _dict(a)


@router.get("/{account_id}/works")
def list_works(account_id: int, db: Session = Depends(get_db)) -> list[dict]:
    _get_account(db, account_id)
    works = db.execute(
        select(AccountWork)
        .where(AccountWork.account_id == account_id)
        .order_by(AccountWork.published_at.desc(), AccountWork.id.desc())
    ).scalars().all()
    return [_work_dict(work) for work in works]


@router.post("/{account_id}/works")
def add_works(
    account_id: int,
    body: list[WorkIn],
    db: Session = Depends(get_db),
) -> dict:
    account = _get_account(db, account_id)
    existing = {
        normalize_title(work.title)
        for work in db.execute(
            select(AccountWork).where(AccountWork.account_id == account_id)
        ).scalars().all()
    }
    added = 0
    skipped = 0
    for item in body:
        key = normalize_title(item.title)
        if not key or key in existing:
            skipped += 1
            continue
        existing.add(key)
        db.add(
            AccountWork(
                account_id=account_id,
                title=item.title.strip(),
                views=max(0, item.views),
                likes=max(0, item.likes),
                published_at=_naive_utc(item.published_at),
            )
        )
        added += 1

    db.flush()
    derived_tags = _refresh_derived_tags(db, account)
    db.commit()
    works = db.execute(
        select(AccountWork)
        .where(AccountWork.account_id == account_id)
        .order_by(AccountWork.published_at.desc(), AccountWork.id.desc())
    ).scalars().all()
    return {
        "added": added,
        "skipped": skipped,
        "derived_tags": derived_tags,
        "works": [_work_dict(work) for work in works],
    }


@router.delete("/{account_id}/works/{work_id}")
def delete_work(account_id: int, work_id: int, db: Session = Depends(get_db)) -> dict:
    account = _get_account(db, account_id)
    work = db.get(AccountWork, work_id)
    if work is None or work.account_id != account_id:
        raise HTTPException(status_code=404, detail="work not found")
    db.delete(work)
    db.flush()
    derived_tags = _refresh_derived_tags(db, account)
    db.commit()
    return {"deleted": work_id, "derived_tags": derived_tags}
