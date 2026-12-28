from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.core.cache import invalidate_event_cache
from app.models import Event, EventMetric, EventSource, RawItem
from app.services.supply.store import supply_metric_values

# 跨平台热度归一化：以每个平台近 7 天的最高原始热度为参照，换算成 0-100。
# 同一平台在比较窗口内使用同一个参照，所以 24h 增速仍保持原始热度的相对变化。
PLATFORM_PEAK_LOOKBACK_DAYS = 7


def lifecycle_phase(heat_growth: float, supply_growth: float, age_h: float) -> str:
    """根据增速和事件年龄判断生命周期阶段（第一版规则）。"""
    if heat_growth > 1.5 or (heat_growth > 0.5 and supply_growth > 1.5):
        return "爆发"
    if heat_growth > 0.15:
        return "上升"
    if heat_growth < -0.1:
        return "衰退"
    if age_h < 6:
        return "潜伏"
    return "长尾"


def _platform_peaks(db, now: datetime) -> dict[str, float]:
    rows = db.execute(
        select(RawItem.platform, func.max(RawItem.heat_value))
        .where(
            RawItem.fetched_at >= now - timedelta(days=PLATFORM_PEAK_LOOKBACK_DAYS),
            RawItem.fetched_at <= now,
        )
        .group_by(RawItem.platform)
    ).all()
    return {platform: float(peak) for platform, peak in rows if peak and peak > 0}


def _normalized_heat(item: RawItem, peaks: dict[str, float]) -> float:
    peak = peaks.get(item.platform) or 0.0
    if peak <= 0:
        return 0.0
    return 100.0 * (item.heat_value or 0.0) / peak


def _heat_between(
    items: list[RawItem],
    start: datetime,
    end: datetime,
    peaks: dict[str, float],
) -> float:
    vals = [
        _normalized_heat(item, peaks)
        for item in items
        if item.fetched_at and start <= item.fetched_at < end
    ]
    return max(vals) if vals else 0.0


def compute_metrics(db, now: datetime | None = None) -> int:
    """给每个事件算一份当前小时的指标快照，返回写入/更新的快照数。

    热度：各平台原始热度先按该平台近 7 天峰值归一化为 0-100，再取 24h 内最大值。
    供给：优先使用 SupplyWork 采样（近 24h 作品数、作者 HHI）；没有采样时回退到 RawItem 计数。
    BOI = (1 + 热度增速) / (1 + 供给增速) × (1 - 头部集中度)  —— 占位公式，后续在论文中正式定义。
    """
    now = now or datetime.utcnow()
    ts = now.replace(minute=0, second=0, microsecond=0)
    peaks = _platform_peaks(db, now)

    events = db.execute(select(Event)).scalars().all()
    written = 0

    for ev in events:
        if ev.first_seen_at and ev.first_seen_at > now:
            continue

        items = db.execute(
            select(RawItem)
            .join(EventSource, EventSource.raw_item_id == RawItem.id)
            .where(EventSource.event_id == ev.id)
        ).scalars().all()
        if not items:
            continue

        heat = _heat_between(
            items, now - timedelta(hours=24), now + timedelta(seconds=1), peaks
        )
        heat_prev = _heat_between(
            items, now - timedelta(hours=48), now - timedelta(hours=24), peaks
        )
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
        head_concentration: float | None = None

        supply_metric = supply_metric_values(db, ev.id, now)
        if supply_metric is not None:
            supply_24h = supply_metric["supply_24h"]
            supply_growth = supply_metric["supply_growth"]
            head_concentration = supply_metric["head_concentration"]

        head = head_concentration if head_concentration is not None else 0.5
        supply_denominator = 1 + supply_growth
        if supply_denominator <= 0:
            boi = 0.0
        else:
            boi = max(0.0, (1 + heat_growth) / supply_denominator * (1 - head))

        # 阶段判定（第一版规则）
        age_h = (now - ev.first_seen_at).total_seconds() / 3600 if ev.first_seen_at else 0
        phase = lifecycle_phase(heat_growth, supply_growth, age_h)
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
    invalidate_event_cache()
    return written
