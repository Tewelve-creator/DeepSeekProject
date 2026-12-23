# 部署指南

## 方式一:本机开发模式(前后端热调试)

前置:本机已装 Node 18+、Python 3.10+、MySQL 8,并已填写根目录 `.env`。

```bash
# 1. 后端
cd backend
py -3 -m venv .venv
.venv\Scripts\activate          # Windows;Linux/macOS 用 source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2. 前端(另开终端)
cd frontend
npm install
npm run dev                     # http://localhost:5173,/api 已代理到 8000
```

后端启动时自动执行:创建数据库(若无权限则跳过)→ 创建表结构。

## 方式二:Docker 容器化部署(交付验收模式)

```bash
# 1. 确保根目录 .env 已填写 DEEPSEEK_API_KEY(数据库将使用容器内置 MySQL)
# 2. 构建并启动三个容器(前端 3000 / 后端 8000 / MySQL 3307)
docker compose up -d --build

# 3. 访问 http://localhost:3000
# 4. 查看日志 / 停止
docker compose logs -f backend
docker compose down             # 加 -v 会连同数据库数据一起删除
```

| 容器 | 镜像/构建 | 端口 | 说明 |
|------|-----------|------|------|
| ds_frontend | frontend/Dockerfile(node 构建 + nginx) | 3000→80 | 静态资源 + /api 反代(已关缓冲支持 SSE) |
| ds_backend | backend/Dockerfile(python:3.12-slim) | 8000→8000 | FastAPI,启动时自动建表 |
| ds_mysql | mysql:8.0 | 3307→3306 | 独立账号 ds_app,数据存 volume `mysql_data` |

## 常见问题

| 现象 | 处理 |
|------|------|
| 修改了 `.env` 的 `DB_NAME` 后容器起不来 | 卷里只有旧库:`docker compose down -v` 后重启 |
| 国内网络拉取 pip/npm 慢 | 两个 Dockerfile 默认已用清华/npmmirror 源 |
| 回答区不流式、一次性蹦出 | 检查是否用了自己的反代且未关缓冲(内置 nginx.conf 已处理) |
| 前端起不来,3000 端口被占 | 改 compose 中 `3000:80` 的左侧端口 |
| 想验证整条链路但没有 DeepSeek Key | `python scripts/mock_deepseek.py` 起模拟上游,后端设 `DEEPSEEK_BASE_URL=http://127.0.0.1:8124` 即可看到完整流式效果 |

## 冒烟测试

```bash
# 无真实 Key 的端到端验证(mock 上游)
python scripts/mock_deepseek.py &          # 模拟 DeepSeek 流式接口
cd backend && DATABASE_URL=sqlite+aiosqlite:///./test.db \
  DEEPSEEK_API_KEY=mock DEEPSEEK_BASE_URL=http://127.0.0.1:8124 \
  uvicorn app.main:app --port 8123 &
python scripts/smoke_test.py http://127.0.0.1:8123   # 22 项断言 ALL PASSED
```
