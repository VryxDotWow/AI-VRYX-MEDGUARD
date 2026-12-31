"""Free web search adapter. Uses DDGS; search is best-effort and may be rate-limited."""
import asyncio
from ddgs import DDGS
from app.settings import settings

async def search_web(query: str) -> dict:
    if not query.strip():
        return {"status": "skipped", "results": []}
    def _run():
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=settings.web_search_max_results))
    try:
        results = await asyncio.to_thread(_run)
        return {"status": "ok" if results else "no_results", "provider": "DuckDuckGo via DDGS", "results": results}
    except Exception as exc:
        return {"status": "unavailable", "provider": "DuckDuckGo via DDGS", "results": [], "error": str(exc)[:300]}
