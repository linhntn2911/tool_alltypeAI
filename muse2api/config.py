"""Runtime configuration and local data paths for TK Studio."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_prefix="MUSE2API_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = "127.0.0.1"
    port: int = 8000
    data_dir: Path = Path("data")
    media_dir: Path = Path("data/media")
    driver_mode: str = "browser"  # browser | http | mock
    headless_browser: bool = True

    @property
    def db_path(self) -> Path:
        return self.data_dir / "tk_studio.db"

    @property
    def settings_path(self) -> Path:
        return self.data_dir / "settings.json"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.media_dir.mkdir(parents=True, exist_ok=True)


def mask_secret(value: str | None, visible_prefix: int = 4, visible_suffix: int = 3) -> str:
    """Return a masked representation of a secret string for safe UI display."""
    if not value:
        return ""
    if len(value) <= visible_prefix + visible_suffix:
        return "*" * len(value)
    return f"{value[:visible_prefix]}{'*' * 6}{value[-visible_suffix:]}"


def load_json_settings(settings_path: Path) -> dict[str, Any]:
    """Load persisted JSON settings with safe defaults."""
    defaults: dict[str, Any] = {
        "proxy": {
            "enabled": False,
            "scheme": "http",
            "host": "",
            "port": 8080,
            "username": "",
            "password": "",
        },
        "gemini": {
            "api_key": "",
            "default_model": "gemini-2.5-flash",
            "active": False,
        },
        "studio_ui": {
            "theme": "light",
            "last_tab": "overview",
        },
    }
    if not settings_path.exists():
        return defaults
    try:
        raw = json.loads(settings_path.read_text(encoding="utf-8"))
        for key, default_val in defaults.items():
            if key in raw and isinstance(raw[key], dict):
                merged = dict(default_val)
                merged.update(raw[key])
                defaults[key] = merged
        return defaults
    except Exception:
        return defaults


def save_json_settings(settings_path: Path, data: dict[str, Any]) -> None:
    """Persist JSON settings atomically."""
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = settings_path.with_suffix(".tmp")
    tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_path.replace(settings_path)
