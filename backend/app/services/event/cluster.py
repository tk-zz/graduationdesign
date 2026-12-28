from sqlalchemy import select

from app.core.config import get_settings
from app.models import Event, EventSource, RawItem, utcnow
from app.services.clean.normalize import extract_keywords, similarity
from app.services.event.embedding import cosine_similarity, embed_texts

MATCH_THRESHOLD = 0.34


def _event_text(event: Event) -> str:
    keywords = " ".join(map(str, event.keywords or []))
    return f"{event.name} {keywords}".strip()


def eventize(db) -> int:
    """把还没归到任何事件的原始条目聚合成事件，返回新建事件数。

    优先使用句向量余弦相似度；句向量不可用时回退到字符二元组相似度。
    """
    linked_ids = {row[0] for row in db.execute(select(EventSource.raw_item_id)).all()}
    stmt = select(RawItem).order_by(RawItem.fetched_at)
    if linked_ids:
        stmt = stmt.where(RawItem.id.notin_(linked_ids))
    pending = db.execute(stmt).scalars().all()

    events = db.execute(select(Event)).scalars().all()
    settings = get_settings()

    item_vectors = embed_texts([item.title for item in pending]) if pending else []
    event_vectors = embed_texts([_event_text(ev) for ev in events]) if events else []
    use_embeddings = (
        bool(pending)
        and item_vectors is not None
        and len(item_vectors) == len(pending)
        and (
            not events
            or (event_vectors is not None and len(event_vectors) == len(events))
        )
    )
    if use_embeddings and event_vectors is None:
        event_vectors = []

    created = 0
    for index, item in enumerate(pending):
        best, best_sim = None, 0.0
        if use_embeddings:
            item_vector = item_vectors[index]
            for ev, event_vector in zip(events, event_vectors):
                sim = cosine_similarity(item_vector, event_vector)
                if sim > best_sim:
                    best, best_sim = ev, sim
            threshold = settings.embedding_match_threshold
        else:
            for ev in events:
                sim = similarity(item.title, ev.name)
                if ev.keywords:
                    sim = max(
                        sim,
                        similarity(item.title, " ".join(map(str, ev.keywords))),
                    )
                if sim > best_sim:
                    best, best_sim = ev, sim
            threshold = MATCH_THRESHOLD

        if best is not None and best_sim >= threshold:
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
            if use_embeddings:
                event_vectors.append(item_vectors[index])
            created += 1

        if item.fetched_at and (
            ev.last_seen_at is None or item.fetched_at > ev.last_seen_at
        ):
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
