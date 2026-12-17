"""Unit tests for ProxyService and GeminiService secret masking."""

from __future__ import annotations

from pathlib import Path

from muse2api.services.gemini import GeminiService
from muse2api.services.proxy import ProxyService


def test_proxy_and_gemini_masking(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"
    proxy = ProxyService(settings_path)
    gemini = GeminiService(settings_path)

    saved_proxy = proxy.update_config(
        {
            "enabled": True,
            "scheme": "http",
            "host": "127.0.0.1",
            "port": 8888,
            "username": "user1",
            "password": "supersecretpassword",
        }
    )
    assert saved_proxy["enabled"] is True
    assert "supersecretpassword" not in saved_proxy["password_masked"]
    assert "*" in saved_proxy["password_masked"]
    assert proxy.build_proxy_url() == "http://user1:supersecretpassword@127.0.0.1:8888"

    saved_gemini = gemini.update_config("AIzaSyDummyKey123456789", "gemini-2.5-flash")
    assert saved_gemini["active"] is True
    assert "AIzaSyDummyKey123456789" not in saved_gemini["api_key_masked"]
    assert gemini.get_raw_key() == "AIzaSyDummyKey123456789"
