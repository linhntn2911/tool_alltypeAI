"""Unit tests for FFmpeg SRT/merge, matting, and VieNeu-TTS offline synthesis."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from muse2api.core.matting import remove_background
from muse2api.core.media import validate_media_payload
from muse2api.core.video_merge import merge_videos_with_continuous_narration, split_narration_to_captions
from muse2api.services.media_gen import _render_mock_mp4
from muse2api.services.vieneu_tts import VieNeuTTSService


def test_vieneu_offline_and_srt_and_matting(tmp_path: Path) -> None:
    tts = VieNeuTTSService()
    st = tts.load()
    assert st["loaded"] is True
    assert len(tts.list_voices()) >= 6

    wav_bytes, dur = tts.synthesize("Xin chào các bạn. Hôm nay trời rất đẹp!", voice_id="ngoc_north")
    validate_media_payload(wav_bytes, "audio")
    assert dur >= 0.8

    srt = split_narration_to_captions("Câu một. Câu hai!", 4.0)
    assert "00:00:00,000 -->" in srt
    assert "Câu một." in srt and "Câu hai!" in srt

    # Matting test
    img = Image.new("RGB", (32, 32), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    matted = remove_background(buf.getvalue())
    validate_media_payload(matted, "image")

    # FFmpeg merge test
    clip1 = tmp_path / "c1.mp4"
    clip2 = tmp_path / "c2.mp4"
    clip1.write_bytes(_render_mock_mp4(tmp_path, aspect_ratio="9:16", duration_s=1.0))
    clip2.write_bytes(_render_mock_mp4(tmp_path, aspect_ratio="9:16", duration_s=1.0))
    audio_file = tmp_path / "narration.wav"
    audio_file.write_bytes(wav_bytes)
    out_mp4 = tmp_path / "merged.mp4"

    res = merge_videos_with_continuous_narration(
        video_paths=[clip1, clip2],
        audio_path=audio_file,
        output_path=out_mp4,
        narration_text="Cảnh một. Cảnh hai.",
    )
    assert out_mp4.exists()
    assert res["duration_s"] > 0
    assert res["srt_path"] is not None and Path(res["srt_path"]).exists()
