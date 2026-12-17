# Feature Specification: TK Studio (TOOLKICHBAN-Client)

**Feature Branch**: `001-tk-studio-spec`  
**Created**: 2026-12-16  
**Status**: Approved  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Input**: Phân tích kỹ thuật từ tệp thực thi `d:\tool_alltype\TK Studio.exe` (PyInstaller 64-bit, Python 3.13, kiến trúc `run_studio` + `muse2api`)

---

## Tổng quan hệ thống (System Overview)

**TK Studio** là ứng dụng desktop đóng gói cho Windows kết hợp:
- **Desktop Launcher** (`run_studio` dùng `customtkinter`) để khởi chạy máy chủ cục bộ và mở giao diện Studio.
- **Local Backend Server** (`FastAPI` + `Uvicorn` trong package `muse2api`) cung cấp REST API nội bộ, OpenAI-compatible API (`/v1/*`), và điều phối các pipeline tạo nội dung AI.
- **Web-based Creative Studio UI** (`muse2api/web/studio.html`, `dashboard.html`, `accounts-demos.html`, `style/*`) phục vụ giao diện làm việc đa quy trình trên trình duyệt.
- **Local AI & Media Engine**: tích hợp TTS tiếng Việt offline (**VieNeu-TTS v3 Turbo / Nano** qua `onnxruntime`), tách nền ảnh (`rembg` / `pymatting`), ghép video/âm thanh (`imageio_ffmpeg`), và tự động hóa trình duyệt (`nodriver` / CDP / Chromium).

---

## Kiến trúc & Quy trình Tạo Ảnh / Tạo Video (Image & Video Generation Pipelines)

Dựa trên phân tích các module `muse2api.drivers.browser.driver`, `muse2api.services.gemini`, `muse2api.fnb.*`, `muse2api.services.lumreels` và `muse2api.core.video_merge`, công cụ vận hành quy trình tạo ảnh và video theo 2 luồng tạo ảnh và 3 luồng tạo/dựng video sau:

### 1. Quy trình Tạo Ảnh (Image Generation)
- **Luồng A — Muse.ai Gateway (`muse-image` qua Browser/HTTP Driver)**:
  1. Lấy tài khoản khả dụng từ Account Pool (đã gắn Cookie phiên `muse.ai`).
  2. Khởi tạo/tái sử dụng Browser Context cô lập trên Chromium headless qua CDP (`nodriver`).
  3. Nếu là chỉnh sửa/tham chiếu ảnh (`/v1/images/edits` hoặc Reference Lock), hệ thống đính kèm tệp ảnh cục bộ qua `DOM.setFileInputFiles` (hoặc fallback paste/drop) — lưu ý `muse.ai` không hỗ trợ mask inpainting nên ảnh đóng vai trò ảnh tham chiếu.
  4. Gửi prompt, theo dõi tiến trình render trên thread Muse, trích xuất URL ảnh và kiểm tra tính hợp lệ (`_validate_media_payload`) trước khi lưu cục bộ.
- **Luồng B — Google Gemini / Imagen 3 (`GeminiService.generate_image`, `FnbImageGenerator`)**:
  - **Gemini Multimodal Image Generation** (`gemini-2.0-flash-exp-image-generation` / `gemini-2.0-flash-preview-image-generation`): Hỗ trợ truyền kèm nhiều ảnh tham chiếu (Reference Lock) để giữ đồng nhất sản phẩm/nhân vật qua từng phân cảnh.
  - **Google Imagen 3** (`/models/imagen-3.0-generate-002:predict`): Tạo ảnh từ prompt với tùy chọn tỷ lệ khung hình (`aspectRatio`: `16:9`, `9:16`, v.v.).
- **Hậu kỳ ảnh**: Tách nền nhân vật/vật thể tự động bằng `rembg` / `pymatting` (`muse2api.core.matting`) để phục vụ ghép cảnh hoặc hoạt họa 2D.

### 2. Quy trình Tạo & Dựng Video (Video Generation & Rendering)
- **Cơ chế 1 — AI Video Generation từ Prompt / Ảnh Keyframe (`FnbVideoGenerator`, `/v1/videos`)**:
  - **Muse.ai Video Gateway (`MuseGatewayVideoProvider` / `muse-video`)**: Gửi prompt + ảnh keyframe lên `muse.ai` qua CDP, tự động xử lý các thẻ phê duyệt VM/Hatch trên giao diện Muse, trích xuất `<video> src` (hoặc fallback mở lightbox `... -> Save`) và xác thực file MP4 hợp lệ.
  - **Google Veo (`GoogleVeoVideoProvider`)**: Gọi API `veo-2.0-generate-001` bằng Gemini API Key, nhận `operation name` và polling cho đến khi có dữ liệu MP4.
  - **External HTTP Video Provider (`ExternalHttpVideoProvider`)**: Gọi API video bên thứ ba cấu hình qua biến môi trường (`MUSE2API_EXTERNAL_VIDEO_API_URL`, `MUSE2API_EXTERNAL_VIDEO_API_KEY`, `MUSE2API_EXTERNAL_VIDEO_MODEL`).
- **Cơ chế 2 — HyperFrames + FFmpeg HTML5 Scene Rendering (`LumReelsService`)**:
  1. Gửi kịch bản/yêu cầu sang Muse AI Agent để sinh timeline và mã cảnh HTML5 Canvas/SVG (`<scene_html>` dùng `VideoScene.define({ duration, fps: 30, width, height, setup(), render(t) })` theo khung `9:16` hoặc `16:9` cùng bộ preset trong `muse2api/web/style/presets/*.js`).
  2. Chạy render cục bộ bằng **Headless Chrome + HyperFrames + FFmpeg**: kết xuất từng frame 30fps, tổng hợp giọng đọc (VieNeu-TTS / `_internal_tts`) + hiệu ứng âm thanh (SFX), rồi trộn thành file MP4 hoàn chỉnh trên máy người dùng.
- **Cơ chế 3 — Hậu kỳ, Ghép đa cảnh & Lồng tiếng (`core.video_merge`, `FnbVideoComposer`)**:
  - Dùng **FFmpeg** (`imageio_ffmpeg`) để đọc thông số clip (`_probe_clip`), phát hiện khoảng giọng nói (`_detect_speech_bounds`), cắt/đồng bộ thời lượng từng cảnh khớp với audio liên tục (`merge_videos_with_continuous_narration`), tự động tách lời thoại thành phụ đề `.srt` (`split_narration_to_captions`) và xuất video MP4 hoàn chỉnh (`/studio/api/product/merge-videos`, `/studio/api/drama/merge-videos`, `/studio/api/fnb/projects/{id}/merge`, `/studio/api/dub-video`).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Khởi chạy Studio & Kết nối Tài khoản AI (Priority: P1)

Người dùng mở `TK Studio.exe` trên Windows, kết nối tài khoản AI (Cookie / API Key / Gemini / ElevenLabs / Proxy) và mở giao diện Creative Studio trên trình duyệt.

**Why this priority**: Đây là cổng vào cơ bản của ứng dụng; nếu chưa cấu hình tài khoản/driver, các workflow AI phía sau không thể vận hành.

**Independent Test**: Chạy `TK Studio.exe`, gọi `/healthz` và `/studio/api/bootstrap`, nạp Cookie hoặc API Key và kiểm tra `/studio` trả về giao diện Studio hợp lệ.

**Acceptance Scenarios**:

1. **Given** người dùng mở ứng dụng lần đầu, **When** launcher khởi động server cục bộ thành công, **Then** hệ thống mở giao diện Studio (`/studio`) và sẵn sàng cho phép cấu hình kết nối.
2. **Given** giao diện Studio đã mở, **When** người dùng nhập Cookie (thủ công hoặc qua Browser Extension `/admin/extension.zip`) hoặc Gemini/ElevenLabs API Key, **Then** hệ thống lưu cấu hình cục bộ và cho phép kiểm tra trạng thái kết nối (`/studio/api/accounts/{account_id}/check`, `/studio/api/gemini/test`).

---

### User Story 2 - Sản xuất Kịch bản & Video Review Sản phẩm Đa Ngành hàng (Priority: P1)

Người dùng tải ảnh sản phẩm lên phân hệ **Product Review** (`/product-review`), để AI phân tích hình ảnh sản phẩm, đề xuất phong cách, viết kịch bản bán hàng/review, viết lại lời thoại, tạo ảnh minh họa và ghép thành video hoàn chỉnh.

**Why this priority**: Là workflow cốt lõi phục vụ nhu cầu làm video review sản phẩm thương mại nhanh chóng.

**Independent Test**: Gửi ảnh sản phẩm qua `/studio/api/gemini/product/analyze-image`, sinh kịch bản qua `/studio/api/gemini/product/generate-script`, tạo ảnh và ghép video qua `/studio/api/product/merge-videos`.

**Acceptance Scenarios**:

1. **Given** người dùng đã cấu hình Gemini API hoặc tài khoản Muse, **When** tải ảnh sản phẩm lên và chọn phân tích, **Then** hệ thống trả về thông tin sản phẩm, gợi ý phong cách (`/studio/api/gemini/product/generate-styles`) và kịch bản theo ngữ cảnh.
2. **Given** kịch bản và các clip/ảnh cảnh đã được tạo, **When** người dùng nhấn ghép video (`/studio/api/product/merge-videos`), **Then** hệ thống ghép video kèm âm thanh và lưu tệp đầu ra vào thư mục media (`/studio/api/media`).

---

### User Story 3 - Hệ thống Sản xuất Video Quảng cáo F&B 10 Bước (Priority: P2)

Người dùng tạo dự án quảng cáo F&B (`/studio/api/fnb/projects`), hệ thống phân tích hình ảnh món ăn/đồ uống, sinh nhiều phương án kịch bản, cho phép chọn kịch bản, tạo ảnh/âm thanh/video theo từng cảnh (scene) và xuất video hoàn chỉnh.

**Why this priority**: Cung cấp quy trình tự động hóa chuyên sâu theo từng bước (10-step pipeline) có khả năng tạm dừng và tiếp tục (`resume`) từng cảnh riêng lẻ.

**Independent Test**: Tạo project F&B mới, chạy `/analyze` -> `/scripts` -> `/select-script` -> `/produce` (hoặc tạo từng scene `/scenes/{scene_number}/image|audio|video`) -> `/merge` -> `/export`.

**Acceptance Scenarios**:

1. **Given** một dự án F&B mới với ảnh nguyên liệu/món ăn, **When** người dùng chạy pipeline sản xuất (`/studio/api/fnb/projects/{project_id}/produce`), **Then** hệ thống tạo tuần tự ảnh, voice-over và video cho từng cảnh.
2. **Given** quá trình tạo bị gián đoạn ở một cảnh bất kỳ, **When** người dùng gọi `/resume` hoặc chạy lại riêng cảnh đó (`/scenes/{scene_number}/video`), **Then** hệ thống tiếp tục từ trạng thái dở dang mà không phải làm lại các cảnh đã xong.

---

### User Story 4 - Tạo Phim Truyền Hình, Truyện Chữ, Hài & LumReels Video Studio (Priority: P2)

Người dùng sử dụng các studio chuyên biệt gồm **TV Series Studio** (`/series`), **Drama** (`/drama`), **Tạo Truyện Chữ AI** (`/story`), **Blocky Comedy** (`/blocky-comedy`), **Pet Comedy** (`/pet-comedy`) và **LumReels Video Studio** (`/studio/api/lumreels/*`, `/studio/style/*`) với các preset phong cách dựng sẵn (như `ban_do_su_viet`, `ho_so_mat`, `hoat_hinh_chibi`, `kodai_doodle`, `minimal_2d`, `pill_story`, `quan_su_2d`, `su_giay`, `what_if_canvas`).

**Why this priority**: Mở rộng hệ sinh thái sáng tạo nội dung đa định dạng (truyện, phim ngắn nhiều tập, video hoạt họa 2D/chibi/lịch sử).

**Independent Test**: Tạo project series (`/studio/api/series/projects`) hoặc job LumReels (`/studio/api/lumreels/jobs`) với một preset trong `/studio/style/*` và kiểm tra tiến độ/thư mục đầu ra.

**Acceptance Scenarios**:

1. **Given** người dùng chọn một preset phong cách trong LumReels, **When** gửi yêu cầu tạo job (`/studio/api/lumreels/jobs`), **Then** hệ thống xử lý tách nền/nhân vật (`rembg`/`matting`), tạo giọng đọc và render video đầu ra.
2. **Given** người dùng quản lý dự án phim nhiều tập trong TV Series Studio, **When** tạo hoặc cập nhật dự án (`/studio/api/series/projects`), **Then** hệ thống lưu trạng thái dự án cục bộ bằng SQLite/JSON và hỗ trợ ghép video (`/studio/api/drama/merge-videos`).

---

### User Story 5 - Tổng hợp Giọng nói (TTS), Nhân bản Giọng & Lồng tiếng Video (Priority: P2)

Người dùng chuyển văn bản thành giọng nói tiếng Việt chất lượng cao bằng **VieNeu-TTS v3 Turbo/Nano** chạy cục bộ (với các giọng mẫu như Bình, Ly, Ngọc, Tuyên, Vĩnh, Đoan hoặc voice cloning), **ElevenLabs**, **Gemini TTS**, hoặc **Muse Voice**, và hỗ trợ lồng tiếng trực tiếp cho video (`/studio/api/dub-video`).

**Why this priority**: Voice-over tự nhiên (đặc biệt tiếng Việt đa vùng miền Bắc/Nam chạy offline) là thành phần thiết yếu cho hầu hết các pipeline video.

**Independent Test**: Gọi `/v1/voice/load` và `/v1/voice/generate` (hoặc `/studio/api/voices/preview`) để tạo tệp âm thanh WAV/MP3 và phát thử.

**Acceptance Scenarios**:

1. **Given** engine VieNeu-TTS cục bộ đã sẵn sàng, **When** người dùng chọn giọng đọc mẫu hoặc cung cấp mẫu giọng clone và nhập văn bản, **Then** hệ thống tổng hợp âm thanh tiếng Việt offline thông qua `onnxruntime` và `sea_g2p`.
2. **Given** người dùng có tệp video gốc và kịch bản thoại, **When** sử dụng chức năng lồng tiếng (`/studio/api/dub-video`), **Then** hệ thống tạo âm thanh mới và ghép đồng bộ vào video.

---

### User Story 6 - Quản lý Account Pool, Proxy & OpenAI-Compatible API Gateway (Priority: P3)

Người dùng quản lý nhiều tài khoản nguồn (Account Pool) với cơ chế giữ phiên (`keepalive`), kiểm tra quota, xoay vòng tài khoản, cấu hình Proxy (`/studio/api/proxy/*`), và sử dụng các endpoint chuẩn OpenAI (`/v1/chat/completions`, `/v1/responses`, `/v1/images/generations`, `/v1/videos`) cho các công cụ bên ngoài.

**Why this priority**: Giúp mở rộng công suất xử lý, tránh giới hạn rate-limit từ một tài khoản đơn lẻ và cho phép tích hợp với bên thứ ba.

**Independent Test**: Import tài khoản vào pool, kiểm tra `/studio/api/accounts/{account_id}/quota` và gửi request tới `/v1/chat/completions`.

**Acceptance Scenarios**:

1. **Given** nhiều tài khoản đã được thêm vào pool, **When** một tài khoản hết quota hoặc gặp lỗi, **Then** hệ thống hỗ trợ xoay vòng sang tài khoản khả dụng khác hoặc cho phép reset/toggle trạng thái tài khoản.
2. **Given** người dùng cấu hình HTTP/SOCKS proxy, **When** nhấn kiểm tra proxy (`/studio/api/proxy/test`), **Then** hệ thống xác minh khả năng kết nối trước khi áp dụng cho driver trình duyệt/HTTP.

---

### Edge Cases

- **Mất kết nối mạng hoặc Proxy lỗi**: Các workflow gọi Gemini/ElevenLabs/Muse upstream phải báo lỗi rõ ràng, không làm treo UI và giữ nguyên tiến độ các bước cục bộ đã hoàn thành.
- **Lỗi trình duyệt tự động (`nodriver` / CDP)**: Khi Chrome/Chromium chưa cài đặt hoặc cookie hết hạn, hệ thống phải thông báo trạng thái driver (`/studio/api/driver`) và hướng dẫn kết nối lại cookie (`/studio/api/cookie-connect`).
- **Tài nguyên phần cứng hạn chế khi chạy VieNeu-TTS hoặc `rembg` / `ffmpeg`**: Cần cơ chế khóa/hàng đợi tác vụ (`capture_lock`, `tasks`) để tránh tràn RAM hoặc xung đột tệp tạm khi render đồng thời.
- **Gián đoạn giữa pipeline nhiều bước (F&B / LumReels / Merge)**: Cho phép hủy tác vụ (`/admin/tasks/{task_id}/cancel`) hoặc tiếp tục (`resume`) từ bước gần nhất.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST cung cấp Desktop Launcher (`run_studio`) khởi động FastAPI/Uvicorn cục bộ và mở giao diện Web Studio (`/studio`) trực tiếp mà không yêu cầu bước kích hoạt bản quyền.
- **FR-002**: Hệ thống MUST hỗ trợ quản lý tài khoản nguồn (Account Pool: thêm, sửa, xóa, bật/tắt, kiểm tra quota, giữ phiên `keepalive`, nhập cookie qua extension `/admin/extension.zip`).
- **FR-003**: Hệ thống MUST cung cấp đầy đủ 13 phân hệ sáng tạo trên Sidebar: **Tạo hình ảnh** (hỗ trợ Batch mỗi dòng 1 prompt, Negative prompt, AI nâng cấp prompt, tối đa 4 ảnh tham chiếu, bộ **Phong cách nghệ thuật** cấu hình động có `prompt_suffix` ghép vào prompt khi tạo, chọn **Số ảnh/prompt** `1/2/4`, **Phông nền** `Mặc định`/`Tách nền PNG`, và **3 nút nhanh trên ảnh**: `Thay đồ`, `Biến thể`, `Tạo video`), **Thay đổi trang phục** (Virtual Try-On / Outfit Swap), **Tạo video**, **Video AI Studio** (LumReels `/studio/api/lumreels/*`), **Review Affiliate** (`/product-review`), **Workflow AI / F&B 10-Step Pipeline** (`/studio/api/fnb/*`), **Video Drama** (`/drama`), **Hài Thú Nhân Hóa** (`/pet-comedy`), **Hài Roblox & Minecraft** (`/blocky-comedy`), **Thế Giới Động Vật**, **Kiến Thức & Nếu Như**, **Tạo Truyện Chữ AI** (`/story`), **TV Series** (`/series`), và **Giọng Nói AI (Local)**.
- **FR-011**: Hệ thống MUST cung cấp phân hệ **Thư viện (Media Library)** và bảng **Lịch sử** bên phải (click vào mục lịch sử để xem lại ngay trên khung giữa, nút `Xem tất cả` mở Thư viện) quản lý toàn bộ ảnh/video/audio đã tạo.
- **FR-012**: Hệ thống MUST hỗ trợ **Xoay vòng tài khoản tự động** trong Account Pool hoặc chọn **tài khoản cụ thể** khi tạo ảnh/video, đồng thời hiển thị **tiến trình % trực tiếp** trong khung Kết quả & tiến trình.
- **FR-004**: Hệ thống MUST tích hợp đa dạng bộ tổng hợp giọng nói: **VieNeu-TTS v3 Turbo/Nano** (offline), **ElevenLabs TTS**, **Gemini TTS**, và **Muse Voice**, cùng tính năng lồng tiếng video (`/studio/api/dub-video`).
- **FR-005**: Hệ thống MUST cung cấp khả năng xử lý media cục bộ: tách nền ảnh (`rembg` / `pymatting`), cắt ghép và trộn âm thanh/video bằng FFmpeg (`imageio_ffmpeg`, `video_merge`, `core.audio`), tự động đồng bộ thời lượng cảnh theo narration liên tục và xuất phụ đề `.srt`.
- **FR-009**: Hệ thống MUST hỗ trợ đa nhà cung cấp tạo ảnh (**Muse.ai Gateway**, **Gemini Multimodal Image Generation** với Reference Lock, **Imagen 3**) và đa cơ chế tạo video (**Muse.ai Video Gateway**, **Google Veo `veo-2.0-generate-001`**, **External HTTP Video Provider**, và **HyperFrames + FFmpeg HTML5 Canvas Rendering** cho LumReels).
- **FR-010**: Toàn bộ giao diện Desktop Launcher và Web Studio MUST tuân thủ hệ thống thiết kế Light Mode dịu mắt, bảng màu CSS variables, typography và bố cục 3 vùng quy định trong [design.md](file:///d:/tool_alltype/design.md).
- **FR-006**: Hệ thống MUST cung cấp API tương thích chuẩn OpenAI (`/v1/chat/completions`, `/v1/responses`, `/v1/images/generations`, `/v1/images/edits`, `/v1/videos`, `/v1/models`) điều phối qua Browser Driver (`nodriver`/CDP) hoặc HTTP Driver (`curl_cffi`/`httpx2`).
- **FR-007**: Hệ thống MUST hỗ trợ cấu hình và kiểm thử Proxy (`/studio/api/proxy/config`, `/studio/api/proxy/test`) cũng như Gemini API Key (`/studio/api/gemini/config`, `/studio/api/gemini/test`).
- **FR-008**: Hệ thống MUST lưu trữ bền vững dữ liệu dự án, tài khoản, log request và trạng thái tác vụ tại máy khách (SQLite / `aiosqlite` / tệp cấu hình cục bộ).

### Key Entities

- **Account (Pool Item)**: Thông tin đăng nhập/cookie, trạng thái hoạt động, quota còn lại, lịch sử sử dụng và giữ phiên (`keepalive`).
- **Creative Project (F&B / Series / Product Review)**: Định danh dự án (`project_id`), dữ liệu đầu vào (ảnh sản phẩm, mô tả), kịch bản được chọn, danh sách cảnh (`scenes`) gồm prompt, ảnh, audio và video.
- **LumReels Job**: Mã công việc (`job_id`), preset phong cách (`style`), danh sách nhân vật/tài nguyên đã tách nền, tiến độ xử lý và thư mục xuất tệp.
- **Voice Profile**: Tên giọng đọc, loại engine (`vieneu`, `elevenlabs`, `gemini`, `muse`), tệp mẫu giọng (`.wav`/`.pt`/`.txt` cho cloning) và tham số tổng hợp.
- **Background Task**: Mã tác vụ (`task_id`), loại tác vụ (render, TTS, merge, driver), trạng thái (running, completed, cancelled, failed) và nhật ký thực thi.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Thời gian từ lúc mở `TK Studio.exe` đến khi local server phản hồi `/healthz` và mở giao diện `/studio` đạt dưới 10 giây trên máy tính cấu hình phổ thông (sau lần giải nén đầu tiên).
- **SC-002**: Người dùng có thể nạp Cookie/API Key và kiểm tra kết nối thành công trong vòng dưới 2 phút.
- **SC-003**: Engine **VieNeu-TTS** cục bộ tổng hợp được đoạn thoại tiếng Việt ngắn (1–2 câu) hoàn toàn offline mà không phụ thuộc kết nối Internet.
- **SC-004**: Pipeline sản xuất video (Product Review / F&B / LumReels) hỗ trợ khôi phục (`resume`) hoặc chạy lại từng cảnh riêng lẻ mà không làm mất dữ liệu các cảnh đã hoàn thành.
- **SC-005**: Giao diện Studio hiển thị đầy đủ trạng thái tác vụ, lỗi driver/proxy/quota rõ ràng giúp người dùng tự xử lý được ít nhất 90% sự cố kết nối thông thường mà không cần can thiệp kỹ thuật.

---

## Assumptions

- Ứng dụng chạy trên hệ điều hành **Windows 64-bit** (`x86_64`), có quyền ghi dữ liệu cấu hình, cache model và tệp media đầu ra trên ổ đĩa cục bộ.
- Các tác vụ AI đám mây (tạo kịch bản Gemini, tạo ảnh/video qua Muse/Upstream, ElevenLabs) yêu cầu kết nối Internet ổn định và người dùng tự cung cấp Cookie hoặc API Key hợp lệ.
- Trình duyệt nhân Chromium (Chrome/Edge) đã được cài đặt trên máy khi sử dụng Browser Driver (`nodriver` / CDP) hoặc Browser Extension để lấy Cookie.
- Các phân hệ và endpoint được đặc tả dựa trên cấu trúc gói `run_studio`, `muse2api`, `vieneu` và tài nguyên web đóng gói bên trong `TK Studio.exe`.
