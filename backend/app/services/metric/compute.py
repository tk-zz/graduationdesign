from datetime import datetime, timedelta

from sqlalchemy import select

from app.models import Event, EventMetric, EventSource, RawItem


def _heat_between(items: list[RawItem], start: datetime, end: datetime) -> float:
    vals = [
        i.heat_value or 0
        for i in items
        if i.fetched_at and start <= i.fetched_at < end
    ]
    return max(vals) if vals else 0.0


def compute_metrics(db, now: datetime | None = None) -> int:
    """给每个事件算一份当前小时的指标快照，返回写入/更新的快照数。

    需求 ≈ 热度；供给 = 24h 内新增原始条目数；
    BOI = (1 + 热度增速) / (1 + 供给增速) × (1 - 头部集中度)  —— 占位公式，后续在论文中正式定义。
    """
    now = now or datetime.utcnow()
    ts = now.replace(minute=0, second=0, microsecond=0)

    events = db.execute(select(Event)).scalars().all()
    written = 0

    for ev in events:
        items = db.execute(
            select(RawItem)
            .join(EventSource, EventSource.raw_item_id == RawItem.id)
            .where(EventSource.event_id == ev.id)
        ).scalars().all()
        if not items:
            continue

        heat = _heat_between(items, now - timedelta(hours=24), now + timedelta(seconds=1))
        heat_prev = _heat_between(items, now - timedelta(hours=48), now - timedelta(hours=24))
        heat_growth = (heat - heat_prev) / heat_prev if heat_prev > 0 else 0.0

        supply_24h = len(
            [i for i in items if i.fetched_at and now - timedelta(hours=24) <= i.fetched_at <= now]
        )
        supply_prev = len(
            [
                i
                for i in items
                if i.fetched_at
                and now - timedelta(hours=48) <= i.fetched_at < now - timedelta(hours=24)
            ]
        )
        supply_growth = (supply_24h - supply_prev) / supply_prev if supply_prev > 0 else (
            1.0 if supply_24h > 0 else 0.0
        )

        head_concentration: float | None = None  # 需要创作者粒度的数据，暂缺
        head = head_concentration if head_concentration is not None else 0.5
        boi = max(0.0, (1 + heat_growth) / (1 + supply_growth) * (1 - head))

        # 阶段判定（第一版规则）
        age_h = (now - ev.first_seen_at).total_seconds() / 3600 if ev.first_seen_at else 0
        if heat_growth > 1.5 or (heat_growth > 0.5 and supply_growth > 1.5):
            phase = "爆发"
        elif heat_growth > 0.15:
            phase = "上升"
        elif heat_growth < -0.1:
            phase = "衰退"
        elif age_h < 6:
            phase = "潜伏"
        else:
            phase = "长尾"
        ev.phase = phase

        prev = db.execute(
            select(EventMetric)
            .where(EventMetric.event_id == ev.id, EventMetric.ts < ts)
            .order_by(EventMetric.ts.desc())
            .limit(1)
        ).scalar_one_or_none()
        acceleration = heat_growth - (prev.heat_growth_24h if prev else 0.0)

        metric = db.execute(
            select(EventMetric).where(EventMetric.event_id == ev.id, EventMetric.ts == ts)
        ).scalar_one_or_none()
        if metric is None:
            metric = EventMetric(event_id=ev.id, ts=ts)
            db.add(metric)
        metric.heat = heat
        metric.heat_growth_24h = heat_growth
        metric.acceleration = acceleration
        metric.supply_24h = supply_24h
        metric.supply_growth = supply_growth
        metric.head_concentration = head_concentration
        metric.boi = boi
        written += 1

    db.commit()
    return written
