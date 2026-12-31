# 潮汐 TIDE · 后端

短视频热点选题推荐系统 后端（FastAPI + SQLAlchemy，默认 MySQL 8）。

> Windows PowerShell 下，把 `python3` 换成 `python`，把 `source .venv/bin/activate` 换成 `.\.venv\Scripts\Activate.ps1`，其余命令相同。

## 启动

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # 默认连接 127.0.0.1:3307 的项目专用 MySQL
powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 start
python scripts/init_db.py   # 建表 + 建演示账号「小城食记」
python scripts/seed_demo.py # 写入 3 个演示账号、历史作品、事件、推荐与方案
uvicorn app.main:app --reload --port 8000
```

## MySQL 数据库

- Windows 开发默认使用项目专用本地 MySQL 8 实例：`127.0.0.1:3307`，数据目录 `data/mysql-local`，应用账号 `tide / tide`，数据库 `tide`。
- 实例是当前用户的后台进程，不是 Windows 服务；机器重启后需要再执行：

  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 start
  powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 status
  powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 stop
  ```

  首次启动会自动初始化数据目录、创建 `tide` / `tide_test` 数据库和 `tide/tide` 用户。本地 root 密码保存在 `data/mysql-local-root.cnf`（本地文件，不入 Git）；应用只使用 `tide` 账号。
- 本机原有的 MySQL80 服务（3306）保持不动。如果后续想改用已有 MySQL 8：用 root 执行 `scripts/setup_mysql.sql` 创建库和用户，再修改 `.env` 的连接地址和端口。
- 也可以使用 Docker：`docker compose up -d mysql redis`。项目把 MySQL 发布到 3307（与 `.env.example` 一致）；若改为 3306，请同步修改 `.env`。使用 Docker 前需要先停掉本地 3307 实例，避免端口冲突。
- SQLite 仍保留为兼容回退：把 `.env` 的 `DATABASE_URL` 改为 `sqlite:///./data/tide.db` 即可。测试默认仍使用 SQLite 测试库。

可选：立即刷新供给侧采样、回填历史指标并跑一次回溯评估：

```bash
python scripts/backfill_metrics.py --hours 48 --reset
python scripts/evaluate.py --account-id 1 --horizon-hours 24
python scripts/refresh_supply.py --limit 5 --pages 1
```

打开 http://127.0.0.1:8000/docs 看接口文档。

首次运行会下载 BGE 中文句向量模型；Hugging Face 不可直连时 `.env` 已配置 `HF_ENDPOINT=https://hf-mirror.com`。模型不可用时事件聚合自动回退到字符二元组。Redis 未启动时缓存自动跳过。

> 升级提示：如果是从旧版本数据库升级，`EventMetric.heat` 的口径已经改为平台归一化值，旧的指标快照不能直接混用。旧的 SQLite 数据请先用下方迁移脚本迁到 MySQL，再执行 `python scripts/backfill_metrics.py --hours 48 --reset` 重算历史指标。`supply_work` 等新表会在启动或脚本执行时自动创建。旧 `.env` 请对照 `.env.example` 补齐 `EMBEDDING_*`、`HF_ENDPOINT` 和 `REDIS_*`；不补时句向量自动回退、Redis 缓存自动跳过。

## SQLite → MySQL 迁移

迁移脚本会按外键顺序复制所有业务表，核对每张表的行数；目标库已有同名表时需要加 `--replace`（会先删除目标库里的 Tide 表再重建）。

```bash
# 先停止后端，并备份 data/tide.db
python scripts/migrate_sqlite_to_mysql.py --target "mysql+pymysql://tide:tide@127.0.0.1:3307/tide?charset=utf8mb4" --replace
```

本项目已用该脚本把 SQLite 中的演示数据迁移到本地 MySQL；当前应用默认读写 `tide` 库。

## 数据管线

```
采集(collector) → 清洗(normalize) → 事件聚合(eventize，句向量/字符二元组) → 指标快照(compute_metrics)
                                                                          ↓
                                           账号画像 → 排序打分(scoring) → LLM 生成(generate)

供给侧：B 站公开搜索 → supply_work → supply 指标/证据包
```

当前采集器：微博热搜、B站热搜（公开接口）和 Mock 演示数据。

## 语义向量事件聚合

`eventize()` 默认使用 `BAAI/bge-small-zh-v1.5` 句向量计算事件相似度，阈值由 `EMBEDDING_MATCH_THRESHOLD` 控制：

```env
EMBEDDING_ENABLED=true
EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5
EMBEDDING_MATCH_THRESHOLD=0.78
EMBEDDING_DEVICE=cpu
HF_ENDPOINT=https://hf-mirror.com
```

首次加载会下载模型；已缓存后优先离线加载。如果 `sentence-transformers` 未安装、模型下载失败或推理异常，会自动回退到字符二元组相似度，不影响接口可用性。

一键触发采集：

```bash
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=mock"
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=weibo"
curl -X POST "http://127.0.0.1:8000/api/pipeline/run?platform=bilibili"
```

不启动服务、直接命令行采一次：

```bash
SCHEDULER_ENABLED=false .venv/bin/python scripts/collect_once.py --platform weibo
SCHEDULER_ENABLED=false .venv/bin/python scripts/collect_once.py --platform bilibili
```

## 指标口径

- **热度**：每个平台以近 7 天最高原始热度为峰值，先把原始热度换算成 0-100，再取事件 24h 内最大值。原始热度仍保留在 `raw_item.heat_value`。这样不同平台的热度可以横向比较，同时同一平台 24h 增速仍保持原始热度的相对变化。
- **供给**：事件存在 `supply_work` 且作品 `fetched_at <= 计算时刻` 时，使用近 24h 采样作品数和上一 24h 采样数计算供给增速；没有采样时回退到 `raw_item` 计数。
- **头部集中度**：有供给采样时使用近 24h 作品作者的 HHI；没有采样时为 `None`，BOI 中按 0.5 占位。
- **BOI**：`(1 + 热度增速) / (1 + 供给增速) × (1 - 头部集中度)`；当 `1 + 供给增速 <= 0` 时置 0，避免除零。
- **生命周期**：由 `heat_growth_24h`、`supply_growth` 和事件年龄共同判定为 潜伏 / 上升 / 爆发 / 衰退 / 长尾。

## 定时任务

内置 APScheduler 负责两条任务：

- 每 `COLLECT_INTERVAL_MINUTES` 分钟采集 `PLATFORM_ENABLED` 中的平台（默认 `weibo,bilibili`）；
- 每 `SUPPLY_REFRESH_INTERVAL_MINUTES` 分钟刷新热度前 `SUPPLY_REFRESH_LIMIT` 个事件的 B 站供给采样（默认 60 分钟、5 个事件、1 页），刷新后重算指标。

可通过 `.env` 关闭或调整：

```env
PLATFORM_ENABLED=weibo,bilibili
SUPPLY_REFRESH_ENABLED=true
SUPPLY_REFRESH_INTERVAL_MINUTES=60
SUPPLY_REFRESH_LIMIT=5
SUPPLY_REFRESH_PAGES=1
```

不要同时再配置系统 cron，否则会重复采集。每次采集的运行记录在 `collect_log`，接口：`GET /api/pipeline/logs?limit=20`。

## Redis 缓存

事件列表、事件详情、供给采样和统计接口使用 Redis 缓存，默认 TTL 30 秒；每次指标重算后清空 `tide:events:*` 缓存。

```env
REDIS_URL=redis://localhost:6379/0
REDIS_CACHE_ENABLED=true
REDIS_CACHE_TTL_SECONDS=30
```

Redis 连不上时所有缓存函数静默退化为 no-op，不影响 SQLite / MySQL 主流程；测试中默认关闭缓存。

## 账号与反馈

- `POST /api/accounts/{id}/works`：批量新增历史作品，body 是数组；重复标题会跳过，并自动从标题派生 `profile_json.derived_tags`。
- `GET /api/accounts/{id}/works`：查看历史作品。
- `DELETE /api/accounts/{id}/works/{work_id}`：删除作品并重算派生标签。
- `POST /api/plans/{id}/feedback`：提交反馈，`action` 支持 `accept` / `reject` / `favorite`。
- `GET /api/plans/{id}/feedback`：查看某个方案的反馈。

## 大模型生成与证据引用

- 证据包会为事件、指标、账号、来源条目和 Top5 供给作品分配 `evidence_id`。
- 生成结果要求 `titles`（3 个）、`storyboard`（6 项）、`citations`、`evidence_ids`；每个 storyboard 项和每条 citation 都必须引用有效的 `evidence_id`。
- 使用 Pydantic 校验结构、数量和引用；校验失败时最多重试一次，仍失败则回退到模板结果。
- 没有 `LLM_API_KEY` 时使用 `model = stub-template`，但结构、引用和接口字段保持一致。
- 方案的 `evidence` 中会保存本次证据包及 `citations` / `evidence_ids`。

当前默认配置指向智谱 BigModel 的免费 `glm-4.7-flash`（支持 JSON 模式）：

```env
LLM_API_KEY=
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4.7-flash
```

在 [智谱标准 API Key 页面](https://bigmodel.cn/usercenter/proj-mgmt/apikeys) 创建 Key 后填入 `LLM_API_KEY`，重启后端再重新生成方案即可。注意选择“标准 API Key”，不要使用 Coding Plan 套餐 Key；DeepSeek/Qwen 可通过修改 `LLM_BASE_URL` 和 `LLM_MODEL` 切换。

## 供给侧采样

`scripts/probe_supply.py` 只读探测 B 站公开搜索能否提供近 24h 作品数和头部集中度：

```bash
python scripts/probe_supply.py --limit 3 --pages 2
```

`scripts/refresh_supply.py` 会把搜索结果写入 `supply_work` 表并重算指标：

```bash
python scripts/refresh_supply.py --limit 5 --pages 2
python scripts/refresh_supply.py --event-id 2 --pages 1
```

事件详情接口 `GET /api/events/{id}` 会返回 `supply`（含 `top_works`），事件列表和推荐接口也带 `supply` 摘要；也可以直接调用 `GET /api/events/{id}/supply` 读取，或调用 `POST /api/events/{id}/supply/refresh` 实时刷新并重算指标。

注意：B 站搜索按相关度返回，当前是采样口径，不是平台全量新增作品数；查询词和采样页数会影响结果，论文中需要明确说明这一限制。

## 评估

先回填历史指标，再跑回溯评估：

```bash
python scripts/backfill_metrics.py --hours 48 --reset
python scripts/evaluate.py --account-id 1 --horizon-hours 24
```

评估脚本在 as_of 时刻只使用之前的数据生成推荐，并和“纯热榜 top-k”基线比较未来热度的前 25% 命中率、平均 uplift 和账号平均匹配度。当前是第一版：事件聚合仍基于全量数据完成，未来热度使用固定整点快照。在示例 Mock 数据上，账号匹配版的 mean_match 明显高于纯热榜基线，但未来全局热度命中率可能更低；这不能代表真实效果，需要用真实采集数据、调整权重并结合人工评测后再作结论。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /api/health | 健康检查 |
| POST | /api/pipeline/run?platform=weibo\|bilibili\|mock | 跑一次采集→事件→指标 |
| GET | /api/pipeline/logs | 采集运行日志（最近 N 次） |
| GET | /api/stats | 数据看板统计 |
| GET | /dashboard | 采集数据看板页面 |
| GET | /api/events | 事件列表（按 BOI 排序，含 `supply` 摘要和 48h `sparkline`） |
| GET | /api/events/{id} | 事件详情（指标历史 + 来源 + 供给 Top5） |
| GET | /api/events/{id}/supply | 读取供给侧采样摘要与 Top5 |
| POST | /api/events/{id}/supply/refresh?pages=2 | 刷新供给采样并重算指标 |
| GET/POST | /api/accounts | 账号列表 / 新建账号 |
| GET/PUT | /api/accounts/{id} | 账号详情 / 修改画像 |
| GET/POST | /api/accounts/{id}/works | 历史作品列表 / 批量新增 |
| DELETE | /api/accounts/{id}/works/{work_id} | 删除历史作品 |
| POST | /api/recommendations | 给账号生成推荐 `{account_id, top_k}` |
| GET | /api/recommendations?account_id= | 最近一批推荐 |
| POST | /api/plans | 由推荐生成选题方案 `{recommendation_id}` |
| GET | /api/plans/{id} | 方案详情（含证据引用、反馈） |
| POST | /api/plans/{id}/feedback | 提交方案反馈 |
| GET | /api/plans/{id}/feedback | 查看方案反馈 |
| GET | /api/evaluation?account_id=1&horizon_hours=24&top_k=4 | 只读回溯评估，返回账号推荐与纯热榜基线的命中率、uplift 和匹配度 |

接口响应示例见 `docs/api-examples/`（由 `scripts/dump_api_examples.py` 生成）。

## 测试

默认使用 SQLite 测试库：

```bash
pytest -q
```

可用 MySQL 8 跑同一套测试（测试会 drop / create 表，请使用专用测试库）：

```powershell
$env:TEST_DATABASE_URL = 'mysql+pymysql://tide:tide@127.0.0.1:3307/tide_test?charset=utf8mb4'
pytest -q
```

当前 SQLite 与 MySQL 8.0.44 均通过 26 项测试。

## 说明

- 事件聚合优先使用 BGE 句向量，依赖或模型不可用时回退字符二元组；向量模型首次加载较慢，后续会使用本地缓存。
- B 站供给采样来自公开搜索、按相关度排序，属于采样口径；补充全量作品数需要更换数据源或做更完整的抓取。
- 当前反爬和合规约束下只读取公开元数据，不下载视频、不登录、不采集个人信息。
- 运行默认使用 MySQL 8.0.44；SQLite 仅作为兼容回退和默认测试库。Redis 缓存通过假客户端单元测试，真实 Redis 7 可通过 `docker compose up -d` 启动后使用。
