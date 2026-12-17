"""Integration tests for Feature 003 (Review Affiliate / Product Review) & upgraded Video options."""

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
    img = Image.new("RGB", (64, 64), color=(20, 80, 140))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def test_product_review_full_flow_and_video_options(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", media_dir=tmp_path / "media", driver_mode="mock")
    app = create_app(settings=settings, driver=MockDriver())

    with TestClient(app) as client:
        # Video options (durations, locks, clip counts, templates)
        vopts = client.get("/studio/api/video-options").json()
        assert len(vopts["durations"]) == 5
        assert vopts["max_reference_images"] == 6

        # Product review options
        popts = client.get("/studio/api/product/options").json()
        assert len(popts["categories"]) >= 4

        # Step 1: Analyze product image
        sample = _sample_png_b64()
        analyzed = client.post(
            "/studio/api/gemini/product/analyze-image",
            json={"image_b64": sample, "category_id": "home_appliances", "prod_name": "Máy ép mini"},
        ).json()
        pid = analyzed["project_id"]
        assert analyzed["prod_name"] == "Máy ép mini"

        # Step 2: Generate styles
        styles = client.post("/studio/api/gemini/product/generate-styles", json={"category_id": "home_appliances"}).json()
        assert len(styles) >= 4

        # Step 3: Generate script
        script = client.post(
            "/studio/api/gemini/product/generate-script",
            json={"project_id": pid, "prod_name": "Máy ép mini", "dialogue_region": "nam", "scene_count": 3},
        ).json()
        assert len(script["scenes"]) == 3

        # Step 4: Rewrite dialogue
        rewritten = client.post(
            "/studio/api/gemini/product/rewrite-dialogue",
            json={"prod_name": "Máy ép mini", "current_dialogue": "Máy ép rất tốt.", "duration": 6, "mode": "fit"},
        ).json()
        assert len(rewritten["dialogue"]) > 5

        # Step 5: Generate scene image with labeled references
        scene_img = client.post(
            "/studio/api/gemini/product/generate-image",
            json={"image_prompt": "Cận cảnh Máy ép mini", "product_b64": sample, "preserve_packaging_labels": True},
        ).json()
        assert client.get(scene_img["url"]).status_code == 200

        # Step 6: Merge product videos + VieNeu-TTS + SRT
        merged = client.post(
            "/studio/api/product/merge-videos",
            json={
                "project_id": pid,
                "dialogues": [s["dialogue"] for s in script["scenes"]],
                "dub_mode": "vieneu",
                "voice_id": "ngoc_north",
                "ratio": "9:16",
            },
        ).json()
        assert merged["video"]["asset_type"] == "video"
        assert client.get(merged["video"]["url"]).status_code == 200
        assert "00:00:00,000 -->" in merged["srt"]
