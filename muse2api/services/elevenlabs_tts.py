"""ElevenLabs TTS configuration and synthesis service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from muse2api.config import load_json_settings, mask_secret, save_json_settings


class ElevenLabsTTSService:
    """Manages ElevenLabs API key and TTS synthesis."""

    def __init__(self, settings_path: Path) -> None:
        self.settings_path = settings_path

    def _raw(self) -> dict[str, Any]:
        all_cfg = load_json_settings(self.settings_path)
        return all_cfg.get("elevenlabs", {"api_key": "", "voice_id": "21m00Tcm4TlvDq8ikWAM"})

    def get_public_config(self) -> dict[str, Any]:
        cfg = self._raw()
        key = cfg.get("api_key", "")
        return {"active": bool(key), "voice_id": cfg.get("voice_id", ""), "api_key_masked": mask_secret(key)}

    def update_config(self, api_key: str, voice_id: str = "21m00Tcm4TlvDq8ikWAM") -> dict[str, Any]:
        all_cfg = load_json_settings(self.settings_path)
        current = all_cfg.get("elevenlabs", {}).get("api_key", "")
        effective = current if ("*" in api_key and current) else api_key.strip()
        all_cfg["elevenlabs"] = {"api_key": effective, "voice_id": voice_id.strip()}
        save_json_settings(self.settings_path, all_cfg)
        return self.get_public_config()

    async def synthesize(self, text: str, voice_id: str | None = None) -> bytes:
        cfg = self._raw()
        key = cfg.get("api_key", "")
        if not key:
            raise RuntimeError("Chưa cấu hình ElevenLabs API Key.")
        vid = voice_id or cfg.get("voice_id") or "21m00Tcm4TlvDq8ikWAM"
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url,
                headers={"xi-api-key": key, "Content-Type": "application/json"},
                json={"text": text, "model_id": "eleven_multilingual_v2"},
            )
            resp.raise_for_status()
            return resp.content
