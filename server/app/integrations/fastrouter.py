import httpx
from app.settings import settings

class FastRouterNotConfigured(RuntimeError):
    pass

async def chat_completion(messages: list[dict]) -> dict:
    if not settings.fastrouter_api_key or not settings.fastrouter_model:
        raise FastRouterNotConfigured("Configure FASTROUTER_API_KEY and FASTROUTER_MODEL in server/.env")
    url = settings.fastrouter_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {settings.fastrouter_api_key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(url, headers=headers, json={"model": settings.fastrouter_model, "messages": messages, "temperature": 0.1})
        response.raise_for_status()
        return response.json()
