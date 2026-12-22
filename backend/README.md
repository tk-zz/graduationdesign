# 潮汐 TIDE · 后端

短视频热点选题推荐系统 后端骨架（FastAPI + SQLAlchemy）。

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

一键触发采集（开发用 mock 数据，不依赖外网）：

```bash
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=mock"
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=weibo"
```

不启动服务、直接命令行采一次（会写 `collect_log`）：

```bash
SCHEDULER_ENABLED=false .venv/bin/python scripts/collect_once.py --platform weibo
```

定时采集（每 30 分钟，日志追加到 `logs/collector.log`）：

```bash
mkdir -p logs
*/30 * * * * cd /Volumes/projects/毕设文件夹/backend && SCHEDULER_ENABLED=false .venv/bin/python scripts/collect_once.py --platform weibo >> logs/collector.log 2>&1
```

或者直接用服务内置调度器：启动时 `SCHEDULER_ENABLED=true`（此时 `collect_interval_minutes` 默认 30）。两者选其一即可，别同时开。

每次采集的运行记录（条数、耗时、是否失败）在 `collect_log` 表，接口：`GET /api/pipeline/logs?limit=20`。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /api/health | 健康检查 |
| POST | /api/pipeline/run?platform=weibo\|mock | 跑一次采集→事件→指标 |
| GET | /api/pipeline/logs | 采集运行日志（最近 N 次） |
| GET | /api/stats | 数据看板统计（原始条目/事件/平台/每日采集量/最近采集时间） |
| GET | /dashboard | 采集数据看板页面 |
| GET | /api/events | 事件列表（按机会指数排序） |
| GET | /api/events/{id} | 事件详情（指标历史 + 来源） |
| GET/POST | /api/accounts | 账号列表 / 新建账号 |
| GET/PUT | /api/accounts/{id} | 账号详情 / 修改画像 |
| POST | /api/recommendations | 给账号生成推荐 `{account_id, top_k}` |
| GET | /api/recommendations?account_id= | 最近一批推荐 |
| POST | /api/plans | 由推荐生成选题方案 `{recommendation_id}` |
| GET | /api/plans/{id} | 方案详情 |

接口响应示例见 `docs/api-examples/`（由 `scripts/dump_api_examples.py` 生成）。

## 测试

```bash
pytest -q
```

## 说明

- 第一版事件聚合用字符二元组相似度，后续可换成 embedding 聚类，`eventize()` 接口不变。
- 指标里的 `head_concentration` 暂为 `None`（缺创作者粒度数据），BOI 里按 0.5 占位，后续补齐。
- 不配置 `LLM_API_KEY` 时，方案生成返回模板占位（model = `stub-template`），接口结构不变。
