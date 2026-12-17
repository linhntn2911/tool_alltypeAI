"""OpenAI-compatible /v1/chat/completions endpoint."""

from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from muse2api.accounts.pool import NoAvailableAccountError
from muse2api.api.schemas import ChatCompletionRequest

router = APIRouter(tags=["chat"])


@router.post("/v1/chat/completions")
async def chat_completions(body: ChatCompletionRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    start = time.perf_counter()
    account_id: str | None = None
    cookies: list[dict[str, Any]] = []
    proxy_url = state.proxy_service.build_proxy_url()

    try:
        if state.driver.name != "mock" and not body.model.startswith("gemini"):
            acc = await state.account_pool.acquire()
            account_id = acc.id
            cookies = acc.cookies
        elif state.driver.name == "mock":
            # Use account if available, otherwise proceed cleanly in mock mode
            accounts = await state.account_pool.list_all()
            usable = [a for a in accounts if a.is_usable()]
            if usable:
                account_id = usable[0].id
                cookies = usable[0].cookies

        result = await state.driver.chat_complete(
            model=body.model,
            messages=[m.model_dump() for m in body.messages],
            account_id=account_id,
            cookies=cookies,
            proxy_url=proxy_url,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)
        await state.request_log.log(
            endpoint="/v1/chat/completions",
            model=body.model,
            account_id=account_id,
            status_code=200,
            latency_ms=latency_ms,
        )
        return {
            "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": body.model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": result["content"]},
                    "finish_reason": result.get("finish_reason", "stop"),
                }
            ],
            "usage": result.get("usage", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}),
        }
    except NoAvailableAccountError as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        await state.request_log.log(
            endpoint="/v1/chat/completions",
            model=body.model,
            status_code=503,
            latency_ms=latency_ms,
            error_detail=str(exc),
        )
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        await state.request_log.log(
            endpoint="/v1/chat/completions",
            model=body.model,
            account_id=account_id,
            status_code=500,
            latency_ms=latency_ms,
            error_detail=str(exc),
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc
