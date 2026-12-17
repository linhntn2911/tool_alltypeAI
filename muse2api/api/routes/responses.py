"""OpenAI-compatible /v1/responses endpoint."""

from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from muse2api.api.schemas import ResponsesRequest

router = APIRouter(tags=["responses"])


@router.post("/v1/responses")
async def create_response(body: ResponsesRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    start = time.perf_counter()
    if isinstance(body.input, str):
        messages = [{"role": "user", "content": body.input}]
    else:
        messages = [
            {"role": str(item.get("role", "user")), "content": str(item.get("content", ""))}
            for item in body.input
        ]

    try:
        result = await state.driver.chat_complete(
            model=body.model,
            messages=messages,
            proxy_url=state.proxy_service.build_proxy_url(),
        )
        latency_ms = int((time.perf_counter() - start) * 1000)
        await state.request_log.log(
            endpoint="/v1/responses",
            model=body.model,
            status_code=200,
            latency_ms=latency_ms,
        )
        return {
            "id": f"resp_{uuid.uuid4().hex[:12]}",
            "object": "response",
            "status": "completed",
            "model": body.model,
            "output_text": result["content"],
            "output": [
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": result["content"]}],
                }
            ],
        }
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        await state.request_log.log(
            endpoint="/v1/responses",
            model=body.model,
            status_code=500,
            latency_ms=latency_ms,
            error_detail=str(exc),
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc
