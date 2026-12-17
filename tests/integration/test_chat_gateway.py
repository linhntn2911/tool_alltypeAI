"""Integration tests for OpenAI-compatible Chat & Responses gateway."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from muse2api.app import create_app
from muse2api.config import Settings
from muse2api.drivers.mock import MockDriver


def test_chat_and_responses_gateway(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", media_dir=tmp_path / "media", driver_mode="mock")
    app = create_app(settings=settings, driver=MockDriver())

    with TestClient(app) as client:
        models = client.get("/v1/models").json()
        assert models["object"] == "list"
        assert any(m["id"] == "muse" for m in models["data"])

        chat = client.post(
            "/v1/chat/completions",
            json={"model": "muse", "messages": [{"role": "user", "content": "Xin chào TK Studio"}]},
        )
        assert chat.status_code == 200
        payload = chat.json()
        assert payload["object"] == "chat.completion"
        assert "Xin chào TK Studio" in payload["choices"][0]["message"]["content"]

        resp = client.post("/v1/responses", json={"model": "muse", "input": "Test responses"})
        assert resp.status_code == 200
        assert "Test responses" in resp.json()["output_text"]

        drv = client.get("/studio/api/driver").json()
        assert drv["ready"] is True

        boot = client.get("/studio/api/bootstrap").json()
        assert len(boot["logs"]) >= 2
