from app.services.collector.base import BaseCollector
from app.services.collector.bilibili import BilibiliHotCollector
from app.services.collector.mock import MockCollector
from app.services.collector.weibo import WeiboHotCollector

# 平台标识 → 采集器实现。新增平台时只需要在这里注册。
COLLECTORS: dict[str, type[BaseCollector]] = {
    "weibo": WeiboHotCollector,
    "bilibili": BilibiliHotCollector,
    "mock": MockCollector,
}
SUPPORTED_PLATFORMS = tuple(COLLECTORS)


def get_collector(platform: str) -> BaseCollector:
    """按平台标识创建采集器，未知平台抛出 ValueError。"""
    try:
        return COLLECTORS[platform]()
    except KeyError as exc:
        raise ValueError(f"unsupported platform: {platform}") from exc
