# Feature Specification: F&B 10-Step Video Ad Production System

**Feature Branch**: `004-fnb-ad-pipeline`  
**Created**: 2026-12-16  
**Status**: Draft  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Depends On**: `001-studio-shell-and-accounts`, `002-image-video-core-and-tts`  
**Input**: Tách từ `SPEC.md` — Hệ thống sản xuất video quảng cáo F&B 10 bước (`/studio/api/fnb/*`, `/v1/fnb/*`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Quản lý Dự án F&B & Quy trình Khám phá (Bước 1–5) (Priority: P1)

Người dùng tạo dự án F&B (`/studio/api/fnb/projects`), hệ thống phân tích hình ảnh món ăn/đồ uống (`/analyze`), sinh nhiều phương án kịch bản (`/scripts`), cho phép chọn kịch bản (`/select-script`) và khóa prompt cho từng phân cảnh.

**Why this priority**: Thiết lập nền tảng nội dung chuẩn chỉnh và lưu trữ bền vững (`FnbProjectStore`) trước khi tốn tài nguyên render ảnh/video.

**Independent Test**: Tạo project F&B, chạy lần lượt `/analyze` → `/scripts` → `/select-script` và kiểm tra trạng thái lưu trong DB/store.

**Acceptance Scenarios**:

1. **Given** người dùng upload ảnh món ăn/đồ uống, **When** chạy bước phân tích và sinh kịch bản, **Then** hệ thống trả về nhiều phương án kịch bản F&B để lựa chọn.
2. **Given** người dùng chọn 1 kịch bản, **When** xác nhận `/select-script`, **Then** danh sách các cảnh (scenes) và prompt được khóa và lưu vào dự án.

---

### User Story 2 - Sản xuất Tự động Theo Cảnh & Khả năng Resume (Bước 6–8) (Priority: P1)

Hệ thống chạy sản xuất hàng loạt (`/produce`) hoặc theo từng cảnh riêng lẻ (`/scenes/{scene_number}/image|audio|video`) để tạo ảnh, tạo video chuyển động và tổng hợp giọng đọc, đồng thời hỗ trợ tiếp tục (`resume`) nếu bị gián đoạn.

**Why this priority**: Đảm bảo tính ổn định cho quy trình nhiều bước, tránh lãng phí thời gian/quota khi có lỗi mạng ở 1 cảnh.

**Independent Test**: Chạy `/produce`, giả lập ngắt ở cảnh 2, sau đó gọi `/resume` và xác nhận cảnh 1 không bị chạy lại.

**Acceptance Scenarios**:

1. **Given** dự án đã khóa kịch bản, **When** nhấn chạy sản xuất (`/produce`), **Then** Stepper 10 bước trên UI cập nhật trạng thái từng bước theo thời gian thực.
2. **Given** một cảnh bị lỗi khi tạo video, **When** người dùng nhấn "Thử lại cảnh này" hoặc `/resume`, **Then** hệ thống chỉ xử lý phần chưa hoàn thành.

---

### User Story 3 - Ghép Video Cuối, Tải về & Xuất Dự án (Bước 9–10) (Priority: P2)

Hệ thống ghép toàn bộ cảnh video + audio thành video quảng cáo F&B hoàn chỉnh (`/merge`), xác minh chất lượng và cho phép tải về (`/download`) hoặc xuất gói dự án (`/export`).

**Why this priority**: Hoàn thiện sản phẩm cuối cùng của pipeline 10 bước.

**Independent Test**: Gọi `/merge`, `/download`, `/export` trên một project đã hoàn tất các cảnh.

**Acceptance Scenarios**:

1. **Given** tất cả các cảnh đã có video và audio, **When** chạy `/merge`, **Then** hệ thống xuất MP4 hoàn chỉnh và cho phép xem trước/tải về.

### Edge Cases

- Chưa kết nối nhà cung cấp ảnh/video nào (`ensure_provider_ready`): báo lỗi rõ ràng kèm hướng dẫn cấu hình trong Account Pool / Gemini trước khi chạy bước 6–7.
- Người dùng chuyển đổi video provider giữa chừng (`muse_video` ↔ `google_veo` ↔ `external_http`): kiểm tra status qua `/studio/api/fnb/providers`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST triển khai `FnbProjectStore` lưu bền vững trạng thái 10 bước của từng dự án F&B.
- **FR-002**: Hệ thống MUST cung cấp đầy đủ REST API dưới cả `/studio/api/fnb/*` và `/v1/fnb/*` (projects, discover, analyze, scripts, select-script, produce, resume, scenes/image|audio|video, merge, download, export, providers).
- **FR-003**: Giao diện F&B MUST hiển thị Stepper ngang 10 bước với 4 trạng thái màu chuẩn trong [design.md](file:///d:/tool_alltype/design.md) và nút chạy lại từng cảnh.

### Key Entities

- **FnbProject**: `project_id`, `current_step` (1–10), `reference_images[]`, `analysis`, `candidate_scripts[]`, `selected_script`, `scenes[]`, `final_video_path`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Trạng thái từng bước và từng cảnh được bảo toàn 100% khi tắt mở lại ứng dụng hoặc gọi `resume`.
- **SC-002**: Người dùng có thể chạy lại độc lập từng cảnh (ảnh/audio/video) trong dưới 2 thao tác click.

## Assumptions

- Đã hoàn thành Feature `001` và `002`.
