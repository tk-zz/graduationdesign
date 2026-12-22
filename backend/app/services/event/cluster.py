from sqlalchemy import select

from app.models import Event, EventSource, RawItem, utcnow
from app.services.clean.normalize import extract_keywords, similarity

MATCH_THRESHOLD = 0.34


def eventize(db) -> int:
    """把还没归到任何事件的原始条目聚合成事件，返回新建事件数。

    第一版：与已有事件名做字符二元组相似度匹配，超过阈值就并入，否则新建。
    后续可替换成向量聚类（embedding + 时间窗），接口保持不变。
    """
    linked_ids = {row[0] for row in db.execute(select(EventSource.raw_item_id)).all()}
    stmt = select(RawItem).order_by(RawItem.fetched_at)
    if linked_ids:
        stmt = stmt.where(RawItem.id.notin_(linked_ids))
    pending = db.execute(stmt).scalars().all()

    events = db.execute(select(Event)).scalars().all()
    created = 0

    for item in pending:
        best, best_sim = None, 0.0
        for ev in events:
            sim = similarity(item.title, ev.name)
            if ev.keywords:
                sim = max(sim, similarity(item.title, " ".join(map(str, ev.keywords))))
            if sim > best_sim:
                best, best_sim = ev, sim

        if best is not None and best_sim >= MATCH_THRESHOLD:
            ev = best
        else:
            ts = item.fetched_at or utcnow()
            ev = Event(
                name=item.title,
                keywords=extract_keywords(item.title),
                first_seen_at=ts,
                last_seen_at=ts,
            )
            db.add(ev)
            db.flush()
            events.append(ev)
            created += 1

        if item.fetched_at and (ev.last_seen_at is None or item.fetched_at > ev.last_seen_at):
            ev.last_seen_at = item.fetched_at

        db.add(
            EventSource(
                event_id=ev.id,
                raw_item_id=item.id,
                platform=item.platform,
                is_representative=False,
            )
        )

    db.commit()
    return created
