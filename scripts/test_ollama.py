import time

import httpx

from app.config import get_settings

settings = get_settings()

start = time.monotonic()
response = httpx.post(
    f"{settings.ollama_url}/api/chat",
    json={
        "model": settings.ollama_model,
        "stream": False,
        "messages": [{"role": "user", "content": "Reply with the single word OK."}],
    },
    timeout=settings.llm_timeout_seconds,
)
response.raise_for_status()
print("Model replied:", response.json()["message"]["content"].strip())
print(f"Took {time.monotonic() - start:.1f} seconds")