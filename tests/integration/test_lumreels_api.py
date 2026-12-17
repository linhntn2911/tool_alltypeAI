"""Integration tests for Feature 005: Video AI Studio (LumReels — 77 styles & 9 categories)."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from muse2api.app import create_app
from muse2api.config import Settings
from muse2api.drivers.mock import MockDriver


def test_lumreels_options_status_voice_and_job_lifecycle(tmp_path: Path) -> None:
    settings = Settings(data_dir=tmp_path / "data", media_dir=tmp_path / "media", driver_mode="mock")
    app = create_app(settings=settings, driver=MockDriver())

    with TestClient(app) as client:
        # 1. Options must return all 77 styles & 9 categories from data/video_ai_styles.json
        opts = client.get("/studio/api/lumreels/options").json()
        assert opts["total_styles"] == 77
        assert opts["total_categories"] == 9
        assert len(opts["templates"]) == 77
        assert len(opts["categories"]) == 9
        assert len(opts["durations"]) == 4
        assert len(opts["aspect_ratios"]) == 3
        assert len(opts["audio_modes"]) == 3
        assert any(t["id"] == "201" and "Tin Tức & Hồ Sơ Pro" in t["name"] for t in opts["templates"])

        # 2. Toolchain check
        status = client.get("/studio/api/lumreels/status").json()
        assert status["ready"] is True
        assert status["ffmpeg"]["installed"] is True
        assert status["catalog_count"] == 77

        # 3. Voice preview
        vp = client.post("/studio/api/lumreels/voice-preview", json={"voice_id": "ngoc_north"}).json()
        assert vp["voice_id"] == "ngoc_north"
        assert vp["mime_type"] == "audio/wav"
        assert len(vp["audio_b64"]) > 100

        # 3b. Script preview before rendering
        sp = client.post(
            "/studio/api/lumreels/script-preview",
            json={
                "topic": "Quy tắc 50/30/20 giúp bạn không bao giờ cháy túi cuối tháng",
                "host_name": "BẢN TIN AI",
                "style_id": "201",
                "duration_s": 30,
            },
        ).json()
        assert sp["word_count"] >= 40
        assert len(sp["scenes"]) >= 3

        # 4. Create async job with approved custom_narration and poll until completed
        created = client.post(
            "/studio/api/lumreels/jobs",
            json={
                "topic": "Quy tắc 50/30/20 giúp bạn không bao giờ cháy túi cuối tháng",
                "host_name": "BẢN TIN AI",
                "style_id": "201",
                "duration_s": 30,
                "aspect_ratio": "9:16",
                "voice_id": "Thiện Minh",
                "audio_mode": "voice_bgm_sfx",
                "custom_narration": sp["narration"],
                "custom_scenes": sp["scenes"],
            },
        )
        assert created.status_code == 200
        job_id = created.json()["job_id"]

        final_job = None
        for _ in range(40):
            res = client.get(f"/studio/api/lumreels/jobs/{job_id}").json()
            if res["status"] in ("completed", "failed"):
                final_job = res
                break
            time.sleep(0.15)

        assert final_job is not None
        assert final_job["status"] == "completed", final_job.get("error_message")
        assert final_job["progress"] == 100
        assert final_job["output_url"] and final_job["output_url"].endswith(".mp4")

        # Verify MP4 is downloadable
        mp4_resp = client.get(final_job["output_url"])
        assert mp4_resp.status_code == 200
        assert len(mp4_resp.content) > 500

        # 5. List & delete job
        jobs_list = client.get("/studio/api/lumreels/jobs").json()["items"]
        assert any(j["job_id"] == job_id for j in jobs_list)

        del_resp = client.delete(f"/studio/api/lumreels/jobs/{job_id}").json()
        assert del_resp["deleted"] is True

        clear_resp = client.delete("/studio/api/lumreels/jobs").json()
        assert "cleared" in clear_resp
