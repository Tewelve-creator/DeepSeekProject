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
    # 深度思考首 token 可能较慢,读超时给足
    client = httpx.Client(base_url=BASE, timeout=httpx.Timeout(20.0, read=120.0))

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

    # 8. 会话管理:新建/列表/消息查询/重命名/删除
    r = client.post("/api/sessions", json={"title": "冒烟测试会话"}, headers=auth)
    if r.status_code == 404:
        print("[SKIP] 会话接口尚未部署(运行于 P2 阶段)")
    else:
        check("新建会话", r.status_code == 200, f"-> {r.status_code}")
        sid = r.json()["id"]
        r = client.get("/api/sessions", headers=auth)
        check("会话列表包含新会话", r.status_code == 200 and any(s["id"] == sid for s in r.json()))
        r = client.get(f"/api/sessions/{sid}/messages", headers=auth)
        check("空会话历史消息", r.status_code == 200 and r.json() == [])
        r = client.patch(f"/api/sessions/{sid}", json={"title": "改名了"}, headers=auth)
        check("重命名会话", r.status_code == 200 and r.json()["title"] == "改名了")

        # 9. 流式对话链路(SSE 事件契约)
        r = client.get(f"/api/sessions/{sid}/messages", headers=auth)
        req_body = {
            "session_id": sid,
            "content": "你好,介绍一下 Rust 的所有权机制",
            "model": "deepseek-chat",
            "enable_thinking": True,
            "enable_web_search": False,
        }
        with client.stream("POST", "/api/chat/stream", json=req_body, headers=auth) as s:
            ctype = s.headers.get("content-type", "")
            check("对话返回 SSE 流", s.status_code == 200 and "text/event-stream" in ctype,
                  f"-> {s.status_code} {ctype}")
            events = []
            for line in s.iter_lines():
                if line.startswith("data:"):
                    import json as _json
                    events.append(_json.loads(line[5:].strip()))
            types = [e.get("type") for e in events]
            # 未配置 Key 时应得到可读 error;配置后应有 content/done。两者都算链路通。
            reached_model = "content" in types or "reasoning" in types
            clean_error = types[:2] == ["error"] or "error" in types
            check("流式事件契约(reasoning/content/done/error)", reached_model or clean_error,
                  f"-> {types}")

        # 用户消息应已落库(无论上游是否成功)
        r = client.get(f"/api/sessions/{sid}/messages", headers=auth)
        check("用户消息落库", r.status_code == 200 and any(m["role"] == "user" for m in r.json()))

        # mock 上游模式(SMOKE_EXPECT=mock):要求完整流式与助手落库
        if __import__("os").environ.get("SMOKE_EXPECT") == "mock":
            check("流式含正文增量", "content" in types)
            check("流式以 done 结束", bool(types) and types[-1] == "done")
            check("思考过程增量(reasoning)", "reasoning" in types)
            r = client.get(f"/api/sessions/{sid}/messages", headers=auth)
            assistants = [m for m in r.json() if m["role"] == "assistant"]
            check(
                "助手消息落库(含 reasoning)",
                bool(assistants) and bool(assistants[-1]["content"]) and bool(assistants[-1].get("reasoning")),
            )

        # 10. 不存在的会话应 404
        rr = client.post("/api/chat/stream", json={**req_body, "session_id": 999999}, headers=auth)
        check("非法会话被拒绝(404)", rr.status_code == 404, f"-> {rr.status_code}")

        r = client.delete(f"/api/sessions/{sid}", headers=auth)
        check("删除会话", r.status_code == 200)
        r = client.get(f"/api/sessions/{sid}/messages", headers=auth)
        check("删除后历史不可见(404)", r.status_code == 404)

    # 11. 真实上游专项(SMOKE_REAL=1):联网搜索 + R1 深度思考
    if __import__("os").environ.get("SMOKE_REAL") == "1":
        s = client.post("/api/sessions", json={"title": "真实链路专项"}, headers=auth).json()
        rid = s["id"]

        with client.stream(
            "POST",
            "/api/chat/stream",
            json={
                "session_id": rid,
                "content": "2026年最新的Python稳定版本号是多少?一句话回答。",
                "model": "deepseek-chat",
                "enable_thinking": False,
                "enable_web_search": True,
            },
            headers=auth,
        ) as st:
            web_types = [
                __import__("json").loads(l[5:].strip()).get("type")
                for l in st.iter_lines()
                if l.startswith("data:") and l[5:].strip()
            ]
        check(
            "联网搜索:检索注入后有正常产出",
            "content" in web_types and web_types[-1] == "done",
            f"-> {web_types[:3]}...",
        )

        with client.stream(
            "POST",
            "/api/chat/stream",
            json={
                "session_id": rid,
                "content": "1+1=?",
                "model": "deepseek-reasoner",
                "enable_thinking": True,
                "enable_web_search": False,
            },
            headers=auth,
        ) as st:
            r_types = [
                __import__("json").loads(l[5:].strip()).get("type")
                for l in st.iter_lines()
                if l.startswith("data:") and l[5:].strip()
            ]
        check(
            "R1 深度思考:含 reasoning 增量且以 done 收尾",
            "reasoning" in r_types and r_types[-1] == "done",
            f"-> {set(r_types)}",
        )
        client.delete(f"/api/sessions/{rid}", headers=auth)

    finish()


def finish() -> None:
    print("-" * 40)
    if failures:
        print(f"FAILED: {len(failures)} 个用例未通过 -> {failures}")
        sys.exit(1)
    print("ALL PASSED")


if __name__ == "__main__":
    main()
