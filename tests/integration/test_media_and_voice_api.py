"""Integration tests for Image Gen, Outfit Swap, Video Gen, Voice, Dubbing, and Media Library."""

from __future__ import annotations

import base64
import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from muse2api.app import create_app
from muse2api.config import Settings
from muse2api.drivers.mock import MockDriver


def _sample_png_b64() -> str:
    img = Image.new("RGB", (64, 64), color=(30, 60, 90))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def test_feature002_media_and_voice_endpoints(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", media_dir=tmp_path / "media", driver_mode="mock")
    app = create_app(settings=settings, driver=MockDriver())

    with TestClient(app) as client:
        # Prompt enhance
        enh = client.post("/studio/api/prompt/enhance", json={"prompt": "Ly cà phê sữa đá", "style": "Tự nhiên"})
        assert enh.status_code == 200
        assert "Ly cà phê sữa đá" in enh.json()["prompt"]

        # Art styles catalog & prompt templates
        styles = client.get("/studio/api/styles").json()
        assert len(styles) >= 15
        templates = client.get("/studio/api/prompt-templates").json()
        assert len(templates) >= 7
        styled = client.post(
            "/v1/images/generations",
            json={"prompt": "Chú mèo", "style": "anime", "aspect_ratio": "9:16"},
        ).json()
        assert "Ghibli" in styled["data"][0]["prompt"]

        # Batch image generation
        imgs = client.post(
            "/v1/images/generations",
            json={"prompt": "Cảnh 1\nCảnh 2", "batch": True, "aspect_ratio": "9:16"},
        ).json()
        assert imgs["created"] == 2
        assert client.get(imgs["data"][0]["url"]).status_code == 200

        # Try-on options & Outfit swap (multi-count + background mode)
        tryon_opts = client.get("/studio/api/tryon-options").json()
        assert len(tryon_opts["counts"]) == 4
        assert len(tryon_opts["backgrounds"]) == 3
        sample = _sample_png_b64()
        swap = client.post(
            "/v1/images/edits",
            json={"person_image": sample, "garment_image": sample, "prompt": "Áo dài trắng", "count": 2, "background_mode": "studio_solid"},
        ).json()
        assert len(swap["data"]) == 2

        # Video generation + Dubbing
        vid = client.post("/v1/videos", json={"prompt": "Quay chậm sản phẩm", "aspect_ratio": "9:16"}).json()
        assert vid["status"] == "completed"
        video_id = vid["asset"]["asset_id"]

        dub = client.post(
            "/studio/api/dub-video",
            json={"video_asset_id": video_id, "text": "Xin chào đây là video lồng tiếng", "voice_id": "ngoc_north"},
        ).json()
        assert dub["asset_type"] == "video"
        assert client.get(dub["url"]).status_code == 200

        # Voice status & generate
        assert client.post("/v1/voice/load").json()["loaded"] is True
        vgen = client.post("/v1/voice/generate", json={"text": "Kiểm tra giọng đọc", "voice_id": "binh_north"}).json()
        assert vgen["asset_type"] == "audio"

        # Media Library list & delete
        lib = client.get("/studio/api/media").json()
        assert len(lib) >= 5
        assert client.delete(f"/studio/api/media/{vgen['asset_id']}").status_code == 200
