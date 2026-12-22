from urllib.parse import quote

import httpx

from app.services.collector.base import BaseCollector, RawItemDTO


class WeiboHotCollector(BaseCollector):
    """微博热搜（公开接口）。抓不到时返回空列表，不抛异常，不阻塞其它平台。"""

    platform = "weibo"
    API = "https://weibo.com/ajax/side/hotSearch"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
        ),
        "Referer": "https://weibo.com/",
    }

    def fetch(self) -> list[RawItemDTO]:
        try:
            resp = httpx.get(self.API, headers=self.HEADERS, timeout=10)
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        realtime = (data.get("data") or {}).get("realtime") or []
        out: list[RawItemDTO] = []
        for i, item in enumerate(realtime):
            word = item.get("word") or item.get("note")
            if not word:
                continue
            out.append(
                RawItemDTO(
                    platform=self.platform,
                    title=str(word),
                    url="https://s.weibo.com/weibo?q=" + quote("#" + str(word) + "#"),
                    rank=item.get("rank", i + 1),
                    heat_value=float(item.get("num") or 0),
                    raw_json=item,
                )
            )
        return out
