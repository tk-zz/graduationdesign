# 潮汐 TIDE · 短视频热点选题推荐系统

> 本科毕业设计：基于大模型的短视频热点选题推荐系统设计与实现
> 专业：软件工程 ｜ 浙江工业大学

## 一句话定位

现有工具回答「什么在火」，本系统回答「**这个账号、在这个时间点、该不该做、怎么做**」。

选题决策 = **热点（What）× 账号（Who）× 时机（When）**，对应热点事件识别、账号画像匹配、生命周期与供需缺口（BOI）三个核心问题，并由大模型在证据约束下生成可解释的选题方案。

## 当前进度

- [x] 需求梳理与总体方案（见 `毕设目标澄清与初步工作方向.md`、`项目架构说明.md`）
- [x] 前端界面设计稿（样例数据，见 `work/界面示意.html` 与 `work/shot/`）
- [x] 后端：FastAPI + SQLAlchemy（SQLite / MySQL 可切换）
  - [x] 多源采集适配器（微博热榜、B站热搜、Mock 数据源）
  - [x] 清洗 → 事件聚合（BGE 中文句向量，模型不可用时回退字符二元组）→ 指标快照（平台内归一化热度、增速、供给采样、头部集中度、BOI、生命周期）
  - [x] 账号画像（手动 + 历史作品派生标签）、推荐打分（MMR 多样性）与推荐理由
  - [x] 大模型选题生成（evidence_id 引用、Pydantic 校验、重试、模板兜底）
  - [x] 定时采集与供给采样刷新、采集日志、数据看板 `/dashboard`
  - [x] 账号历史作品与方案反馈接口
  - [x] Redis 缓存（事件列表/详情/供给/统计，Redis 不可用时自动跳过）
  - [x] MySQL 8.0.44 默认运行，SQLite 兼容回退；SQLite 与 MySQL 双库测试通过
    - 演示数据已从 SQLite 迁移到 MySQL；迁移脚本见 `backend/scripts/migrate_sqlite_to_mysql.py`
  - [x] 接口文档 `/docs` 与接口示例 `backend/docs/api-examples/`
- [x] 供给侧数据验证（新增作品数 / 头部集中度）
  - B 站公开搜索采样写入 `supply_work`，有采样时接入 `supply_24h`、`head_concentration` 和 BOI；无采样时回退到原始条目数
  - 注意：B 站搜索按相关度返回，属于采样口径，不是平台全量新增作品数
  - 探测/刷新脚本与说明见 [backend/README.md](backend/README.md)
- [x] 前端接入真实接口（Vue 3 + Vite + TypeScript + Pinia + Element Plus + ECharts）
  - [x] 全局布局、账号切换与三套后端数据源封装
  - [x] 热点雷达：平台/领域/阶段筛选、搜索、48h 微曲线、生命周期与采集健康度
  - [x] 事件详情：热度曲线、热度 vs 供给、关键指标、阶段时间轴、供给 Top5 与来源原文
  - [x] 选题推荐：账号画像、历史作品表现、6 维分项解释、生成选题、切换账号
  - [x] 方案详情：3 个标题候选、切入角度、钩子、6 镜分镜、证据链、风险与反馈
  - [x] 评估看板、账号管理、数据看板，全部调用真实 API
  - [x] 移动端响应式布局（底部导航）
- [ ] 评估：回溯式离线评估 + 人工盲评 + 消融实验
  - [x] 回溯式离线评估与指标回填脚本（`scripts/backfill_metrics.py`、`scripts/evaluate.py`）
  - [ ] 人工盲评、消融实验
- [ ] 论文撰写

后端核心链路（采集 → 指标 → 账号 → 推荐 → 生成 → 反馈 → 评估）与前端核心页面均已打通；剩余主要是真实数据积累、人工评测和论文实验。

## 目录结构

```
.
├── backend/                     # 后端（FastAPI）
│   ├── app/
│   │   ├── main.py              # 服务入口、路由注册
│   │   ├── models/              # 数据表模型
│   │   ├── services/            # 采集/清洗/聚类/指标/推荐/生成/评估/管线
│   │   ├── api/routes/          # 各模块接口
│   │   └── static/dashboard.html# 采集数据看板
│   ├── scripts/                 # 初始化、演示数据、采集、供给刷新、指标回填、评估、MySQL 本地实例与迁移
│   ├── tests/                   # 测试
│   └── docs/api-examples/       # 接口约定示例
├── frontend/                    # 前端（Vue 3 + Vite + TypeScript）
│   ├── src/api/                 # 接口封装与类型
│   ├── src/components/          # 布局、图表、分数条、阶段徽章等
│   ├── src/views/               # 7 个页面
│   └── src/stores/              # 账号与全局状态
├── work/                        # 界面设计稿与前后端实际页面截图
├── 毕设目标澄清与初步工作方向.md
├── 项目架构说明.md
└── 界面效果说明.md
```

## 快速开始

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 start
python scripts/init_db.py
python scripts/seed_demo.py
uvicorn app.main:app --port 8000
```

> Windows PowerShell 下，把 `python3` 换成 `python`，把 `source .venv/bin/activate` 换成 `.\.venv\Scripts\Activate.ps1`，其余命令相同。数据库默认是项目专用本地 MySQL 8（`127.0.0.1:3307`），Windows 上先执行 `powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 start`；macOS/Linux 可使用 `backend/docker-compose.yml` 的 MySQL（已发布到 3307）或已有 MySQL 8，先按 [backend/README.md](backend/README.md) 建库建用户。首次运行会下载 BGE 中文句向量模型；Hugging Face 不可直连时，`.env` 已配置 `HF_ENDPOINT=https://hf-mirror.com`。Redis 未启动时缓存会自动跳过。大模型默认指向智谱 BigModel 的 `glm-4.7-flash`，在 `backend/.env` 填 `LLM_API_KEY` 后重新生成方案即可启用。

可选：立即刷新供给侧采样、回填历史指标并跑一次回溯评估：

```bash
python scripts/backfill_metrics.py --hours 48 --reset
python scripts/evaluate.py --account-id 1 --horizon-hours 24
python scripts/refresh_supply.py --limit 5 --pages 1
```

- 后端接口文档：http://127.0.0.1:8000/docs
- 后端静态采集看板：http://127.0.0.1:8000/dashboard
- 前端数据看板：http://127.0.0.1:5173/dashboard
- 采集数据看板展示原始条目数、聚合事件数、BOI 排行、每日采集量与采集日志

更详细的启动、数据管线与接口说明见 [backend/README.md](backend/README.md)。

## 前端启动

后端运行在 `http://127.0.0.1:8000` 后，另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

打开 http://127.0.0.1:5173 。开发服务器会把 `/api` 和 `/docs` 代理到后端；默认账号为 seed 生成的「小城食记」，另外还有「数码观察」「剧情研究所」可用于演示账号切换。完整说明见 [frontend/README.md](frontend/README.md)。

前端页面截图见 `work/shot/app-*.png`。

## 技术栈

- 后端：Python、FastAPI、SQLAlchemy、MySQL 8（SQLite 兼容回退）、APScheduler
- 事件向量：sentence-transformers、PyTorch、Transformer（BAAI/bge-small-zh-v1.5）
- 缓存：Redis（未启动时自动降级为无缓存）
- 大模型：智谱 BigModel GLM-4.7-Flash（默认）/ DeepSeek / Qwen（OpenAI 兼容接口）
- 前端：Vue 3 + Vite + TypeScript + Pinia + Vue Router + Element Plus + ECharts

## 分支约定

- `main`：稳定可运行版本（里程碑提交）
- `dev`：日常开发分支（功能完成并自测后合入 `main`）
