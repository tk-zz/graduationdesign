from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RawItemDTO:
    """采集器输出的统一结构：不管哪个平台，先变成这个。"""

    platform: str
    title: str
    url: str | None = None
    rank: int | None = None
    heat_value: float | None = None
    keywords: list[str] = field(default_factory=list)
    fetched_at: datetime | None = None
    raw_json: dict = field(default_factory=dict)


class BaseCollector:
    """平台采集器基类：每个平台实现一个 fetch()。"""

    platform: str = "base"

    def fetch(self) -> list[RawItemDTO]:
        raise NotImplementedError
