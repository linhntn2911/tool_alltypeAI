# Data Model: Product Review AI Studio

**Feature**: `003-product-review-studio`

## `product_review_projects` (SQLite)

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `project_id` | `TEXT` | `PRIMARY KEY` | UUID dự án review |
| `product_name` | `TEXT` | `NOT NULL` | Tên sản phẩm |
| `product_image_b64` | `TEXT` | `NULL` | Ảnh sản phẩm gốc (Reference Lock) |
| `analysis_json` | `TEXT` | `NULL` | Kết quả phân tích sản phẩm |
| `selected_style` | `TEXT` | `NULL` | Phong cách review đã chọn |
| `scenes_json` | `TEXT` | `NOT NULL` | Danh sách cảnh (`scene_number`, `visual_prompt`, `dialogue`, `image_asset_id`, `audio_asset_id`) |
| `final_video_asset_id` | `TEXT` | `NULL` | ID video hoàn chỉnh trong `media_assets` |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 timestamp |
