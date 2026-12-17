# Implementation Plan: Core Image/Video Generation, Media Merge & VieNeu-TTS

**Branch**: `002-image-video-core-and-tts` | **Date**: 2026-12-16 | **Spec**: [spec.md](./spec.md)  
**Design**: [design.md](../../design.md)

## Summary

Triển khai lõi sáng tạo đa phương tiện cho **TK Studio**:
1. **Tạo ảnh & Thay đổi trang phục**: Đa provider (`Muse.ai Gateway`, `Gemini Multimodal Reference Lock`, `Imagen 3`), hỗ trợ Batch (mỗi dòng 1 prompt), AI nâng cấp prompt, tối đa 4 ảnh tham chiếu, tách nền (`rembg`/PIL fallback), và Virtual Try-On (`/v1/images/edits`).
2. **Tạo video AI**: Đa provider (`Muse.ai Video Gateway`, `Google Veo veo-2.0-generate-001`, `External HTTP`) qua `/v1/videos`.
3. **Giọng nói AI (Local) & Lồng tiếng**: `VieNeu-TTS` (offline + voice cloning), `ElevenLabs`, `Gemini TTS`, `Muse Voice` (`/v1/voice/*`, `/studio/api/voices`, `/studio/api/dub-video`).
4. **Hậu kỳ FFmpeg & Thư viện Media**: `core.video_merge` (probe, speech bounds, continuous narration sync, `.srt` captions) và `MediaStore` lưu bảng `media_assets` phục vụ tab **Thư viện** + **Lịch sử** + **4 Thumbnail slots** trên Light UI.

## Technical Context

**Language/Version**: Python 3.12+ / 3.13  
**Primary Dependencies**: FastAPI, `aiosqlite`, `Pillow`, `imageio-ffmpeg`, `soundfile`, `httpx` (tùy chọn `rembg`, `onnxruntime`, `vieneu` với fallback an toàn)  
**Storage**: SQLite (`media_assets`, `voice_profiles` trong `data/tk_studio.db`) + tệp media trong `data/media/`  
**Testing**: `pytest` + `TestClient` (kèm mock/offline providers)  
**Target Platform**: Windows 64-bit

## Constitution Check

- **I. Specification & Design-First**: PASS — Bám sát `specs/002-image-video-core-and-tts/spec.md` và `design.md`.
- **II. Eye-Comfort Light UI Standard**: PASS — Giữ nguyên Light Mode Navy-Header, kết nối trực tiếp các nút trong tab `Tạo hình ảnh`, `Thay đổi trang phục`, `Tạo video`, `Giọng Nói AI (Local)` và `Thư viện`.
- **III. Modular Backend & Local-First**: PASS — Tách `core/media.py`, `core/matting.py`, `core/video_merge.py`, `services/vieneu_tts.py`, `services/elevenlabs_tts.py`, `api/routes/images.py`, `videos.py`, `voice.py`, `media.py`.

## Project Structure

```text
muse2api/
├── core/
│   ├── media.py          # MediaStore (SQLite media_assets) & payload validation
│   ├── matting.py        # Background removal (rembg / PIL fallback)
│   └── video_merge.py    # FFmpeg probe, speech bounds, merge & SRT generator
├── services/
│   ├── vieneu_tts.py     # VieNeu-TTS offline + WAV fallback
│   ├── elevenlabs_tts.py # ElevenLabs TTS client
│   └── media_gen.py      # Multi-provider Image, Outfit Swap & Video orchestration
└── api/routes/
    ├── images.py         # /v1/images/generations, /v1/images/edits
    ├── videos.py         # /v1/videos, /v1/videos/{task_id}
    ├── voice.py          # /v1/voice/*, /studio/api/voices, /studio/api/dub-video
    └── media.py          # /studio/api/media*, /v1/media/{filename}, /studio/api/prompt/enhance
```
