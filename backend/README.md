# 潮汐 TIDE · 后端

短视频热点选题推荐系统 后端骨架（FastAPI + SQLAlchemy）。

> Windows PowerShell 下，把 `python3` 换成 `python`，把 `source .venv/bin/activate` 换成 `.\.venv\Scripts\Activate.ps1`，其余命令相同。

## 启动

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # 默认用 SQLite，无需装 MySQL
python scripts/init_db.py   # 建表 + 建演示账号「小城食记」
python scripts/seed_demo.py # 写入演示数据 + 生成推荐 + 生成方案
uvicorn app.main:app --reload --port 8000
```

打开 http://127.0.0.1:8000/docs 看接口文档。

## 数据管线

```
采集(collector) → 清洗(normalize) → 事件聚合(eventize) → 指标快照(compute_metrics)
                                                        ↓
                             账号画像 → 排序打分(scoring) → LLM 生成(generate)
```

当前采集器：微博热搜、B站热搜（公开接口）和 Mock 演示数据。

一键触发采集（开发用 mock 数据，不依赖外网）：

```bash
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=mock"
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=weibo"
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=bilibili"
```

不启动服务、直接命令行采一次（会写 `collect_log`）：

```bash
SCHEDULER_ENABLED=false .venv/bin/python scripts/collect_once.py --platform weibo
SCHEDULER_ENABLED=false .venv/bin/python scripts/collect_once.py --platform bilibili
```

定时采集由服务内置的 APScheduler 负责：启动时 `SCHEDULER_ENABLED=true`（默认），每 `COLLECT_INTERVAL_MINUTES` 分钟依次采集 `PLATFORM_ENABLED` 中的平台（默认 `weibo,bilibili`）。不要同时再配置系统 cron，否则会重复采集。

每次采集的运行记录（条数、耗时、是否失败）在 `collect_log` 表，接口：`GET /api/pipeline/logs?limit=20`。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /api/health | 健康检查 |
| POST | /api/pipeline/run?platform=weibo\|bilibili\|mock | 跑一次采集→事件→指标 |
| GET | /api/pipeline/logs | 采集运行日志（最近 N 次） |
| GET | /api/stats | 数据看板统计（原始条目/事件/平台/每日采集量/最近采集时间） |
| GET | /dashboard | 采集数据看板页面 |
| GET | /api/events | 事件列表（按机会指数排序，含 `supply` 摘要） |
| GET | /api/events/{id} | 事件详情（指标历史 + 来源 + 供给采样 Top5 作品） |
| GET | /api/events/{id}/supply | 读取该事件已保存的供给侧采样摘要与 Top5 作品 |
| POST | /api/events/{id}/supply/refresh?pages=2 | 抓取 B 站公开搜索并保存该事件的供给采样 |
| GET/POST | /api/accounts | 账号列表 / 新建账号 |
| GET/PUT | /api/accounts/{id} | 账号详情 / 修改画像 |
| POST | /api/recommendations | 给账号生成推荐 `{account_id, top_k}` |
| GET | /api/recommendations?account_id= | 最近一批推荐 |
| POST | /api/plans | 由推荐生成选题方案 `{recommendation_id}` |
| GET | /api/plans/{id} | 方案详情 |

接口响应示例见 `docs/api-examples/`（由 `scripts/dump_api_examples.py` 生成）。

## 供给侧数据探测

`scripts/probe_supply.py` 会取当前事件，调用 B 站公开搜索接口，统计最近 24 小时的采样作品数、作者作品份额 HHI 和头部作者占比，用于验证“新增作品数 / 头部集中度”是否可从公开数据中得到：

```bash
python scripts/probe_supply.py --limit 3 --pages 2
```

该脚本只读数据库、不写数据库，也不改变现有 BOI 口径。B 站搜索结果按相关度返回，目前是采样口径，不是平台全量新增作品数；正式接入指标前需要确认口径。

## 供给侧采样落库

`scripts/refresh_supply.py` 会按事件名调用 B 站公开搜索，把作品写入 `supply_work` 表，并返回近 24 小时采样作品数、作者作品份额 HHI、头部作者占比和 Top5 作品：

```bash
python scripts/refresh_supply.py --limit 5 --pages 2
python scripts/refresh_supply.py --event-id 2 --pages 1
```

事件详情接口 `GET /api/events/{id}` 会返回 `supply`（含 `top_works`），事件列表和推荐接口也带有 `supply` 摘要；也可以直接调用 `GET /api/events/{id}/supply` 读取，或调用 `POST /api/events/{id}/supply/refresh` 实时刷新。

该功能当前只提供供给侧采样数据和接口，不改变 `event_metric.supply_24h`、`head_concentration`，也尚未参与 BOI；等指标口径确认后再切换。生成选题方案时，`build_evidence()` 会把 `supply` 摘要和 Top5 作品放进证据包，供大模型在证据约束下参考。

## 测试

```bash
pytest -q
```

## 说明

- 第一版事件聚合用字符二元组相似度，后续可换成 embedding 聚类，`eventize()` 接口不变。
- 指标里的 `head_concentration` 暂为 `None`，BOI 里按 0.5 占位；供给侧采样现在可以写入 `supply_work` 并通过 `supply` 字段/接口查看，但尚未接入 `event_metric` 和 BOI，等口径确认后再切换。
- 多平台热度值量纲不同（微博 `num` 与 B站 `heat_score`）；当前 `event_metric.heat` 仍取原始最大值，跨平台聚合或推荐前需要先做平台内归一化（如分位数或 z-score），否则跨平台热度不能直接比较。
- 不配置 `LLM_API_KEY` 时，方案生成返回模板占位（model = `stub-template`），接口结构不变。
