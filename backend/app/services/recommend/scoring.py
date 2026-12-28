import uuid
from datetime import datetime

from sqlalchemy import select

from app.models import Account, Event, EventMetric, Recommendation
from app.services.clean.normalize import normalize_title, similarity
from app.services.metric.compute import lifecycle_phase

# 权重之和 = 1：匹配 0.35 / 热度 0.20 / 新颖 0.20 / 时效 0.15 / 竞争 0.15 / 风险 -0.10
WEIGHTS = {
    "match": 0.35,
    "heat": 0.20,
    "novelty": 0.20,
    "timeliness": 0.15,
    "competition": -0.15,
    "risk": -0.10,
}
PHASE_TIMELINESS = {"潜伏": 85, "上升": 100, "爆发": 75, "衰退": 30, "长尾": 45}
RISK_WORDS = ["赌博", "色情", "暴力", "医疗", "投资", "贷款", "减肥药"]

MMR_LAMBDA = 0.2


def latest_metric(db, event_id: int, now: datetime | None = None) -> EventMetric | None:
    now = now or datetime.utcnow()
    return db.execute(
        select(EventMetric)
        .where(EventMetric.event_id == event_id, EventMetric.ts <= now)
        .order_by(EventMetric.ts.desc())
        .limit(1)
    ).scalar_one_or_none()


def _interests(account: Account) -> list[str]:
    tags: list[str] = []
    profile = account.profile_json or {}
    if isinstance(profile, dict):
        tags.extend(t for t in (profile.get("tags") or []) if isinstance(t, str))
        tags.extend(t for t in (profile.get("derived_tags") or []) if isinstance(t, str))
    if account.domain:
        tags.append(account.domain)
    tags.extend(t for t in (account.formats or []) if isinstance(t, str))
    return tags


def _match_score(title: str, interests: list[str]) -> float:
    norm_title = normalize_title(title)
    best = 0.0
    for tag in interests:
        norm_tag = normalize_title(tag)
        if not norm_tag:
            continue
        if norm_tag in norm_title:
            best = max(best, 100.0)
        else:
            best = max(best, similarity(tag, title) * 100.0)
    return round(min(100.0, best), 1)


def _phase_for(event: Event, metric: EventMetric | None, now: datetime | None = None) -> str:
    if metric is None:
        return event.phase or "长尾"
    now = now or datetime.utcnow()
    age_h = (
        (now - event.first_seen_at).total_seconds() / 3600
        if event.first_seen_at
        else 0.0
    )
    return lifecycle_phase(
        metric.heat_growth_24h or 0.0,
        metric.supply_growth or 0.0,
        age_h,
    )


def sub_scores(
    event: Event,
    metric: EventMetric | None,
    account: Account,
    now: datetime | None = None,
) -> dict:
    metric = metric or EventMetric()
    heat = metric.heat or 0.0
    heat_s = min(100.0, max(0.0, heat))
    supply = metric.supply_24h or 0
    novelty_s = max(0.0, 100.0 - min(100.0, supply / 50.0 * 100.0))
    head = metric.head_concentration if metric.head_concentration is not None else 0.5
    competition_s = head * 100.0
    timeliness_s = PHASE_TIMELINESS.get(_phase_for(event, metric, now), 45)
    text = f"{event.name} {event.summary or ''}"
    risk_s = 100.0 if any(w in text for w in RISK_WORDS) else 0.0
    scores = {
        "match": _match_score(event.name, _interests(account)),
        "heat": round(heat_s, 1),
        "novelty": round(novelty_s, 1),
        "competition": round(competition_s, 1),
        "timeliness": round(float(timeliness_s), 1),
        "risk": round(risk_s, 1),
    }
    scores["total"] = round(
        sum(WEIGHTS[k] * scores[k] for k in ("match", "heat", "novelty", "timeliness", "competition", "risk")),
        1,
    )
    return scores


def _reason(
    event: Event,
    metric: EventMetric | None,
    s: dict,
    now: datetime | None = None,
) -> str:
    phase = _phase_for(event, metric, now)
    if phase == "爆发" and s["match"] >= 70:
        gist = "匹配度高，但已进入爆发期，建议快速跟进"
    elif s["novelty"] >= 80 and s["competition"] < 40:
        gist = "低竞争长尾，适合养号，不适合冲量"
    elif s["match"] < 50:
        gist = "主题与账号定位匹配度偏低，建议只做二次剪辑"
    else:
        gist = "热度与匹配度均衡，具备较高可执行性"
    return (
        f"{gist}：匹配度 {s['match']:.0f} / 热度 {s['heat']:.0f} / "
        f"新颖度 {s['novelty']:.0f} / 竞争度 {s['competition']:.0f}"
    )


def recommend_for_account(
    db,
    account: Account,
    top_k: int = 4,
    now: datetime | None = None,
    persist: bool = True,
) -> list[Recommendation]:
    """给账号做一次选题排行：召回全部事件 → 打分 → MMR 去重 → 落库。

    now 可用于回溯评估：只使用该时刻之前已经出现的事件和指标快照；
    persist=False 时只返回临时 Recommendation 对象，不写入数据库。
    """
    now = now or datetime.utcnow()
    batch_id = uuid.uuid4().hex[:12]
    events = db.execute(
        select(Event).where(Event.first_seen_at <= now)
    ).scalars().all()
    candidates = []
    for ev in events:
        metric = latest_metric(db, ev.id, now)
        if metric is None:
            continue
        s = sub_scores(ev, metric, account, now)
        candidates.append((ev, metric, s))
    candidates.sort(key=lambda x: x[2]["total"], reverse=True)

    selected: list[tuple] = []
    remaining = candidates[:]
    while remaining and len(selected) < top_k:
        if not selected:
            pick = remaining.pop(0)
        else:
            def mmr(item):
                ev, _, s = item
                max_sim = max(similarity(ev.name, sev.name) for sev, _, _ in selected)
                return s["total"] - MMR_LAMBDA * max_sim * 100
            pick = max(remaining, key=mmr)
            remaining.remove(pick)
        selected.append(pick)

    out: list[Recommendation] = []
    for rank, (ev, metric, s) in enumerate(selected, start=1):
        rec = Recommendation(
            batch_id=batch_id,
            account_id=account.id,
            event_id=ev.id,
            rank=rank,
            score=s["total"],
            sub_scores=s,
            reason=_reason(ev, metric, s, now),
        )
        if persist:
            db.add(rec)
        out.append(rec)
    if persist:
        db.commit()
    return out
