"""联网搜索(Tavily)。检索结果注入 system 上下文后交给 DeepSeek 生成。"""
import json

import httpx

from .config import get_settings


class SearchError(RuntimeError):
    """搜索失败,消息可直接展示给用户。"""


async def web_search(query: str, max_results: int = 5) -> list[dict]:
    """返回 [{title, url, content}, ...];未配置 Key 或请求失败时抛 SearchError。"""
    settings = get_settings()
    if not settings.tavily_api_key:
        raise SearchError("未配置 TAVILY_API_KEY(编辑根目录 .env),暂无法使用联网搜索")

    async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
        resp = await client.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {settings.tavily_api_key}"},
            json={
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
                "include_answer": False,
            },
        )
        if resp.status_code != 200:
            raise SearchError(f"搜索服务返回 HTTP {resp.status_code}")
        results = resp.json().get("results") or []

    return [
        {
            "title": (r.get("title") or "").strip(),
            "url": (r.get("url") or "").strip(),
            "content": (r.get("content") or "").strip()[:500],
        }
        for r in results[:max_results]
    ]


def build_search_context(query: str, results: list[dict]) -> str:
    """把检索结果格式化为注入模型的 system 消息。"""
    blocks = []
    for i, r in enumerate(results, 1):
        blocks.append(f"[{i}] {r['title']}\nURL: {r['url']}\n摘要: {r['content']}")
    return (
        "你具备联网搜索能力。以下是针对用户最新问题的实时搜索结果,"
        "请优先依据其中信息回答,并在相关处标注来源编号(如 [1]):\n\n"
        f"检索词: {query}\n\n" + "\n\n".join(blocks) + f"\n\n原始 JSON:{json.dumps(results, ensure_ascii=False)[:3000]}"
    )
