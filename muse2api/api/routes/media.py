"""Media Library, static media serving, and prompt enhancement routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

router = APIRouter(tags=["media"])


class PromptEnhanceRequest(BaseModel):
    prompt: str
    style: str = "Tự nhiên"


@router.get("/studio/api/media")
async def list_media(
    request: Request,
    asset_type: str | None = None,
    q: str | None = None,
) -> list[dict[str, Any]]:
    return await request.app.state.media_store.list_assets(asset_type=asset_type, query=q)


@router.delete("/studio/api/media/{asset_id}")
async def delete_media(asset_id: str, request: Request) -> dict[str, Any]:
    deleted = await request.app.state.media_store.delete_asset(asset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Media asset not found")
    return {"ok": True, "asset_id": asset_id}


@router.get("/v1/media/{filename}")
async def serve_media_file(filename: str, request: Request) -> FileResponse:
    safe_name = filename.split("/")[-1].split("\\")[-1]
    file_path = request.app.state.media_store.media_dir / safe_name
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Media file not found")
    return FileResponse(path=str(file_path))


@router.post("/studio/api/prompt/enhance")
async def enhance_prompt(body: PromptEnhanceRequest, request: Request) -> dict[str, str]:
    enhanced = await request.app.state.media_gen.enhance_prompt(body.prompt, body.style)
    return {"prompt": enhanced}
