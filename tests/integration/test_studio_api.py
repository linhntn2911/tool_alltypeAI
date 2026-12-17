"""Integration tests for Studio UI, accounts, proxy, gemini, and extension endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from muse2api.app import create_app
from muse2api.config import Settings
from muse2api.drivers.mock import MockDriver


def test_studio_endpoints_and_light_ui(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", media_dir=tmp_path / "media", driver_mode="mock")
    app = create_app(settings=settings, driver=MockDriver())

    with TestClient(app) as client:
        # Health & Studio HTML
        assert client.get("/healthz").json()["status"] == "ok"
        html_resp = client.get("/studio")
        assert html_resp.status_code == 200
        assert "TK Studio" in html_resp.text

        # Theme CSS contains design.md Light Mode tokens
        css_resp = client.get("/web/css/theme.css")
        assert css_resp.status_code == 200
        assert "#F1F5F9" in css_resp.text
        assert "#0B1E36" in css_resp.text

        # Bootstrap
        boot = client.get("/studio/api/bootstrap").json()
        assert boot["theme"] == "light"
        assert boot["driver"]["driver"] == "mock"

        # Account CRUD & Cookie Connect
        acc = client.post("/studio/api/accounts", json={"label": "Test Acc", "cookies": "session=abc"}).json()
        assert acc["label"] == "Test Acc"
        assert acc["cookie_count"] == 1

        checked = client.post(f"/studio/api/accounts/{acc['id']}/check").json()
        assert checked["status"] == "active"

        ext_resp = client.get("/admin/extension.zip")
        assert ext_resp.status_code == 200
        assert ext_resp.headers["content-type"] == "application/zip"

        # Proxy & Gemini masking
        proxy_res = client.post(
            "/studio/api/proxy/config",
            json={"enabled": True, "scheme": "http", "host": "127.0.0.1", "port": 8080, "password": "secret1234"},
        ).json()
        assert "secret1234" not in proxy_res["password_masked"]

        gem_res = client.post(
            "/studio/api/gemini/config",
            json={"api_key": "AIzaSyTestKeySecret999", "default_model": "gemini-2.5-flash"},
        ).json()
        assert gem_res["active"] is True
        assert "AIzaSyTestKeySecret999" not in gem_res["api_key_masked"]
