from urllib.parse import quote

import httpx

from app.services.collector.base import BaseCollector, RawItemDTO


class BilibiliHotCollector(BaseCollector):
    """B 站热搜（公开接口）。抓不到时返回空列表，不阻塞其它平台。"""

    platform = "bilibili"
    API = "https://s.search.bilibili.com/main/hotword"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
        ),
        "Referer": "https://search.bilibili.com/",
    }

    def fetch(self) -> list[RawItemDTO]:
        try:
            resp = httpx.get(self.API, headers=self.HEADERS, timeout=10)
            resp.raise_for_status()
            data = resp.json()
        except Exception:
            return []

        rows = data.get("list") or (data.get("data") or {}).get("list") or []
        out: list[RawItemDTO] = []
        for i, item in enumerate(rows):
            word = str(item.get("keyword") or item.get("show_name") or "").strip()
            if not word:
                continue
            try:
                heat = float(item.get("heat_score") or item.get("score") or 0)
            except (TypeError, ValueError):
                heat = 0.0
            out.append(
                RawItemDTO(
                    platform=self.platform,
                    title=word,
                    url="https://search.bilibili.com/all?keyword=" + quote(word),
                    rank=item.get("pos", i + 1),
                    heat_value=heat,
                    raw_json=item,
                )
            )
        return out
