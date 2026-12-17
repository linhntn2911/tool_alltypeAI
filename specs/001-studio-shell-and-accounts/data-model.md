# Data Model: Studio Launcher, Light UI Shell & Account/Proxy Gateway

**Feature**: `001-studio-shell-and-accounts`  
**Date**: 2026-12-16

## Entities & SQLite Schema

### 1. `accounts` (Account Pool)
Lưu danh sách tài khoản nguồn (`muse.ai`) dùng để xoay vòng và giữ phiên.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `TEXT` | `PRIMARY KEY` | UUID hoặc slug định danh tài khoản |
| `label` | `TEXT` | `NOT NULL` | Tên hiển thị / email gợi nhớ |
| `cookies_json` | `TEXT` | `NOT NULL` | Chuỗi JSON danh sách cookie phiên |
| `status` | `TEXT` | `NOT NULL DEFAULT 'active'` | `active` \| `cooldown` \| `expired` \| `disabled` |
| `enabled` | `INTEGER` | `NOT NULL DEFAULT 1` | `1` = bật, `0` = tắt |
| `quota_remaining` | `INTEGER` | `NULL` | Quota ước lượng còn lại (nếu có) |
| `last_checked_at` | `TEXT` | `NULL` | ISO-8601 timestamp lần kiểm tra cuối |
| `last_error` | `TEXT` | `NULL` | Thông báo lỗi gần nhất |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 timestamp |

### 2. `tasks` (Background Task Queue)
Theo dõi các tác vụ nền (check account, chat completion, media/render sau này).

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `task_id` | `TEXT` | `PRIMARY KEY` | UUID tác vụ |
| `task_type` | `TEXT` | `NOT NULL` | `chat` \| `account_check` \| `proxy_test` \| `driver` |
| `status` | `TEXT` | `NOT NULL` | `pending` \| `running` \| `completed` \| `failed` \| `cancelled` |
| `progress` | `INTEGER` | `NOT NULL DEFAULT 0` | Phần trăm tiến độ `0..100` |
| `payload_json` | `TEXT` | `NULL` | Tham số đầu vào (đã lọc nhạy cảm) |
| `result_json` | `TEXT` | `NULL` | Kết quả trả về |
| `error_message` | `TEXT` | `NULL` | Chi tiết lỗi nếu `failed` |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 timestamp |
| `updated_at` | `TEXT` | `NOT NULL` | ISO-8601 timestamp |

### 3. `request_logs` (Observability Log)
Ghi lại các request qua `/v1/*` và `/studio/api/*` để hiển thị trên Dashboard / Right Panel.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | ID tự tăng |
| `endpoint` | `TEXT` | `NOT NULL` | Đường dẫn API |
| `model` | `TEXT` | `NULL` | Model sử dụng (`muse`, `gemini-2.5-flash`, ...) |
| `account_id` | `TEXT` | `NULL` | Tài khoản được chọn từ Pool |
| `status_code` | `INTEGER` | `NOT NULL` | HTTP status code |
| `latency_ms` | `INTEGER` | `NOT NULL` | Thời gian xử lý (ms) |
| `error_detail` | `TEXT` | `NULL` | Thông tin lỗi nếu có |
| `created_at` | `TEXT` | `NOT NULL` | ISO-8601 timestamp |

### 4. Local Settings Files (`data/settings.json`)
- **`proxy`**: `{ "enabled": false, "scheme": "http", "host": "", "port": 8080, "username": "", "password": "" }`
- **`gemini`**: `{ "api_key": "", "default_model": "gemini-2.5-flash", "active": false }`
- **`studio_ui`**: `{ "theme": "light", "last_tab": "overview" }`

## State Transitions (`Account.status`)

```text
[active] --(quota=0 / 429)--> [cooldown] --(reset / cooldown expired)--> [active]
[active] --(401 / cookie invalid)--> [expired] --(re-import cookie)--> [active]
[any]    --(user toggle off)--> [disabled] --(user toggle on)--> [active]
```
