# 潮汐 TIDE · 短视频热点选题推荐系统

> 本科毕业设计：基于大模型的短视频热点选题推荐系统设计与实现
> 专业：软件工程 ｜ 浙江工业大学

## 一句话定位

现有工具回答「什么在火」，本系统回答「**这个账号、在这个时间点、该不该做、怎么做**」。

选题决策 = **热点（What）× 账号（Who）× 时机（When）**，对应热点事件识别、账号画像匹配、生命周期与供需缺口（BOI）三个核心问题，并由大模型在证据约束下生成可解释的选题方案。

## 当前进度

- [x] 需求梳理与总体方案（见 `毕设目标澄清与初步工作方向.md`、`项目架构说明.md`）
- [x] 前端界面设计稿（样例数据，见 `work/界面示意.html` 与 `work/shot/`）
- [x] 后端骨架：FastAPI + SQLAlchemy（SQLite / MySQL 可切换）
  - [x] 多源采集适配器（微博热榜、B站热搜已接入、Mock 数据源）
  - [x] 清洗 → 事件聚合（字符二元组相似度）→ 指标快照（热度、增速、供给、BOI、生命周期阶段）
  - [x] 账号画像、推荐打分（MMR 多样性）与推荐理由
  - [x] 大模型选题生成（无 API Key 时走模板兜底）
  - [x] 定时采集、采集日志、数据看板 `/dashboard`
  - [x] 接口文档 `/docs` 与接口示例 `backend/docs/api-examples/`
- [ ] 供给侧数据验证（新增作品数 / 头部集中度）
  - 已完成 B 站公开搜索的供给侧采样落库（`supply_work` 表）以及 `GET/POST /api/events/{id}/supply...` 接口；事件与推荐响应中也已带 `supply` 摘要，BOI 口径尚未切换
  - 探测/刷新脚本与说明见 [backend/README.md](backend/README.md)
- [ ] 前端接入真实接口（Vue 3）
- [ ] 评估：回溯式离线评估 + 人工盲评 + 消融实验
- [ ] 论文撰写

## 目录结构

```
.
├── backend/                     # 后端（FastAPI）
│   ├── app/
│   │   ├── main.py              # 服务入口、路由注册
│   │   ├── models/              # 数据表模型
│   │   ├── services/            # 采集/清洗/聚类/指标/推荐/生成/管线
│   │   ├── api/routes/          # 各模块接口
│   │   └── static/dashboard.html# 采集数据看板
│   ├── scripts/                 # 初始化、演示数据、命令行采集与供给刷新
│   ├── tests/                   # 测试
│   └── docs/api-examples/       # 接口约定示例
├── work/                        # 界面设计稿与截图（样例数据）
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
python scripts/init_db.py
python scripts/seed_demo.py
uvicorn app.main:app --port 8000
```

> Windows PowerShell 下，把 `python3` 换成 `python`，把 `source .venv/bin/activate` 换成 `.\.venv\Scripts\Activate.ps1`，其余命令相同。

- 接口文档：http://127.0.0.1:8000/docs
- 数据看板：http://127.0.0.1:8000/dashboard
- 采集数据看板展示原始条目数、聚合事件数、BOI 排行、每日采集量与采集日志

更详细的启动、数据管线与接口说明见 [backend/README.md](backend/README.md)。

## 技术栈

- 后端：Python、FastAPI、SQLAlchemy、SQLite / MySQL、APScheduler
- 大模型：DeepSeek / Qwen（OpenAI 兼容接口）
- 前端（规划）：Vue 3 + Vite + Element Plus + ECharts

## 分支约定

- `main`：稳定可运行版本（里程碑提交）
- `dev`：日常开发分支（功能完成并自测后合入 `main`）
