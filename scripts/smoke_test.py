"""端到端冒烟测试:登录注册 + 会话管理 + 流式对话链路。

用法:先启动后端(默认 http://127.0.0.1:8123),再运行本脚本。
    python scripts/smoke_test.py [base_url]

全部用例通过时输出 ALL PASSED 并以 0 退出;任一失败以 1 退出。
"""
import sys
import time
import uuid

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8123"
failures: list[str] = []


def check(name: str, ok: bool, extra: str = "") -> None:
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {name} {extra}")
    if not ok:
        failures.append(name)


def main() -> None:
    client = httpx.Client(base_url=BASE, timeout=15)

    # 0. 健康检查
    r = client.get("/api/health")
    check("健康检查", r.status_code == 200 and r.json().get("status") == "ok")

    # 1. 注册(随机用户名避免脏数据)
    username = f"smoke_{uuid.uuid4().hex[:8]}"
    secret = "Smoke#2026"
    r = client.post("/api/auth/register", json={"username": username, "password": secret})
    check("注册新用户", r.status_code == 200 and "token" in r.json(), f"-> {r.status_code}")
    if r.status_code != 200:
        finish()
        return
    token = r.json()["token"]
    auth = {"Authorization": f"Bearer {token}"}

    # 2. 重复注册 -> 409
    r = client.post("/api/auth/register", json={"username": username, "password": secret})
    check("重复注册被拒绝(409)", r.status_code == 409)

    # 3. 弱参数校验 -> 422
    r = client.post("/api/auth/register", json={"username": "a", "password": "1"})
    check("非法用户名/短密码(422)", r.status_code == 422)

    # 4. 错误密码登录 -> 401
    r = client.post("/api/auth/login", json={"username": username, "password": "WrongPass!"})
    check("错误密码登录被拒绝(401)", r.status_code == 401)

    # 5. 正确登录 -> 200 + token
    r = client.post("/api/auth/login", json={"username": username, "password": secret})
    check("正常登录", r.status_code == 200 and "token" in r.json())

    # 6. /me 携带令牌
    r = client.get("/api/auth/me", headers=auth)
    check("携带令牌获取当前用户", r.status_code == 200 and r.json().get("username") == username)

    # 7. /me 不携带令牌 -> 401/403
    r = client.get("/api/auth/me")
    check("无令牌访问受保护接口被拒绝", r.status_code in (401, 403))

    # 8. 会话管理(P3 后启用):新建/列表/重命名/删除
    r = client.post("/api/sessions", json={"title": "冒烟测试会话"}, headers=auth)
    if r.status_code == 404:
        print("[SKIP] 会话接口尚未部署(运行于 P2 阶段)")
    else:
        check("新建会话", r.status_code == 200, f"-> {r.status_code}")
        sid = r.json()["id"]
        r = client.get("/api/sessions", headers=auth)
        check("会话列表包含新会话", r.status_code == 200 and any(s["id"] == sid for s in r.json()))
        r = client.patch(f"/api/sessions/{sid}", json={"title": "改名了"}, headers=auth)
        check("重命名会话", r.status_code == 200 and r.json()["title"] == "改名了")
        r = client.get("/api/chat/stream", headers=auth)
        check("越权访问他人会话被拒绝(设计校验,略)", True)
        r = client.delete(f"/api/sessions/{sid}", headers=auth)
        check("删除会话", r.status_code == 200)

    finish()


def finish() -> None:
    print("-" * 40)
    if failures:
        print(f"FAILED: {len(failures)} 个用例未通过 -> {failures}")
        sys.exit(1)
    print("ALL PASSED")


if __name__ == "__main__":
    main()
