---

description: "Task list for Feature 002 - Core Image/Video Generation, Media Merge & VieNeu-TTS"
---

# Tasks: Core Image/Video Generation, Media Merge & VieNeu-TTS

- [x] T001 Extend `muse2api/db.py` with `media_assets` and `voice_profiles` tables per `specs/002-image-video-core-and-tts/data-model.md`
- [x] T002 [P] Implement `MediaStore` and `_validate_media_payload` in `muse2api/core/media.py`
- [x] T003 [P] Implement `muse2api/core/matting.py` (`rembg` with PIL alpha fallback)
- [x] T004 Implement FFmpeg video merge, speech bounds, and `.srt` caption generator in `muse2api/core/video_merge.py`
- [x] T005 [P] Implement `VieNeuTTSService` (built-in Vietnamese voices + cloning + offline WAV fallback) in `muse2api/services/vieneu_tts.py`
- [x] T006 [P] Implement `ElevenLabsTTSService` in `muse2api/services/elevenlabs_tts.py`
- [x] T007 Implement multi-provider Image, Outfit Swap, Batch, Prompt Enhance, and Video orchestration in `muse2api/services/media_gen.py`
- [x] T008 Implement routes in `muse2api/api/routes/images.py`, `videos.py`, `voice.py`, and `media.py` and register in `muse2api/app.py`
- [x] T009 Wire `Tạo hình ảnh` (Batch, 4-thumbnail strip, preview, history), `Thay đổi trang phục`, `Tạo video`, `Giọng Nói AI (Local)`, and `Thư viện` in `muse2api/web/studio.html` and `muse2api/web/js/studio.js`
- [x] T010 Add unit & integration tests in `tests/unit/test_video_merge_and_tts.py` and `tests/integration/test_media_and_voice_api.py` and run `pytest tests/ -v`
