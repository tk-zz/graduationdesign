# 潮汐 TIDE · 前端

短视频热点选题推荐系统前端，使用真实后端接口。

技术栈：Vue 3 + Vite + TypeScript + Pinia + Vue Router + Element Plus + ECharts。

## 页面

| 路由 | 页面 | 说明 |
|---|---|---|
| `/radar` | 热点雷达 | 平台/领域/阶段筛选、搜索、排序、48h 微曲线、生命周期、今日优先事件、采集健康度 |
| `/events/:id` | 事件详情 | 热度曲线、热度 vs 供给、6 个关键指标、阶段时间轴、供给 Top5、来源原文 |
| `/recommend` | 选题推荐 | 当前账号画像、历史作品表现、6 维分项条、推荐理由、生成选题、切换账号 |
| `/plans/:id` | 选题详情 | 标题候选、切入角度、前 3 秒钩子、6 镜分镜、证据链、质量自评、风险、反馈与导出 |
| `/evaluation` | 评估看板 | 回测窗口、推荐 vs 纯热榜基线的命中率/匹配度/未来热度，逐窗口明细 |
| `/accounts` | 账号管理 | 新建账号、编辑画像、添加/删除历史作品、查看作品派生标签 |
| `/dashboard` | 数据看板 | 原始条目、聚合事件、BOI 排行、每日采集量、采集日志、事件明细 |

全局顶栏包含数据更新时间、覆盖平台和账号切换。手机端窄屏下侧边栏切换为底部导航。

## 启动

先启动后端（默认 `127.0.0.1:8000`），例如：

```bash
cd backend
powershell -ExecutionPolicy Bypass -File scripts\local_mysql.ps1 start
python scripts/init_db.py
python scripts/seed_demo.py
uvicorn app.main:app --port 8000
```

上面的 MySQL 启动命令适用于 Windows 的项目专用实例；macOS/Linux 或已有 MySQL 8 请先按 [后端 README](../backend/README.md) 启动数据库。

再启动前端：

```bash
cd frontend
npm install
npm run dev
```

打开 http://127.0.0.1:5173 。

Vite 开发服务器会把 `/api`、`/docs`、`/redoc`、`/openapi.json` 代理到 `http://127.0.0.1:8000`。`/dashboard` 保留给前端 SPA 路由；后端的旧版静态看板仍可直接访问 `http://127.0.0.1:8000/dashboard`。

## 配置

默认 API 前缀是 `/api`，走 Vite 代理；可以复制 `.env.example` 为 `.env.local` 后修改：

```env
VITE_API_BASE_URL=/api
```

如果前后端分别部署，可以把地址改成后端完整地址，例如 `http://127.0.0.1:8000/api`。

## 脚本

```bash
npm run dev        # 本地开发
npm run typecheck  # vue-tsc 类型检查
npm run build      # 类型检查 + 生产构建
npm run preview    # 预览构建产物
```

## 与后端的约定

- 事件列表使用 `/api/events`，响应里的 `sparkline` 是前端画 48h 微曲线的数据。
- 评估看板调用 `/api/evaluation?account_id=...&horizon_hours=24&top_k=4`；该接口由后端只读运行回溯评估。
- 生成选题调用 `POST /api/plans`，参数是某条推荐的 `id`（推荐项级 ID）。
- 方案反馈调用 `POST /api/plans/{id}/feedback`，支持 `accept` / `reject` / `favorite`。
- 前端只做展示，不计算 BOI、推荐分等业务指标；评分与过滤都在后端。
- 推荐卡片上的「收藏」是浏览器本地备选，不参与后端调权；方案详情里的采纳/放弃/收藏会写入后端反馈。
- 方案详情支持下载 Markdown 完整方案与 CSV 分镜表。

## 演示数据

`backend/scripts/seed_demo.py` 会生成三个演示账号及历史作品：

- 小城食记（美食探店）
- 数码观察（数码测评）
- 剧情研究所（剧情解说）

可以在顶栏或选题推荐页左下角切换账号，观察同一批事件的不同排序。重新 seed 的账户数据在 `backend/data/tide.db`，不随 Git 提交。

## 页面截图

前端实际运行截图见 `../work/shot/`：

- [热点雷达](../work/shot/app-radar.png)
- [事件详情](../work/shot/app-event-detail.png)
- [选题推荐](../work/shot/app-recommend.png)
- [选题详情](../work/shot/app-plan-detail.png)
- [评估看板](../work/shot/app-evaluation.png)
- [账号管理](../work/shot/app-accounts.png)
- [数据看板](../work/shot/app-dashboard.png)
- [移动端热点雷达](../work/shot/app-radar-mobile.png)

## 已知说明

- 后端的质量评分在未配置 `LLM_API_KEY` 时为模板兜底占位（0 分），方案页会明确显示“暂无评分”。
- 评估基于示例/Mock 数据时，推荐版全局热度命中率可能低于纯热榜基线，同时账号匹配度更高；页面已给出解释，结论需用真实数据与人工评测验证。
- 监控/评估接口按需运行，数据量较大时评估页会有加载过程。
- 设计稿中的“12h 预测虚线”和“重复投放相似度检查”后端尚未提供对应服务，当前页面没有绘制这两块；方案标题可以切换用于导出，但暂不编辑回写。
