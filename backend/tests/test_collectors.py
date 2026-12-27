from urllib.parse import quote

import pytest

from app.services.collector import SUPPORTED_PLATFORMS, get_collector
from app.services.collector.bilibili import BilibiliHotCollector


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


def test_registry_supports_weibo_bilibili_and_mock() -> None:
    assert {"weibo", "bilibili", "mock"}.issubset(SUPPORTED_PLATFORMS)
    assert isinstance(get_collector("bilibili"), BilibiliHotCollector)
    with pytest.raises(ValueError):
        get_collector("not-a-platform")


def test_bilibili_hot_collector_parses_hotwords(monkeypatch) -> None:
    payload = {
        "code": 0,
        "list": [
            {"keyword": "测试话题", "pos": 1, "heat_score": 12345.0},
            {"keyword": "", "show_name": "备选显示名", "pos": 2, "heat_score": "100"},
            {"keyword": "无热度", "pos": 3},
        ],
    }
    monkeypatch.setattr(
        "app.services.collector.bilibili.httpx.get",
        lambda *args, **kwargs: _FakeResponse(payload),
    )

    items = BilibiliHotCollector().fetch()

    assert len(items) == 3
    assert items[0].platform == "bilibili"
    assert items[0].title == "测试话题"
    assert items[0].rank == 1
    assert items[0].heat_value == 12345.0
    assert items[0].url == "https://search.bilibili.com/all?keyword=" + quote("测试话题")
    assert items[1].title == "备选显示名"
    assert items[2].heat_value == 0.0


def test_bilibili_hot_collector_returns_empty_on_failure(monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr("app.services.collector.bilibili.httpx.get", boom)

    assert BilibiliHotCollector().fetch() == []
