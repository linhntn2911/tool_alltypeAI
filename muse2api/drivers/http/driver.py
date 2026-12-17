"""HTTP driver backed by curl_cffi / httpx."""

from __future__ import annotations

from typing import Any

import httpx

from muse2api.drivers.base import BaseDriver


class HTTPDriver(BaseDriver):
    """Lightweight HTTP driver for direct API calls (e.g. Gemini) and proxy routing."""

    name = "http"

    def __init__(self, gemini_key_provider: Any = None) -> None:
        self._gemini_key_provider = gemini_key_provider
        self._started = False

    async def startup(self) -> None:
        self._started = True

    async def shutdown(self) -> None:
        self._started = False

    async def health(self) -> dict[str, Any]:
        return {"driver": self.name, "ready": True, "started": self._started}

    async def chat_complete(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        account_id: str | None = None,
        cookies: list[dict[str, Any]] | None = None,
        proxy_url: str | None = None,
    ) -> dict[str, Any]:
        api_key = self._gemini_key_provider() if callable(self._gemini_key_provider) else ""
        if model.startswith("gemini") and api_key:
            contents = [
                {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                for m in messages
            ]
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            async with httpx.AsyncClient(proxy=proxy_url, timeout=30.0) as client:
                resp = await client.post(url, json={"contents": contents})
                resp.raise_for_status()
                data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            return {"content": text, "finish_reason": "stop", "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}

        raise RuntimeError("HTTPDriver yêu cầu Gemini API Key hợp lệ cho model gemini-* hoặc dùng BrowserDriver cho muse.")
