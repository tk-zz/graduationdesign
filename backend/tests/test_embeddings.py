from datetime import datetime

from sqlalchemy import select

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Event, RawItem
from app.services.event.cluster import eventize
from app.services.event.embedding import cosine_similarity


def _reset() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def test_cosine_similarity() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0


def test_eventize_uses_embedding_vectors(monkeypatch) -> None:
    _reset()
    now = datetime(2026, 1, 2, 12, 0, 0)
    with SessionLocal() as db:
        db.add_all(
            [
                RawItem(
                    platform="weibo",
                    title="苹果",
                    heat_value=10,
                    fetched_at=now,
                ),
                RawItem(
                    platform="weibo",
                    title="银河",
                    heat_value=20,
                    fetched_at=now,
                ),
            ]
        )
        db.commit()

        monkeypatch.setattr(
            "app.services.event.cluster.embed_texts",
            lambda texts: [[1.0, 0.0] for _ in texts],
        )
        created = eventize(db)
        events = db.execute(select(Event)).scalars().all()

    assert created == 1
    assert len(events) == 1
