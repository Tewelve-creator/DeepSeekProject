# DeepSeek 聊天项目 · 规格设计文件(Spec)

> 日期:2026-12-23 | 状态:已确认
> 技术栈:React 19 + TypeScript(前端) / FastAPI + SQLAlchemy 2.0(后端) / MySQL 8(数据库) / Docker Compose(部署)

## 1. 意图与背景

课程综合实训项目:实现一个功能完整的 DeepSeek 网页聊天应用,并以规范的
GitFlow 分支模型、规格/计划文档、容器化部署作为工程过程交付物。
使用者为单课程演示场景(教师/助教验收),不面向公网多租户。

## 2. 目标

| # | 目标 | 验收标准 |
|---|------|----------|
| G1 | 用户注册/登录 | 密码 bcrypt 存储,JWT 会话,未登录不可进聊天页 |
| G2 | 流式对话 | 后端代理 DeepSeek SSE,前端逐 token 渲染 Markdown |
| G3 | 深度思考 | 展示模型 `reasoning_content` 思考过程(可折叠),支持 R1 与 V3 思考模式 |
| G4 | 联网搜索 | 开启后经 Tavily 检索,结果注入上下文,回答附带来源 |
| G5 | 会话管理 | 多会话新建/切换/重命名/删除,消息持久化到 MySQL |
| G6 | 模型切换 | 下拉选择 deepseek-chat / deepseek-reasoner,随请求生效 |
| G7 | 容器化部署 | `docker compose up` 一键启动 前端/后端/MySQL 三容器 |

## 3. 非目标与反目标

- 非目标:支付、多端适配(仅桌面浏览器)、虚拟人/AI 头像、语音输入。
- 反目标:不使用 `dangerouslySetInnerHTML` 渲染模型输出(XSS 风险);
  不在前端暴露 DeepSeek API Key(必须经后端代理);不把密钥提交进仓库。

## 4. 总体架构

```
浏览器 ──HTTP──> Nginx(前端容器,静态资源 + /api 反向代理,关闭缓冲以支持 SSE)
                    │ /api/*
                    ▼
              FastAPI 后端容器 ──SSE 透传──> api.deepseek.com
                    │ 异步 SQLAlchemy(aiomysql)
                    ▼
              MySQL 8 容器/本机实例
```

配置注入:仓库根目录 `.env` 统一存放数据库账号密码与 API Key,
后端经 `pydantic-settings` 读取;Docker Compose 同样从该文件取值。
该文件被 `.gitignore` 排除,提供 `.env.example` 作为模板。

## 5. 数据库设计(MySQL / utf8mb4)

```
users      (id PK AI, username UNIQUE(64), password_hash(128), created_at)
sessions   (id PK AI, user_id FK→users, title VARCHAR(255), created_at, updated_at)
messages   (id PK AI, session_id FK→sessions, role ENUM(user/assistant),
            content TEXT, reasoning TEXT NULL, created_at)
```

- 会话标题自动取首条用户消息前 24 字符,支持重命名。
- 删除会话级联删除其消息。

## 6. API 规格(前缀 /api)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/register | 注册 {username, password} → {token} |
| POST | /api/auth/login | 登录 → {token} |
| GET | /api/auth/me | 当前用户信息 |
| GET | /api/sessions | 会话列表(按更新时间倒序) |
| POST | /api/sessions | 新建会话 {title?} |
| PATCH | /api/sessions/{id} | 重命名 {title} |
| DELETE | /api/sessions/{id} | 删除会话及消息 |
| GET | /api/sessions/{id}/messages | 历史消息 |
| POST | /api/chat/stream | 流式对话(SSE,见下) |
| GET | /api/health | 健康检查(Docker 探针) |

除 health 外均需 `Authorization: Bearer <JWT>`。

### 流式对话契约

请求:`{session_id, content, model, enable_thinking, enable_web_search}`

响应 `text/event-stream`,每个事件 `data:` 为一行 JSON:

```json
{"type":"reasoning","delta":"思考增量"}
{"type":"content","delta":"回答增量"}
{"type":"done"}
{"type":"error","message":"错误说明"}
```

后端职责:落库用户消息 → 组装最近 20 条上下文 → (可选)Tavily 检索注入
system 消息 → 透传 DeepSeek 增量 → 流结束落库助手消息(含 reasoning)。

## 7. 前端页面

- 登录页:登录/注册双 Tab,表单校验,错误提示。
- 聊天页:左侧会话栏(新建/切换/重命名/删除);顶部工具条
  (模型下拉、深度思考开关、联网搜索开关、退出);消息区
  (助手消息 = 可折叠"思考过程" + react-markdown/remark-gfm 流式正文,
  光标闪烁指示生成中);底部输入框(Enter 发送,停止生成按钮)。

## 8. 关键决策记录

| 决策 | 选择 | 理由 |
|------|------|------|
| SSE 实现 | FastAPI 原生 `fastapi.sse.EventSourceResponse` | 官方教程模式,支持 POST + 自动 JSON 编码 |
| 数据库驱动 | SQLAlchemy async + aiomysql | 与 uvicorn 全异步链路一致 |
| 深度思考 | R1 模型 + V3 `thinking:{type:enabled}` 双通道 | 覆盖两家模型的真实思考输出 |
| 联网搜索 | Tavily(后端聚合注入) | DeepSeek 无原生搜索 API;免费额度;一次检索+上下文注入即可验证功能 |
| 密码/令牌 | bcrypt + PyJWT(HS256, 7 天) | 成熟、无额外服务依赖 |
| 生产静态服务 | Nginx 容器反代 /api 且 `proxy_buffering off` | 保证 SSE 不被缓冲 |
