"""Proxy configuration and connectivity testing service."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import httpx

from muse2api.config import load_json_settings, mask_secret, save_json_settings


class ProxyService:
    """Manages HTTP/SOCKS5 proxy settings and latency checks."""

    def __init__(self, settings_path: Path) -> None:
        self.settings_path = settings_path

    def get_raw_config(self) -> dict[str, Any]:
        return load_json_settings(self.settings_path)["proxy"]

    def get_public_config(self) -> dict[str, Any]:
        cfg = self.get_raw_config()
        return {
            "enabled": bool(cfg.get("enabled", False)),
            "scheme": cfg.get("scheme", "http"),
            "host": cfg.get("host", ""),
            "port": int(cfg.get("port", 8080)),
            "username": cfg.get("username", ""),
            "password_masked": mask_secret(cfg.get("password", "")),
        }

    def update_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        all_settings = load_json_settings(self.settings_path)
        current = all_settings["proxy"]
        # Preserve existing password if omitted or masked
        new_password = payload.get("password", "")
        if not new_password or "*" in new_password:
            new_password = current.get("password", "")
        all_settings["proxy"] = {
            "enabled": bool(payload.get("enabled", False)),
            "scheme": payload.get("scheme", "http"),
            "host": payload.get("host", "").strip(),
            "port": int(payload.get("port", 8080)),
            "username": payload.get("username", "").strip(),
            "password": new_password,
        }
        save_json_settings(self.settings_path, all_settings)
        return self.get_public_config()

    def build_proxy_url(self) -> str | None:
        cfg = self.get_raw_config()
        if not cfg.get("enabled") or not cfg.get("host"):
            return None
        scheme = cfg.get("scheme", "http")
        host = cfg["host"]
        port = cfg.get("port", 8080)
        user = cfg.get("username", "")
        pwd = cfg.get("password", "")
        auth = f"{user}:{pwd}@" if user else ""
        return f"{scheme}://{auth}{host}:{port}"

    async def test_connection(self, target_url: str = "https://www.google.com/generate_204") -> dict[str, Any]:
        proxy_url = self.build_proxy_url()
        if not proxy_url:
            return {"ok": False, "latency_ms": None, "message": "Proxy chưa được bật hoặc thiếu host."}
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(proxy=proxy_url, timeout=8.0) as client:
                resp = await client.get(target_url)
            latency_ms = int((time.perf_counter() - start) * 1000)
            return {"ok": resp.status_code < 400, "latency_ms": latency_ms, "status_code": resp.status_code}
        except Exception as exc:
            return {"ok": False, "latency_ms": None, "message": str(exc)}
