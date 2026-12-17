# Implementation Plan: Video AI Studio (LumReels)

**Branch**: `005-lumreels-video-studio` | **Date**: 2026-12-16 | **Spec**: [spec.md](file:///d:/tool_alltype/specs/005-lumreels-video-studio/spec.md)

## Summary

Triển khai phân hệ **Video AI Studio (LumReels)** với 77 phong cách và 9 danh mục được nạp động từ `data/video_ai_styles.json` (đã trích xuất từ `TK Studio.exe`), quy trình tạo video 4 bước bất đồng bộ (`Scripting` -> `TTS` -> `Render` -> `Mux MP4`), nghe thử giọng VieNeu-TTS, xem tiến độ/log trực tiếp, phát video kết quả và quản lý lịch sử Video AI.

## Technical Context

- **Language/Version**: Python 3.12.10, FastAPI, aiosqlite, Vanilla JS + HTML/CSS
- **Storage**: SQLite (`lumreels_jobs` table) + `MediaStore` (`data/media/*.mp4`, `*.wav`)
- **Catalog Source**: `d:\tool_alltype\data\video_ai_styles.json` (77 templates, 9 categories, 4 durations, 3 aspect ratios, 3 audio modes)
- **Existing Services Reused**: `Database`, `MediaStore`, `VieNeuTTSService`, `GeminiService`, `merge_videos_with_continuous_narration`, `_render_mock_mp4`

## Project Structure

- `muse2api/db.py`: Thêm bảng `lumreels_jobs`.
- `muse2api/services/lumreels.py`: `LumReelsService` quản lý catalog, toolchain check, voice preview, async 4-step pipeline, job CRUD.
- `muse2api/api/routes/lumreels.py`: Router `/studio/api/lumreels/*`.
- `muse2api/app.py`: Khởi tạo `app.state.lumreels` và mount `lumreels.router`.
- `muse2api/web/studio.html`: Kích hoạt nav `Video AI Studio` (`data-view="video-ai-studio"`) và section `#view-video-ai-studio`.
- `muse2api/web/js/studio.js`: Logic UI cho `Video AI Studio`, lọc 9 danh mục, 77 style đầy đủ tên + mô tả, nghe thử giọng, polling tiến độ/nhật ký, phát lại & quản lý lịch sử.
- `tests/integration/test_lumreels_api.py`: Kiểm thử tích hợp API Video AI Studio.
