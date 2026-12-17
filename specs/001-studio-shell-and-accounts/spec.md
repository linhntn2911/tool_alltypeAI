# Feature Specification: Studio Launcher, Light UI Shell & Account/Proxy Gateway

**Feature Branch**: `001-studio-shell-and-accounts`  
**Created**: 2026-12-16  
**Status**: Approved  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Input**: Tách từ `SPEC.md` — Nền tảng khởi chạy, giao diện Light Mode 3 vùng, Account Pool, Proxy, Browser/HTTP Driver và OpenAI-compatible Gateway

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Khởi chạy Desktop Launcher & Web Studio Light UI (Priority: P1)

Người dùng mở ứng dụng, Desktop Launcher (`customtkinter` Light Theme) khởi động máy chủ FastAPI/Uvicorn cục bộ và mở giao diện Web Studio (`/studio`) với bố cục 3 vùng (Sidebar trái, Workspace giữa, Right Panel) theo bảng màu sáng dịu mắt của [design.md](file:///d:/tool_alltype/design.md).

**Why this priority**: Đây là khung nền bắt buộc để mọi phân hệ sáng tạo phía sau gắn vào và chạy được.

**Independent Test**: Khởi chạy launcher, kiểm tra `GET /healthz`, `GET /studio/api/bootstrap` và mở `GET /studio` trên trình duyệt hiển thị đúng theme `#F6F8FB` / `#EFF3F8` / `#FFFFFF`.

**Acceptance Scenarios**:

1. **Given** người dùng mở ứng dụng, **When** launcher khởi động Uvicorn thành công, **Then** hiển thị trạng thái `Running` và nút mở `/studio` trên trình duyệt.
2. **Given** giao diện `/studio` đã tải, **When** người dùng chuyển qua lại giữa các mục trên Sidebar, **Then** giao diện giữ nguyên bố cục 3 vùng và hiển thị đúng trạng thái Driver, Account Pool, Proxy.

---

### User Story 2 - Quản lý Account Pool, Cookie Extension & Proxy (Priority: P1)

Người dùng thêm tài khoản `muse.ai` bằng Cookie (nhập tay hoặc qua Chrome Extension `/admin/extension.zip`), cấu hình Gemini API Key, cấu hình HTTP/SOCKS5 Proxy, kiểm tra kết nối và bật cơ chế giữ phiên (`keepalive`).

**Why this priority**: Không có tài khoản/API hợp lệ thì các phân hệ tạo kịch bản, ảnh, video không thể gọi upstream.

**Independent Test**: Thêm 1 tài khoản qua `/studio/api/accounts`, kiểm tra `/studio/api/accounts/{id}/check`, `/studio/api/proxy/test` và `/studio/api/gemini/test`.

**Acceptance Scenarios**:

1. **Given** người dùng nhập Cookie hoặc import qua extension, **When** nhấn kiểm tra tài khoản, **Then** hệ thống cập nhật trạng thái (`Active` / `Cooldown` / `Expired`) và quota còn lại.
2. **Given** người dùng cấu hình Proxy và Gemini API Key, **When** nhấn Test, **Then** hệ thống trả về độ trễ/trạng thái kết nối bằng badge màu chuẩn (`--success` / `--danger`).

---

### User Story 3 - Browser/HTTP Driver & OpenAI-Compatible Chat Gateway (Priority: P2)

Hệ thống điều phối các request văn bản (`/v1/chat/completions`, `/v1/responses`, `/v1/models`) qua Browser Driver (`nodriver`/CDP Chromium cô lập cookie jar theo từng tài khoản) hoặc HTTP Driver (`curl_cffi`/`httpx`), kèm hàng đợi tác vụ nền (`tasks`).

**Why this priority**: Cung cấp lớp giao tiếp chuẩn hóa dùng chung cho tất cả các studio và công cụ bên ngoài.

**Independent Test**: Gửi POST `/v1/chat/completions` với model `gemini` hoặc `muse` và kiểm tra phản hồi chuẩn OpenAI + log request.

**Acceptance Scenarios**:

1. **Given** có ít nhất 1 tài khoản Active trong Pool, **When** nhận request `/v1/chat/completions`, **Then** hệ thống chọn tài khoản khả dụng, thực thi qua driver và trả về kết quả hợp lệ.
2. **Given** một tài khoản đang gặp lỗi hoặc bận, **When** có tài khoản khác trong Pool, **Then** hệ thống tự động xoay vòng sang tài khoản khả dụng khác.

### Edge Cases

- Chrome/Chromium chưa cài đặt hoặc phiên bản CDP không tương thích: báo rõ trạng thái tại `/studio/api/driver` và không làm treo server.
- Proxy lỗi hoặc Cookie hết hạn giữa chừng: đánh dấu trạng thái tài khoản, ghi log và hiển thị hướng dẫn kết nối lại (`/studio/api/cookie-connect`).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST cung cấp Desktop Launcher (`run_studio`) khởi động FastAPI/Uvicorn cục bộ và mở `/studio` trực tiếp (không yêu cầu key kích hoạt bản quyền).
- **FR-002**: Toàn bộ UI Launcher và Web Studio MUST tuân thủ bảng màu Light Mode, typography và bố cục 3 vùng trong [design.md](file:///d:/tool_alltype/design.md).
- **FR-003**: Hệ thống MUST hỗ trợ CRUD Account Pool, kiểm tra quota, `keepalive`, toggle bật/tắt, **tự động xoay vòng tài khoản** hoặc **chọn tài khoản chỉ định** (`account_id`), và tải Chrome Extension (`/admin/extension.zip`).
- **FR-004**: Hệ thống MUST hỗ trợ cấu hình & kiểm thử Proxy (`/studio/api/proxy/*`) và Gemini API Key (`/studio/api/gemini/config`, `/studio/api/gemini/test`).
- **FR-005**: Hệ thống MUST cung cấp Browser Driver (`nodriver`/CDP), HTTP Driver, hàng đợi tác vụ nền (`tasks`) với khả năng hủy (`/admin/tasks/{task_id}/cancel`) và API `/v1/chat/completions`, `/v1/responses`, `/v1/models`.

### Key Entities

- **Account**: `id`, `name/email`, `cookies`, `status` (`active`/`cooldown`/`expired`), `quota`, `last_checked`.
- **ProxyConfig**: `enabled`, `scheme` (`http`/`socks5`), `host`, `port`, `auth`, `latency_ms`.
- **BackgroundTask**: `task_id`, `type`, `status`, `progress`, `error_message`, `created_at`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Từ lúc khởi chạy đến khi `/healthz` phản hồi và `/studio` mở được mất dưới 5 giây (ở môi trường dev).
- **SC-002**: Người dùng nạp Cookie/API Key/Proxy và kiểm tra kết nối thành công trong dưới 2 phút.
- **SC-003**: Giao diện hiển thị 100% đúng Light Mode tokens trong [design.md](file:///d:/tool_alltype/design.md) và phản hồi lỗi driver/proxy rõ ràng.

## Assumptions

- Chạy trên Windows 64-bit, Python 3.13, có sẵn trình duyệt nhân Chromium khi dùng Browser Driver.
- Lưu trữ cấu hình và log cục bộ bằng SQLite (`aiosqlite`) và tệp cấu hình JSON/`.env`.
