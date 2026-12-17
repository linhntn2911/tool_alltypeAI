"""OpenAI-compatible /v1/models endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

router = APIRouter(tags=["models"])

AVAILABLE_MODELS = [
    {"id": "muse", "object": "model", "owned_by": "muse.ai", "description": "Default muse.ai assistant"},
    {"id": "gemini-2.5-flash", "object": "model", "owned_by": "google", "description": "Google Gemini 2.5 Flash"},
    {"id": "gemini-2.5-flash-lite", "object": "model", "owned_by": "google", "description": "Google Gemini 2.5 Flash Lite"},
    {"id": "gemini-1.5-pro", "object": "model", "owned_by": "google", "description": "Google Gemini 1.5 Pro"},
]


@router.get("/v1/models")
async def list_models() -> dict[str, Any]:
    return {"object": "list", "data": AVAILABLE_MODELS}
