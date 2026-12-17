"""LumReels / Video AI Studio API routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/studio/api/lumreels", tags=["lumreels"])


class ScriptPreviewRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    host_name: str = ""
    style_id: str = "201"
    duration_s: int = 30


class CreateLumReelsJobRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    host_name: str = ""
    category: str = ""
    style_id: str = "201"
    duration_s: int = 30
    aspect_ratio: str = "9:16"
    voice_id: str = "Thiện Minh"
    audio_mode: str = "voice_bgm_sfx"
    custom_narration: str | None = None
    custom_scenes: list[dict] | None = None


class VoicePreviewRequest(BaseModel):
    voice_id: str = "ngoc_north"
    text: str | None = None


@router.get("/options")
async def get_lumreels_options(request: Request) -> dict:
    return request.app.state.lumreels.get_options()


@router.get("/status")
async def get_lumreels_status(request: Request) -> dict:
    return request.app.state.lumreels.check_toolchain()


@router.post("/check")
async def check_lumreels_toolchain(request: Request) -> dict:
    return request.app.state.lumreels.check_toolchain()


@router.post("/voice-preview")
async def preview_lumreels_voice(payload: VoicePreviewRequest, request: Request) -> dict:
    return request.app.state.lumreels.voice_preview(payload.voice_id, payload.text)


@router.post("/script-preview")
async def preview_lumreels_script(payload: ScriptPreviewRequest, request: Request) -> dict:
    try:
        return await request.app.state.lumreels.preview_script(
            topic=payload.topic,
            host_name=payload.host_name,
            style_id=payload.style_id,
            duration_s=payload.duration_s,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/jobs")
async def list_lumreels_jobs(request: Request, limit: int = 50) -> dict:
    jobs = await request.app.state.lumreels.list_jobs(limit=limit)
    return {"items": jobs}


@router.post("/jobs")
async def create_lumreels_job(payload: CreateLumReelsJobRequest, request: Request) -> dict:
    try:
        job = await request.app.state.lumreels.create_job(
            topic=payload.topic,
            host_name=payload.host_name,
            category=payload.category,
            style_id=payload.style_id,
            duration_s=payload.duration_s,
            aspect_ratio=payload.aspect_ratio,
            voice_id=payload.voice_id,
            audio_mode=payload.audio_mode,
            custom_narration=payload.custom_narration,
            custom_scenes=payload.custom_scenes,
        )
        return job
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/jobs/{job_id}")
async def get_lumreels_job(job_id: str, request: Request) -> dict:
    job = await request.app.state.lumreels.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy job Video AI.")
    return job


@router.delete("/jobs/{job_id}")
async def delete_lumreels_job(job_id: str, request: Request) -> dict:
    deleted = await request.app.state.lumreels.delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy job để xoá.")
    return {"deleted": True, "job_id": job_id}


@router.delete("/jobs")
async def clear_lumreels_jobs(request: Request) -> dict:
    count = await request.app.state.lumreels.clear_jobs()
    return {"cleared": count}
