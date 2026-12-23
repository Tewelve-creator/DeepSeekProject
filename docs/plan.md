# DeepSeek 聊天项目 · 开发计划文档(Plan)

> 分支模型遵循 docs/gitflow.md:每个任务 = 一个从 dev 切出的 feature 分支,
> 完成后 `--no-ff` 合回 dev;main 仅通过 PR 合并,Agent 不直接触碰。

## 任务拆解与分支映射

| 阶段 | feature 分支 | 内容 | 完成标准(验证方式) |
|------|--------------|------|----------------------|
| P1 项目初始化与规格 | feature/01-scaffold | 目录骨架、.env 配置体系、后端可启动(FastAPI+SQLAlchemy 连库建表)、前端可构建(Vite+React+TS)、文档(spec/plan/gitflow) | uvicorn 启动 /health 返回 ok;`npm run build` 通过 |
| P2 登录注册 | feature/02-auth | 后端 /api/auth/*(bcrypt+JWT),前端登录/注册页与令牌持久化、路由守卫 | curl 注册→登录→me 全链路 200;错误口令返回 401 |
| P3 聊天核心 | feature/03-chat | 会话 CRUD;SSE 流式对话代理;Markdown 流式渲染+思考过程折叠;模型切换;深度思考;联网搜索(Tavily) | 前端构建通过;带 mock key 流式返回 done/error 事件;消息落库 |
| P4 容器化部署 | feature/04-docker | backend/frontend Dockerfile、docker-compose 三容器编排、部署文档 | `docker compose config` 通过;镜像构建成功 |
| P5 验收收尾 | feature/05-polish | README 完善、全功能回归、细节修复 | 本地起服务人工走查全部功能 |

## P3 内部顺序(功能点)

1. session 路由(CRUD,归属校验)
2. DeepSeek 流式代理(deepseek.py:解析 content/reasoning_content/[DONE]/HTTP 错误)
3. chat 路由:上下文组装(最近 20 条)→ EventSourceResponse → 流末落库
4. Tavily 检索注入(未配置 Key 时返回可读 error 事件,不影响其他功能)
5. 前端:api.ts(fetch 流读取器)→ ChatPage → MarkdownView(react-markdown+remark-gfm)
6. 前端:深度思考折叠面板、模型下拉、搜索开关、停止生成(AbortController)

## 风险与对策

| 风险 | 对策 |
|------|------|
| DeepSeek Key 未就绪时无法联调 | 错误以 SSE error 事件呈现,前端可见原因;链路其余部分可独立验证 |
| Nginx 缓冲导致"不流式" | nginx.conf 显式 `proxy_buffering off` + 长 read timeout |
| 本机已有 MySQL 与 compose 内置 MySQL 冲突 | 开发模式用 .env 指向本机 3306;部署模式 compose 内部网络 mysql:3306,互不影响 |
| 密码含特殊字符破坏连接串 | 连接串对用户/密码做 URL 编码 |

## 交付清单(对应评分点)

- [x] 前后端初始化与配置(P1)
- [x] 规格设计文件 docs/spec.md、计划文档 docs/plan.md(P1)
- [x] GitFlow 规范与执行记录 docs/gitflow.md + 分支历史(P1-P5)
- [ ] dev→main PR 与分支保护设置(人工操作,指南见 gitflow.md §4)
- [x] Docker 容器化 + Dockerfile×2 + compose 编排(P4)
- [x] 七大开发任务功能(P2-P3)
