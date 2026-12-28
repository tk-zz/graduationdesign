import fnmatch

from app.core import cache


class FakeRedis:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    def get(self, key: str):
        return self.data.get(key)

    def setex(self, key: str, ttl: int, value: str) -> None:
        self.data[key] = value

    def scan_iter(self, match: str = "*"):
        for key in list(self.data):
            if fnmatch.fnmatch(key, match):
                yield key

    def delete(self, *keys: str) -> None:
        for key in keys:
            self.data.pop(key, None)


def test_cache_roundtrip_and_invalidation(monkeypatch) -> None:
    fake = FakeRedis()
    monkeypatch.setattr(cache, "_get_client", lambda: fake)

    cache.cache_set("tide:events:list:all:50", {"items": [1, 2]}, ttl_seconds=10)
    cache.cache_set("tide:events:stats", {"raw_items": 3}, ttl_seconds=10)
    cache.cache_set("tide:other", {"keep": True}, ttl_seconds=10)
    assert cache.cache_get("tide:events:list:all:50") == {"items": [1, 2]}

    cache.invalidate_event_cache()

    assert cache.cache_get("tide:events:list:all:50") is None
    assert cache.cache_get("tide:events:stats") is None
    assert cache.cache_get("tide:other") == {"keep": True}
