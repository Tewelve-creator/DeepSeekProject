# 作业评分点 · 交付对照表

## 一、工程要求(50 分)

| # | 评分点 | 交付物 / 证据 |
|---|--------|----------------|
| 1 | 前后端初始化与配置(React/FastAPI/MySQL) | `frontend/`(Vite+React19+TS)、`backend/`(FastAPI+SQLAlchemy async+aiomysql)、`.env` 统一配置 |
| 2 | 规格设计文件、计划文档 | `docs/spec.md`、`docs/plan.md` |
| 3 | GitFlow 设计与严格遵守 | `docs/gitflow.md`;`git log --graph` 可见 main/dev/feature 三层、任务均 --no-ff 合回 dev、main 零直接提交 |
| 4 | dev 推送远程 + PR 合并 main | dev 分支已就绪(本地);推送与 PR 由开发者执行,步骤见 `docs/gitflow.md` §5 |
| 5 | main 保护(禁删除/禁推送/合并需 PR) | 配置步骤与 gh 命令见 `docs/gitflow.md` §4 |
| 6 | Docker 容器化部署 | `backend/Dockerfile`、`frontend/Dockerfile`、`docker compose up -d --build` |
| 7 | AI 生成前后端 Dockerfile | 同上(多阶段构建、镜像源可覆盖) |
| 8 | compose 编排前端/后端/数据库三容器 | `docker-compose.yml`:ds_frontend(3000)/ds_backend(8000)/ds_mysql(3307)+健康检查+依赖顺序 |

## 二、开发任务(50 分)

| # | 功能点 | 实现位置 | 验证方式 |
|---|--------|----------|----------|
| 1 | 功能运行正常无报错 | 全栈 | `scripts/smoke_test.py` 真实环境 20/20 PASS |
| 2 | 登录、注册 | `backend/app/routers/auth_routes.py`(bcrypt+JWT)、`frontend/src/pages/LoginPage.tsx` | 冒烟断言:注册/登录/401/409/422 |
| 3 | Markdown 流式渲染 | `frontend/src/components/MarkdownView.tsx`(react-markdown+remark-gfm)、后端 SSE `_sse()` 分帧 | 浏览器可见逐 token 渲染;冒烟断言 content 增量 |
| 4 | 深度思考 | `backend/app/deepseek.py` 解析 `reasoning_content`;V3 `thinking` 参数 + R1;`MessageBubble.tsx` 折叠面板 | 冒烟断言:R1 流含 reasoning 且 done 收尾 |
| 5 | 联网搜索 | `backend/app/search.py`(Tavily 检索→注入 system 上下文→标注来源) | 冒烟断言:开启搜索的回答含检索注入后的正常产出 |
| 6 | 会话管理 | `backend/app/routers/session_routes.py` CRUD+归属校验;侧栏 UI;消息落库/自动标题 | 冒烟断言:新建/列表/重命名/删除/历史 |
| 7 | 模型切换 | 前端工具栏下拉 → `ChatReq.model` → DeepSeek 请求体 | 下拉切换 V3/R1 即时生效 |

## 三、快速验收路径

```bash
# 1. 看分支模型
git log --oneline --graph --all

# 2. 起服务(开发模式)
cd backend && uvicorn app.main:app --port 8000
cd frontend && npm run dev

# 3. 或容器模式
docker compose up -d --build && start http://localhost:3000

# 4. 跑自测
python scripts/smoke_test.py http://localhost:8000
```
