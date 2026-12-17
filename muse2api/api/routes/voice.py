"""Voice synthesis (VieNeu-TTS / ElevenLabs / Gemini / Muse) and video dubbing routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from muse2api.core.video_merge import dub_video_file

router = APIRouter(tags=["voice"])


class VoiceGenerateRequest(BaseModel):
    text: str = Field(..., min_length=1)
    voice_id: str = "ngoc_north"
    engine: str = "vieneu"


class ElevenLabsConfigRequest(BaseModel):
    api_key: str = ""
    voice_id: str = "21m00Tcm4TlvDq8ikWAM"


class DubVideoRequest(BaseModel):
    video_asset_id: str
    text: str = Field(..., min_length=1)
    voice_id: str = "ngoc_north"


@router.get("/v1/voice/status")
async def voice_status(request: Request) -> dict[str, Any]:
    return {
        "vieneu": request.app.state.vieneu_tts.status(),
        "elevenlabs": request.app.state.elevenlabs_tts.get_public_config(),
    }


@router.post("/v1/voice/load")
async def voice_load(request: Request) -> dict[str, Any]:
    return request.app.state.vieneu_tts.load()


@router.get("/studio/api/voices")
async def list_voices(request: Request) -> list[dict[str, Any]]:
    return request.app.state.vieneu_tts.list_voices()


@router.post("/v1/voice/generate")
async def generate_voice(body: VoiceGenerateRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    try:
        if body.engine == "elevenlabs":
            audio_bytes = await state.elevenlabs_tts.synthesize(body.text, body.voice_id)
            ext = "mp3"
            duration_s = None
        else:
            audio_bytes, duration_s = state.vieneu_tts.synthesize(body.text, body.voice_id)
            ext = "wav"
        asset = await state.media_store.save_bytes(
            data=audio_bytes,
            ext=ext,
            asset_type="audio",
            provider=body.engine,
            prompt=body.text[:120],
            duration_s=duration_s,
            metadata={"voice_id": body.voice_id},
        )
        return asset
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/v1/voice/elevenlabs/config")
async def get_elevenlabs_config(request: Request) -> dict[str, Any]:
    return request.app.state.elevenlabs_tts.get_public_config()


@router.post("/v1/voice/elevenlabs/config")
async def save_elevenlabs_config(body: ElevenLabsConfigRequest, request: Request) -> dict[str, Any]:
    return request.app.state.elevenlabs_tts.update_config(body.api_key, body.voice_id)


@router.post("/studio/api/dub-video")
async def dub_video(body: DubVideoRequest, request: Request) -> dict[str, Any]:
    state = request.app.state
    video_asset = await state.media_store.get_asset(body.video_asset_id)
    if not video_asset or video_asset["asset_type"] != "video":
        raise HTTPException(status_code=404, detail="Video asset not found")

    audio_bytes, dur = state.vieneu_tts.synthesize(body.text, body.voice_id)
    audio_asset = await state.media_store.save_bytes(
        data=audio_bytes,
        ext="wav",
        asset_type="audio",
        provider="vieneu",
        prompt=body.text[:120],
        duration_s=dur,
    )
    video_path = state.media_store.media_dir / video_asset["file_path"]
    audio_path = state.media_store.media_dir / audio_asset["file_path"]
    out_tmp = state.media_store.media_dir / f"dub_{video_asset['asset_id']}.mp4"

    try:
        res = dub_video_file(video_path=video_path, audio_path=audio_path, output_path=out_tmp)
        dubbed_bytes = Path(res["output_path"]).read_bytes()
        out_tmp.unlink(missing_ok=True)
        dubbed_asset = await state.media_store.save_bytes(
            data=dubbed_bytes,
            ext="mp4",
            asset_type="video",
            provider="ffmpeg-dub",
            prompt=f"[Dub] {body.text[:80]}",
            aspect_ratio=video_asset.get("aspect_ratio"),
            duration_s=res["duration_s"],
        )
        return dubbed_asset
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
