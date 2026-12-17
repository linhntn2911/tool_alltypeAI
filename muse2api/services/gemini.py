"""Google Gemini API key configuration and verification service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from muse2api.config import load_json_settings, mask_secret, save_json_settings


class GeminiService:
    """Manages Gemini API key storage and connectivity verification."""

    def __init__(self, settings_path: Path) -> None:
        self.settings_path = settings_path

    def _raw(self) -> dict[str, Any]:
        return load_json_settings(self.settings_path)["gemini"]

    def get_public_config(self) -> dict[str, Any]:
        cfg = self._raw()
        api_key = cfg.get("api_key", "")
        return {
            "active": bool(api_key),
            "default_model": cfg.get("default_model", "gemini-2.5-flash"),
            "api_key_masked": mask_secret(api_key),
        }

    def update_config(self, api_key: str, default_model: str = "gemini-2.5-flash") -> dict[str, Any]:
        all_settings = load_json_settings(self.settings_path)
        current_key = all_settings["gemini"].get("api_key", "")
        effective_key = current_key if ("*" in api_key and current_key) else api_key.strip()
        all_settings["gemini"] = {
            "api_key": effective_key,
            "default_model": default_model.strip() or "gemini-2.5-flash",
            "active": bool(effective_key),
        }
        save_json_settings(self.settings_path, all_settings)
        return self.get_public_config()

    def get_raw_key(self) -> str:
        return self._raw().get("api_key", "")

    async def verify_connection(self) -> dict[str, Any]:
        api_key = self.get_raw_key()
        if not api_key:
            return {"ok": False, "message": "Chưa cấu hình Gemini API Key."}
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
            if resp.status_code == 200:
                return {"ok": True, "message": "Kết nối Gemini API thành công."}
            return {"ok": False, "message": f"Gemini API trả về mã {resp.status_code}"}
        except Exception as exc:
            return {"ok": False, "message": str(exc)}
