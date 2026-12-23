# DeepSeek 智能对话

基于 **React + FastAPI + MySQL** 的全栈 AI 聊天应用,支持流式 Markdown 渲染、
深度思考(展示推理过程)、联网搜索、多会话管理与模型切换,使用 Docker Compose
完成前端 / 后端 / 数据库三容器编排部署。

## 功能一览

| 功能 | 说明 |
|------|------|
| 注册 / 登录 | 密码 bcrypt 哈希,JWT 鉴权(7 天有效) |
| 流式对话 | 后端代理 DeepSeek SSE,前端逐 token 渲染 Markdown(react-markdown + GFM) |
| 深度思考 | 展示 `reasoning_content` 推理过程,可折叠;支持 R1 与 V3 思考模式 |
| 联网搜索 | Tavily 实时检索,结果注入上下文,回答标注来源 |
| 会话管理 | 新建 / 切换 / 重命名 / 删除,消息持久化 MySQL,自动取标题 |
| 模型切换 | DeepSeek-V3 / DeepSeek-R1 下拉切换,即时生效 |

## 快速开始(开发模式)

```bash
# 1) 填写根目录 .env(数据库账号密码、DEEPSEEK_API_KEY 等)
# 2) 后端
cd backend
py -3 -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# 3) 前端(另开终端)
cd frontend
npm install
npm run dev        # 打开 http://localhost:5173
```

## Docker 部署(验收模式)

```bash
docker compose up -d --build
# 前端 http://localhost:3000  后端 http://localhost:8000  MySQL 127.0.0.1:3307
```

详见 [docs/deploy.md](docs/deploy.md)。

## 项目结构

```
├── backend/          FastAPI 后端(auth/sessions/chat 路由、DeepSeek/Tavily 客户端)
├── frontend/         React 19 + Vite + TypeScript 前端
├── docs/             规格设计(spec)、开发计划(plan)、GitFlow 规范、部署指南
├── scripts/          冒烟测试(smoke_test.py)、上游模拟器的(mock_deepseek.py)
├── docker-compose.yml
└── .env              本机配置(不入库,模板见 .env.example)
```

## GitFlow

`main`(受保护,仅 PR)← `dev`(集成)← `feature/NN-<主题>`(任务)。
规则与 Agent 铁律见 [docs/gitflow.md](docs/gitflow.md)。

## 自测

```bash
python scripts/mock_deepseek.py            # 无 Key 时模拟上游
python scripts/smoke_test.py <base_url>    # 22 项断言
```
