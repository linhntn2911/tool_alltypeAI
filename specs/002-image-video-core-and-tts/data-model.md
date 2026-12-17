# Data Model: Core Image/Video Generation, Media Merge & VieNeu-TTS

**Feature**: `002-image-video-core-and-tts`  
**Date**: 2026-12-16

## Entities & SQLite Schema

### 1. `media_assets` (Thư viện Media)
Lưu trữ toàn bộ ảnh, video, audio và phụ đề `.srt` được tạo hoặc upload trong studio.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `asset_id` | `TEXT` | `PRIMARY KEY` | UUID hoặc slug tài nguyên |
| `asset_type` | `TEXT` | `NOT NULL` | `image` \| `video` \| `audio` \| `srt` |
| `file_path` | `TEXT` | `NOT NULL` | Đường dẫn tương đối trong `data/media/` |
| `prompt` | `TEXT` | `NULL` | Prompt tạo tài nguyên |
| `negative_prompt` | `TEXT` | `NULL` | Negative prompt (nếu có) |
| `aspect_ratio` | `TEXT` | `NULL` | `1:1` \| `16:9` \| `9:16` \| `4:3` \| `3:4` \| `3:2` |
| `provider` | `TEXT` | `NOT NULL` | `muse` \| `gemini` \| `imagen3` \| `veo` \| `vieneu` \| `elevenlabs` \| `ffmpeg` \| `mock` |
| `duration_s` | `REAL` | `NULL` | Thời lượng (với video/audio) |
| `metadata_json` | `TEXT` | `NULL` | Thông tin bổ sung (style, voice_id, parent_asset_id) |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 timestamp |

### 2. `voice_profiles` (Cấu hình Giọng Đọc & Cloning)
Lưu danh sách giọng mẫu VieNeu-TTS và giọng clone do người dùng tải lên.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `voice_id` | `TEXT` | `PRIMARY KEY` | Mã giọng đọc |
| `name` | `TEXT` | `NOT NULL` | Tên hiển thị (Bình, Ly, Ngọc, ...) |
| `engine` | `TEXT` | `NOT NULL` | `vieneu` \| `elevenlabs` \| `gemini` \| `muse` |
| `region` | `TEXT` | `NULL` | `Miền Bắc` \| `Miền Nam` \| `Custom` |
| `sample_wav_path` | `TEXT` | `NULL` | Đường dẫn file `.wav` mẫu cho cloning |
| `sample_text` | `TEXT` | `NULL` | Văn bản mẫu tương ứng |
