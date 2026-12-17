"""Abstract driver interface for upstream AI communication."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseDriver(ABC):
    """Base contract for Browser, HTTP, and Mock drivers."""

    name: str = "base"

    @abstractmethod
    async def startup(self) -> None:
        """Initialize driver resources."""

    @abstractmethod
    async def shutdown(self) -> None:
        """Cleanly release driver resources."""

    @abstractmethod
    async def health(self) -> dict[str, Any]:
        """Return driver readiness and diagnostic info."""

    @abstractmethod
    async def chat_complete(
        self,
        *,
        model: str,
        messages: list[dict[str, str]],
        account_id: str | None = None,
        cookies: list[dict[str, Any]] | None = None,
        proxy_url: str | None = None,
    ) -> dict[str, Any]:
        """Execute a chat completion request and return OpenAI-style choice payload."""
