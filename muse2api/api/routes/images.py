"""Image generation and Virtual Try-On / Outfit Swap routes."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiosqlite
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(tags=["images"])


class ImageGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    negative_prompt: str = ""
    aspect_ratio: str = "9:16"
    style: str = "default"
    provider: str = "auto"
    account_id: str | None = None
    batch: bool = False
    reference_images: list[str] = Field(default_factory=list)
    remove_background: bool = False


class ImageEditRequest(BaseModel):
    person_image: str
    garment_image: str
    prompt: str = "Thay đổi trang phục giữ nguyên khuôn mặt và dáng người"
    aspect_ratio: str = "9:16"
    count: int = 1
    background_mode: str = "keep_original"
    account_id: str | None = None


@router.post("/v1/images/generations")
async def generate_images(body: ImageGenerationRequest, request: Request) -> dict[str, Any]:
    prompts = [line.strip() for line in body.prompt.splitlines() if line.strip()] if body.batch else [body.prompt.strip()]
    try:
        assets = await request.app.state.media_gen.generate_images(
            prompts=prompts,
            negative_prompt=body.negative_prompt,
            aspect_ratio=body.aspect_ratio,
            style=body.style,
            provider=body.provider,
            account_id=body.account_id,
            reference_images_b64=body.reference_images,
            remove_bg=body.remove_background,
        )
        return {"created": len(assets), "data": assets}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/v1/images/generations/async")
async def generate_images_async(body: ImageGenerationRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    prompts = [line.strip() for line in body.prompt.splitlines() if line.strip()] if body.batch else [body.prompt.strip()]
    task_id = await state.task_manager.create_task("image_gen", {"prompt": body.prompt[:120]})

    async def runner() -> None:
        try:
            assets = await state.media_gen.generate_images(
                prompts=prompts,
                negative_prompt=body.negative_prompt,
                aspect_ratio=body.aspect_ratio,
                style=body.style,
                provider=body.provider,
                account_id=body.account_id,
                reference_images_b64=body.reference_images,
                remove_bg=body.remove_background,
                task_id=task_id,
            )
            await state.task_manager.update_task(task_id, status="completed", progress=100, result={"data": assets})
        except Exception as exc:
            import traceback

            traceback.print_exc()
            err_msg = str(exc).strip() or f"{type(exc).__name__}: {repr(exc)}"
            await state.task_manager.update_task(task_id, status="failed", error_message=err_msg)

    asyncio.create_task(runner())
    return {"task_id": task_id, "status": "running"}


@router.get("/v1/tasks/{task_id}")
async def get_task_status(task_id: str, request: Request) -> dict[str, Any]:
    async with request.app.state.db.connect() as conn:
        conn.row_factory = aiosqlite.Row
        cur = await conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,))
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    data = dict(row)
    if data.get("result_json"):
        data["result"] = json.loads(data["result_json"])
    return data


@router.post("/v1/images/edits")
async def edit_images_outfit_swap(body: ImageEditRequest, request: Request) -> dict[str, Any]:
    try:
        assets = await request.app.state.media_gen.outfit_swap(
            person_image_b64=body.person_image,
            garment_image_b64=body.garment_image,
            prompt=body.prompt,
            aspect_ratio=body.aspect_ratio,
            count=body.count,
            background_mode=body.background_mode,
            account_id=body.account_id,
        )
        return {"created": len(assets), "data": assets}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/v1/images/edits/async")
async def edit_images_outfit_swap_async(body: ImageEditRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    task_id = await state.task_manager.create_task("outfit_swap", {"prompt": body.prompt[:120]})

    async def runner() -> None:
        try:
            assets = await state.media_gen.outfit_swap(
                person_image_b64=body.person_image,
                garment_image_b64=body.garment_image,
                prompt=body.prompt,
                aspect_ratio=body.aspect_ratio,
                count=body.count,
                background_mode=body.background_mode,
                account_id=body.account_id,
                task_id=task_id,
            )
            await state.task_manager.update_task(task_id, status="completed", progress=100, result={"data": assets})
        except Exception as exc:
            import traceback

            traceback.print_exc()
            err_msg = str(exc).strip() or f"{type(exc).__name__}: {repr(exc)}"
            await state.task_manager.update_task(task_id, status="failed", error_message=err_msg)

    asyncio.create_task(runner())
    return {"task_id": task_id, "status": "running"}
