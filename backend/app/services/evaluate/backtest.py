"""第一版回溯式离线评估。

在 as_of 时刻只用之前已经出现的事件和指标快照生成推荐，然后在 as_of+horizon
时刻检查后续热度，并与“纯热榜 top-k”基线比较。

已知限制：
- 事件聚合仍基于当前全量数据完成，事件名和聚类本身可能包含未来信息；
- 未来热度用固定整点快照，horizon 以小时为单位；
- “命中”暂定义为进入候选事件未来热度的前 25%。
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

from sqlalchemy import select

from app.models import Account, Event, EventMetric
from app.services.recommend.scoring import (
    latest_metric,
    recommend_for_account,
    sub_scores,
)


def _rows_at(db, at: datetime) -> list[tuple[Event, EventMetric]]:
    events = db.execute(select(Event).where(Event.first_seen_at <= at)).scalars().all()
    rows: list[tuple[Event, EventMetric]] = []
    for event in events:
        metric = latest_metric(db, event.id, at)
        if metric is not None:
            rows.append((event, metric))
    return rows


def _metric_at(db, event_id: int, ts: datetime) -> EventMetric | None:
    return db.execute(
        select(EventMetric).where(
            EventMetric.event_id == event_id,
            EventMetric.ts == ts,
        )
    ).scalar_one_or_none()


def evaluate_recommendations(
    db,
    account: Account,
    horizon_hours: int = 24,
    top_k: int = 4,
    now: datetime | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    now = now or datetime.utcnow()
    # 当前小时可能还在被实时写入，回溯只用到上一个整点为止的快照。
    cutoff = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
    ts_values = [
        ts
        for (ts,) in db.execute(
            select(EventMetric.ts).distinct().order_by(EventMetric.ts)
        ).all()
    ]
    as_of_values = []
    for ts in ts_values:
        future_ts = ts + timedelta(hours=horizon_hours)
        if future_ts > cutoff:
            continue
        if start is not None and ts < start:
            continue
        if end is not None and ts > end:
            continue
        as_of_values.append(ts)

    windows: list[dict] = []
    for as_of in as_of_values:
        future_ts = as_of + timedelta(hours=horizon_hours)
        rows = _rows_at(db, as_of)
        if not rows:
            continue

        recommendations = recommend_for_account(
            db, account, top_k=top_k, now=as_of, persist=False
        )
        rec_ids = [rec.event_id for rec in recommendations]
        baseline_ids = [
            event.id
            for event, _metric in sorted(
                rows, key=lambda item: (item[1].heat or 0), reverse=True
            )[:top_k]
        ]

        future_rows: list[tuple[Event, EventMetric, EventMetric]] = []
        for event, metric in rows:
            future_metric = _metric_at(db, event.id, future_ts)
            if future_metric is not None:
                future_rows.append((event, metric, future_metric))
        if not future_rows:
            continue

        top_count = max(1, math.ceil(len(future_rows) * 0.25))
        top_ids = {
            event.id
            for event, _metric, _future in sorted(
                future_rows, key=lambda item: (item[2].heat or 0), reverse=True
            )[:top_count]
        }

        def summarize(ids: list[int]) -> dict:
            id_set = set(ids)
            picks = [row for row in future_rows if row[0].id in id_set]
            if not picks:
                return {
                    "count": 0,
                    "hit_rate": None,
                    "mean_future_heat": None,
                    "mean_uplift": None,
                    "mean_match": None,
                    "event_ids": [],
                }
            uplifts = []
            matches = []
            for event, metric, future_metric in picks:
                base = metric.heat or 0
                future = future_metric.heat or 0
                uplifts.append((future - base) / base if base > 0 else 0.0)
                matches.append(sub_scores(event, metric, account, as_of)["match"])
            hits = sum(1 for event, _metric, _future in picks if event.id in top_ids)
            return {
                "count": len(picks),
                "hit_rate": round(hits / len(picks), 4),
                "mean_future_heat": round(
                    sum((future.heat or 0) for _e, _m, future in picks) / len(picks), 4
                ),
                "mean_uplift": round(sum(uplifts) / len(uplifts), 4),
                "mean_match": round(sum(matches) / len(matches), 4),
                "event_ids": [event.id for event, _metric, _future in picks],
            }

        windows.append(
            {
                "as_of": as_of.isoformat(),
                "future_ts": future_ts.isoformat(),
                "candidate_count": len(rows),
                "top_quartile_count": top_count,
                "recommendation": summarize(rec_ids),
                "baseline_heat": summarize(baseline_ids),
            }
        )

    valid = [
        window
        for window in windows
        if window["recommendation"]["count"] and window["baseline_heat"]["count"]
    ]

    def average(group: str, key: str) -> float | None:
        if not valid:
            return None
        return round(
            sum(window[group][key] for window in valid) / len(valid), 4
        )

    return {
        "horizon_hours": horizon_hours,
        "top_k": top_k,
        "windows": windows,
        "aggregate": {
            "window_count": len(valid),
            "recommendation_hit_rate": average("recommendation", "hit_rate"),
            "baseline_hit_rate": average("baseline_heat", "hit_rate"),
            "recommendation_mean_uplift": average("recommendation", "mean_uplift"),
            "baseline_mean_uplift": average("baseline_heat", "mean_uplift"),
            "recommendation_mean_future_heat": average(
                "recommendation", "mean_future_heat"
            ),
            "baseline_mean_future_heat": average("baseline_heat", "mean_future_heat"),
            "recommendation_mean_match": average("recommendation", "mean_match"),
            "baseline_mean_match": average("baseline_heat", "mean_match"),
        },
    }
