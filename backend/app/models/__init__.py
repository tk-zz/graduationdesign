from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    # 统一使用"naive UTC"，避免 SQLite 读回来后带/不带时区不一致
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RawItem(Base):
    """原始条目：每抓一次写一行，带 fetched_at。"""

    __tablename__ = "raw_item"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    url: Mapped[str | None] = mapped_column(String(512), default=None)
    rank: Mapped[int | None] = mapped_column(Integer, default=None)
    heat_value: Mapped[float | None] = mapped_column(Float, default=None)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    raw_json: Mapped[dict] = mapped_column(JSON, default=dict)


class Event(Base):
    """竞品/热点事件：聚合后的决策单位。"""

    __tablename__ = "event"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    summary: Mapped[str | None] = mapped_column(Text, default=None)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary, default=None)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    phase: Mapped[str] = mapped_column(String(16), default="潜伏")

    sources: Mapped[list["EventSource"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    metrics: Mapped[list["EventMetric"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class EventSource(Base):
    __tablename__ = "event_source"
    __table_args__ = (UniqueConstraint("event_id", "raw_item_id", name="uq_event_source"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("event.id", ondelete="CASCADE"), index=True
    )
    raw_item_id: Mapped[int] = mapped_column(
        ForeignKey("raw_item.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(32))
    is_representative: Mapped[bool] = mapped_column(Boolean, default=False)

    event: Mapped[Event] = relationship(back_populates="sources")


class EventMetric(Base):
    """事件指标快照：每个事件每小时一行。"""

    __tablename__ = "event_metric"
    __table_args__ = (UniqueConstraint("event_id", "ts", name="uq_event_metric_ts"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("event.id", ondelete="CASCADE"), index=True
    )
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    heat: Mapped[float] = mapped_column(Float, default=0)
    heat_growth_24h: Mapped[float] = mapped_column(Float, default=0)
    acceleration: Mapped[float] = mapped_column(Float, default=0)
    supply_24h: Mapped[int] = mapped_column(Integer, default=0)
    supply_growth: Mapped[float] = mapped_column(Float, default=0)
    head_concentration: Mapped[float | None] = mapped_column(Float, default=None)
    boi: Mapped[float] = mapped_column(Float, default=0)

    event: Mapped[Event] = relationship(back_populates="metrics")


class Account(Base):
    __tablename__ = "account"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    domain: Mapped[str] = mapped_column(String(128))
    formats: Mapped[list] = mapped_column(JSON, default=list)
    duration_s: Mapped[str | None] = mapped_column(String(32), default=None)
    posting_window: Mapped[str | None] = mapped_column(String(32), default=None)
    followers: Mapped[int] = mapped_column(BigInteger, default=0)
    avg_views: Mapped[int] = mapped_column(BigInteger, default=0)
    profile_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    works: Mapped[list["AccountWork"]] = relationship(
        back_populates="account", cascade="all, delete-orphan"
    )


class AccountWork(Base):
    __tablename__ = "account_work"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    views: Mapped[int] = mapped_column(BigInteger, default=0)
    likes: Mapped[int] = mapped_column(BigInteger, default=0)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    account: Mapped[Account] = relationship(back_populates="works")


class Recommendation(Base):
    __tablename__ = "recommendation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String(36), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    event_id: Mapped[int] = mapped_column(ForeignKey("event.id", ondelete="CASCADE"))
    rank: Mapped[int] = mapped_column(Integer, default=0)
    score: Mapped[float] = mapped_column(Float, default=0)
    sub_scores: Mapped[dict] = mapped_column(JSON, default=dict)
    reason: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Plan(Base):
    __tablename__ = "plan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendation.id", ondelete="CASCADE"), index=True
    )
    titles: Mapped[list] = mapped_column(JSON, default=list)
    angle: Mapped[str | None] = mapped_column(Text, default=None)
    hook: Mapped[str | None] = mapped_column(Text, default=None)
    storyboard: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict)
    quality: Mapped[dict] = mapped_column(JSON, default=dict)
    risk: Mapped[list] = mapped_column(JSON, default=list)
    model: Mapped[str | None] = mapped_column(String(64), default=None)
    prompt_version: Mapped[str | None] = mapped_column(String(32), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(
        ForeignKey("plan.id", ondelete="CASCADE"), index=True
    )
    action: Mapped[str] = mapped_column(String(32))
    note: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CollectLog(Base):
    __tablename__ = "collect_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(16), default="ok")
    raw_items: Mapped[int] = mapped_column(Integer, default=0)
    new_events: Mapped[int] = mapped_column(Integer, default=0)
    metrics: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SupplyWork(Base):
    """供给侧作品：目前来自 B 站公开搜索的采样结果，用于展示和后续指标接入。"""

    __tablename__ = "supply_work"
    __table_args__ = (
        UniqueConstraint("event_id", "platform", "bvid", name="uq_supply_work"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("event.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[str] = mapped_column(String(32), default="bilibili")
    bvid: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(512))
    author: Mapped[str] = mapped_column(String(128), default="")
    mid: Mapped[int] = mapped_column(BigInteger, default=0)
    play: Mapped[int] = mapped_column(BigInteger, default=0)
    like: Mapped[int] = mapped_column(BigInteger, default=0)
    pubdate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    url: Mapped[str | None] = mapped_column(String(512), default=None)
    query: Mapped[str | None] = mapped_column(String(255), default=None)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
