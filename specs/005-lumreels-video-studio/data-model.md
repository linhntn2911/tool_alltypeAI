# Data Model: Video AI Studio (LumReels)

## SQLite Table: `lumreels_jobs`

| Column | Type | Description |
|--------|------|-------------|
| `job_id` | TEXT PRIMARY KEY | ID phiên job (VD: `261216135419-201-ed97`) |
| `topic` | TEXT NOT NULL | Chủ đề / nội dung video người dùng nhập |
| `host_name` | TEXT | Thương hiệu kênh (Host), tuỳ chọn |
| `category` | TEXT | Danh mục style đã chọn |
| `style_id` | TEXT NOT NULL | Mã style (VD: `201`, `001`, `136`) |
| `style_name` | TEXT NOT NULL | Tên đầy đủ của style |
| `duration_s` | INTEGER NOT NULL | Thời lượng mục tiêu (`30`, `45`, `60`, `90`) |
| `aspect_ratio` | TEXT NOT NULL | Tỷ lệ khung hình (`9:16`, `16:9`, `1:1`) |
| `voice_id` | TEXT NOT NULL | ID giọng đọc VieNeu-TTS |
| `audio_mode` | TEXT NOT NULL | Chế độ âm thanh (`voice_bgm_sfx`, `voice_only`, `voice_sfx`) |
| `status` | TEXT NOT NULL | `queued`, `running`, `completed`, `failed` |
| `step` | TEXT NOT NULL | `SCRIPTING`, `TTS`, `RENDER`, `MUX`, `DONE`, `ERROR` |
| `step_index` | INTEGER NOT NULL | `1`..`4` |
| `progress` | INTEGER NOT NULL | `0`..`100` |
| `logs_json` | TEXT NOT NULL | Danh sách JSON nhật ký từng bước |
| `script_json` | TEXT | Kịch bản phân cảnh JSON sinh ra ở Bước 1 |
| `output_asset_id` | TEXT | ID asset MP4 trong `media_assets` |
| `output_url` | TEXT | URL `/studio/media/{filename}` để phát/tải |
| `error_message` | TEXT | Thông báo lỗi nếu thất bại |
| `created_at` | TEXT NOT NULL | ISO timestamp |
| `updated_at` | TEXT NOT NULL | ISO timestamp |
