# Feature Specification: Video AI Studio (LumReels — 77 Styles & 9 Danh mục)

**Feature Branch**: `005-lumreels-video-studio`  
**Created**: 2026-12-16  
**Updated**: 2026-12-16  
**Status**: In Progress  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Depends On**: `001-studio-shell-and-accounts`, `002-image-video-core-and-tts`  
**Input**: Tách từ `SPEC.md` và đối chiếu `TK Studio.exe` (`lumreels_catalog` -> `data/video_ai_styles.json`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Chọn Danh Mục & Phong Cách Video AI Từ 77 Style Chuẩn (Priority: P1)

Người dùng mở **Video AI Studio**, nhập **Chủ đề / Nội dung video**, tuỳ chọn nhập **Thương hiệu kênh (Host)**, lọc theo **9 danh mục** (`Tất cả danh mục (77)` hoặc từng danh mục: `Style Đã Tạo (201–257) (48)`, `Tin tức Công nghệ (1)`, `Người que & Vẽ tay (2)`, `Kể chuyện & Bí ẩn (7)`, `Đa dụng (Mọi chủ đề) (1)`, `Giáo dục & Tài chính (5)`, `Quảng cáo & Bán hàng (9)`, `Văn hóa Việt Nam (2)`, `Đời sống & Giải trí (2)`), chọn một trong **77 style** đầy đủ tên và mô tả chi tiết, chọn **Thời lượng** (`30 giây`, `45 giây`, `60 giây`, `90 giây`), **Tỷ lệ khung** (`9:16 (TikTok)`, `16:9 (YouTube)`, `1:1 (Vuông)`), **Giọng đọc AI** kèm nút **Nghe thử** và **Chế độ âm thanh** (`Giọng + Nhạc nền + SFX`, `Chỉ giọng đọc AI`, `Giọng + SFX`).

**Why this priority**: Toàn bộ danh mục và 77 style được nạp động từ `data/video_ai_styles.json` (trích xuất từ `TK Studio.exe`), không fix cứng trong HTML/JS.

**Independent Test**: Gọi `GET /studio/api/lumreels/options` và xác nhận trả về đủ `77` styles trong `templates`, `9` `categories`, `durations`, `aspect_ratios`, `audio_modes`.

### User Story 2 - Quy Trình 4 Bước Bất Đồng Bộ & Tiến Độ + Nhật Ký Trực Tiếp (Priority: P1)

Khi nhấn **Tạo Kịch Bản & Render Video**, hệ thống tạo job bất đồng bộ (`POST /studio/api/lumreels/jobs`) và thực thi 4 bước:
1. **Bước 1/4 (`Scripting`)**: Sinh kịch bản lời thoại và phân cảnh JSON theo phong cách đã chọn (qua Gemini hoặc fallback cục bộ có cấu trúc).
2. **Bước 2/4 (`TTS`)**: Tổng hợp giọng đọc tiếng Việt bằng `VieNeu-TTS` (kèm tuỳ chọn nghe thử qua `POST /studio/api/lumreels/voice-preview`).
3. **Bước 3/4 (`Render`)**: Kết xuất khung hình video theo đúng tỷ lệ `9:16` / `16:9` / `1:1` và thời lượng mục tiêu.
4. **Bước 4/4 (`Mux MP4`)**: Ghép video, phụ đề `.srt` và âm thanh (`voice` + nhạc nền/SFX mô phỏng nếu chọn) thành file MP4 lưu vào `MediaStore` và cập nhật `lumreels_jobs`.

**Why this priority**: Người dùng cần theo dõi tiến độ `%`, bước hiện tại (`Bước 1/4`..`4/4`), log chi tiết và xem ngay video kết quả.

**Independent Test**: Gọi `POST /studio/api/lumreels/jobs`, poll `GET /studio/api/lumreels/jobs` đến khi `status == "completed"`, kiểm tra `output_asset_id` trỏ tới file `.mp4` hợp lệ.

### User Story 3 - Lịch Sử Video AI & Quản Lý Job (Priority: P2)

Người dùng xem danh sách job trong thẻ **Lịch sử Video AI**, click vào job đã hoàn tất để phát lại trong khung **Video Kết Quả**, xoá từng job (`DELETE /studio/api/lumreels/jobs/{job_id}`) hoặc xoá tất cả (`DELETE /studio/api/lumreels/jobs`).

**Independent Test**: Tạo job, kiểm tra hiển thị trong `GET /studio/api/lumreels/jobs`, xoá 1 job và xoá toàn bộ danh sách.

## Requirements *(mandatory)*

- **FR-001**: Hệ thống MUST nạp toàn bộ 77 styles, 9 categories, durations, aspect_ratios, audio_modes từ `data/video_ai_styles.json` thông qua `GET /studio/api/lumreels/options`.
- **FR-002**: Hệ thống MUST cung cấp API kiểm tra môi trường (`GET /studio/api/lumreels/status`, `POST /studio/api/lumreels/check`).
- **FR-003**: Hệ thống MUST hỗ trợ nghe thử giọng (`POST /studio/api/lumreels/voice-preview`) và quản lý job (`GET/POST/DELETE /studio/api/lumreels/jobs`).
- **FR-004**: Giao diện **Video AI Studio** MUST tuân thủ Light Mode (`#F1F5F9`, `#0B1E36`, `#FFFFFF`, `#0D9488`) theo [design.md](file:///d:/tool_alltype/design.md), hiển thị tên style đầy đủ không bị cắt cụt.

## Success Criteria *(mandatory)*

- **SC-001**: `GET /studio/api/lumreels/options` trả về chính xác 77 styles và 9 categories.
- **SC-002**: Job Video AI chạy bất đồng bộ hoàn tất xuất file MP4 có thể phát lại và tải xuống.
- **SC-003**: Toàn bộ `pytest tests/ -v` đạt 100% pass.
