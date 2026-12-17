# Implementation Plan: Product Review AI Studio (Review Affiliate)

**Branch**: `003-product-review-studio` | **Date**: 2026-12-16 | **Spec**: [spec.md](./spec.md)  
**Design**: [design.md](../../design.md)

## Summary

Triển khai phân hệ **Review Affiliate (`/product-review`)** trên nền Feature `001` & `002`:
1. Upload ảnh sản phẩm -> AI phân tích đặc điểm (`/studio/api/gemini/product/analyze-image`).
2. Đề xuất phong cách review (`/studio/api/gemini/product/generate-styles`) — cấu hình động qua `data/review_styles.json`.
3. Sinh kịch bản từng phân cảnh (`/studio/api/gemini/product/generate-script`), viết lại lời thoại từng cảnh (`/studio/api/gemini/product/rewrite-dialogue`), tạo ảnh minh họa giữ ảnh sản phẩm làm Reference Lock (`/studio/api/gemini/product/generate-image`).
4. Tổng hợp giọng đọc (`VieNeu-TTS` / `ElevenLabs`) + ghép video cảnh bằng FFmpeg kèm phụ đề `.srt` (`/studio/api/product/merge-videos`).

## Technical Context

**Language/Version**: Python 3.12+ / 3.13  
**Primary Dependencies**: FastAPI, `aiosqlite`, `MediaGenerationService`, `VieNeuTTSService`, `video_merge.py` (FFmpeg)  
**Storage**: SQLite (`product_review_projects` trong `data/tk_studio.db`) + `data/review_styles.json`  
**Testing**: `pytest` + `TestClient`

## Constitution Check

- **I. Specification & Design-First**: PASS — Bám sát `specs/003-product-review-studio/spec.md` và `design.md`.
- **II. Eye-Comfort Light UI Standard**: PASS — Light Mode Navy-Header 2 cột + Sticky Footer + Preview.
- **III. Modular Backend**: PASS — Tách `services/product_review.py` + `api/routes/product_review.py`.

## Project Structure

```text
muse2api/
├── services/product_review.py
└── api/routes/product_review.py
tests/
└── integration/test_product_review_api.py
```
