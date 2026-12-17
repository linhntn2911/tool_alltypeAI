"""Pydantic schemas for TK Studio API endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str = "TK Studio"
    version: str = "0.1.0"


class AccountCreateRequest(BaseModel):
    label: str = Field(..., min_length=1, max_length=120)
    cookies: list[dict[str, Any]] | str


class CookieConnectRequest(BaseModel):
    label: str = "Muse Account"
    cookies: list[dict[str, Any]] | str


class AccountView(BaseModel):
    id: str
    label: str
    status: str
    enabled: bool
    quota_remaining: int | None = None
    last_checked_at: str | None = None
    last_error: str | None = None
    created_at: str
    cookie_count: int = 0


class ProxyConfigRequest(BaseModel):
    enabled: bool = False
    scheme: str = "http"
    host: str = ""
    port: int = 8080
    username: str = ""
    password: str = ""


class ProxyConfigView(BaseModel):
    enabled: bool
    scheme: str
    host: str
    port: int
    username: str
    password_masked: str = ""


class GeminiConfigRequest(BaseModel):
    api_key: str = ""
    default_model: str = "gemini-2.5-flash"


class GeminiConfigView(BaseModel):
    active: bool
    default_model: str
    api_key_masked: str = ""


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "muse"
    messages: list[ChatMessage]
    temperature: float | None = None
    max_tokens: int | None = None
    stream: bool = False


class ResponsesRequest(BaseModel):
    model: str = "muse"
    input: str | list[dict[str, Any]]
