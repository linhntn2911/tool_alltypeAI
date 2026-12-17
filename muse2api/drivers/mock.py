"""Deterministic mock driver for offline testing and development."""

from __future__ import annotations

from typing import Any

from muse2api.drivers.base import BaseDriver


class MockDriver(BaseDriver):
    """In-memory mock driver returning deterministic responses."""

    name = "mock"

    def __init__(self) -> None:
        self.started = False
        self.calls: list[dict[str, Any]] = []

    async def startup(self) -> None:
        self.started = True

    async def shutdown(self) -> None:
        self.started = False

    async def health(self) -> dict[str, Any]:
        return {"driver": self.name, "ready": True, "started": self.started}

    async def chat_complete(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        account_id: str | None = None,
        cookies: list[dict[str, Any]] | None = None,
        proxy_url: str | None = None,
    ) -> dict[str, Any]:
        self.calls.append({"model": model, "messages": messages, "account_id": account_id})
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        return {
            "content": f"[mock:{model}] {last_user}".strip(),
            "finish_reason": "stop",
            "usage": {"prompt_tokens": len(last_user.split()), "completion_tokens": 8, "total_tokens": len(last_user.split()) + 8},
        }
