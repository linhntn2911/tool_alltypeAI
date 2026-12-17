"""Video generation routes (/v1/videos, /v1/videos/async)."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["videos"])


class VideoCreateRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    aspect_ratio: str = "9:16"
    provider: str = "auto"
    duration_s: float = 8.0
    count: int = 1
    character_lock: bool = True
    color_lock: bool = True
    reference_images: list[str] = Field(default_factory=list)
    account_id: str | None = None


@router.post("/v1/videos")
async def create_video(body: VideoCreateRequest, request: Request) -> dict[str, Any]:
    try:
        return await request.app.state.media_gen.generate_video(
            prompt=body.prompt,
            aspect_ratio=body.aspect_ratio,
            provider=body.provider,
            duration_s=body.duration_s,
            count=body.count,
            character_lock=body.character_lock,
            color_lock=body.color_lock,
            reference_images_b64=body.reference_images,
            account_id=body.account_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/v1/videos/async")
async def create_video_async(body: VideoCreateRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    task_id = await state.task_manager.create_task("video_gen", {"prompt": body.prompt[:120]})

    async def runner() -> None:
        try:
            res = await state.media_gen.generate_video(
                prompt=body.prompt,
                aspect_ratio=body.aspect_ratio,
                provider=body.provider,
                duration_s=body.duration_s,
                count=body.count,
                character_lock=body.character_lock,
                color_lock=body.color_lock,
                reference_images_b64=body.reference_images,
                account_id=body.account_id,
                task_id=task_id,
            )
            await state.task_manager.update_task(task_id, status="completed", progress=100, result=res)
        except Exception as exc:
            import traceback

            traceback.print_exc()
            err_msg = str(exc).strip() or f"{type(exc).__name__}: {repr(exc)}"
            await state.task_manager.update_task(task_id, status="failed", error_message=err_msg)

    asyncio.create_task(runner())
    return {"task_id": task_id, "status": "running"}


@router.get("/v1/videos/{task_id}")
async def get_video_task(task_id: str, request: Request) -> dict[str, Any]:
    tasks = await request.app.state.task_manager.list_tasks(limit=50)
    for t in tasks:
        if t["task_id"] == task_id:
            return t
    raise HTTPException(status_code=404, detail="Video task not found")
