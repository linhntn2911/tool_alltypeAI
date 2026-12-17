# Phase 0 Research: Studio Launcher, Light UI Shell & Account/Proxy Gateway

**Feature**: `001-studio-shell-and-accounts`  
**Date**: 2026-12-16

## Technical Decisions & Rationale

### 1. Local Server & Desktop Launcher Architecture
- **Decision**: Dùng `run_studio` (`customtkinter` với theme Light `#F6F8FB` / `#FFFFFF`) khởi chạy `uvicorn` nhúng trên `127.0.0.1` (cổng mặc định tự động chọn hoặc `8000` nếu trống) chạy ứng dụng `FastAPI` (`muse2api.app`).
- **Rationale**: Tách biệt nhẹ nhàng giữa launcher desktop (quản lý tiến trình, mở trình duyệt, mở thư mục media) và giao diện Web Studio phong phú trên trình duyệt. Khởi động nhanh (< 5s), dễ debug và phát triển độc lập.
- **Alternatives Considered**: Nhúng WebView2/PyWebView vào cửa sổ desktop; tuy nhiên chạy trên trình duyệt hệ thống giúp hỗ trợ Chrome Extension nhập cookie và DevTools thuận tiện hơn.

### 2. Web Studio Light UI Implementation
- **Decision**: Sử dụng kiến trúc tĩnh HTML5 + Vanilla JS/CSS (hoặc module hóa CSS variables theo [design.md](file:///d:/tool_alltype/design.md)) được phục vụ trực tiếp bởi FastAPI (`StaticFiles` / `HTMLResponse`), không yêu cầu build step Node.js phức tạp ở runtime.
- **Rationale**: Dễ đóng gói bằng PyInstaller hoặc chạy trực tiếp bằng Python 3.13, đảm bảo 100% tuân thủ bảng màu `#F6F8FB`, `#EFF3F8`, `#FFFFFF`, `#2563EB`, `#0D9488` và font `Be Vietnam Pro` / `Quicksand` / `JetBrains Mono`.

### 3. Storage & Persistence (`aiosqlite` + Config JSON)
- **Decision**: Dùng SQLite qua `aiosqlite` lưu trữ bảng `accounts`, `request_logs`, `tasks` tại thư mục dữ liệu cục bộ (`data/tk_studio.db`), kết hợp file JSON cấu hình cho `proxy` và `gemini_config` (mã hóa/ẩn API key khi trả về UI).
- **Rationale**: Không cần cài đặt DB server ngoài, hỗ trợ async tốt với FastAPI, dễ backup/reset.

### 4. Browser Automation & HTTP Drivers
- **Decision**: Triển khai lớp trừu tượng `BaseDriver` với hai driver chính:
  - `BrowserDriver`: Dùng `nodriver` điều khiển một tiến trình Chromium qua Chrome DevTools Protocol (CDP), mỗi tài khoản `muse.ai` sử dụng một `BrowserContext` cô lập cookie jar.
  - `HTTPDriver`: Dùng `curl_cffi` / `httpx` cho các request nhẹ hoặc gọi API trực tiếp (Gemini, Proxy test).
- **Rationale**: Cô lập `BrowserContext` giúp chuyển đổi tài khoản trong Pool tức thì mà không phải xóa/nạp lại cookie toàn cục.

### 5. Chrome Extension Cookie Connect
- **Decision**: Đóng gói thư mục extension Manifest V3 (`manifest.json`, `popup.html`, `popup.js`) và phục vụ dưới dạng file ZIP qua `GET /admin/extension.zip`, gửi cookie trực tiếp về `POST /studio/api/cookie-connect`.
- **Rationale**: Giúp người dùng import cookie `muse.ai` chỉ với 1 click thay vì copy thủ công.
