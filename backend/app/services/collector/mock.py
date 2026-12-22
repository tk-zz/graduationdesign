from datetime import datetime, timedelta

from app.services.collector.base import BaseCollector, RawItemDTO


class MockCollector(BaseCollector):
    """演示数据采集器：生成最近 48 小时的历史快照，方便离线跑通全流程。"""

    platform = "weibo"

    # (标题, 基础热度, 近 24h 增速)
    TITLES = [
        ("AI 生成年画 / 赛博春联", 32000, 1.9),
        ("冷空气南下 多地气温断崖式下跌", 82000, 1.47),
        ("大学生返乡行李收纳", 12000, 0.38),
        ("某综艺名场面模仿挑战", 30000, 0.31),
        ("菜市场文学：把日子写成诗", 15000, -0.08),
        ("春节档电影预售开启", 20000, 0.52),
        ("跨年烟花 去哪儿看", 40000, 0.18),
        ("南方小土豆 哈尔滨", 18000, -0.12),
        ("哈尔滨 铁锅炖 排队", 30000, 0.9),
        ("小城早餐店 排队两小时", 26000, 0.62),
        ("路边摊 炒面 年味", 24000, 0.7),
    ]

    def fetch(self) -> list[RawItemDTO]:
        now = datetime.utcnow()
        out: list[RawItemDTO] = []
        # 过去 48 小时，每 12 小时一个快照
        offsets = [48, 36, 24, 12, 6, 1]
        for title, base, growth in self.TITLES:
            for k, h in enumerate(offsets):
                # 从 base 增长到 base*(1+growth)
                ratio = h / 48.0
                value = base * (1 + growth * (1 - ratio))
                out.append(
                    RawItemDTO(
                        platform=self.platform,
                        title=title,
                        url="https://s.weibo.com/weibo?q=" + title,
                        rank=1,
                        heat_value=round(value, 1),
                        fetched_at=now - timedelta(hours=h),
                        raw_json={"source": "mock", "offset_hours": h},
                    )
                )
        return out
