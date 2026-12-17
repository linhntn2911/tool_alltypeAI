# Feature Specification: TV Series, Drama, Story & Comedy Studios

**Feature Branch**: `006-series-drama-story-comedy`  
**Created**: 2026-12-16  
**Status**: Draft  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Depends On**: `001-studio-shell-and-accounts`, `002-image-video-core-and-tts`  
**Input**: Tách từ `SPEC.md` — Các phân hệ sáng tạo nội dung mở rộng: TV Series (`/series`), Drama (`/drama`), Tạo Truyện Chữ AI (`/story`), Blocky Comedy (`/blocky-comedy`), Pet Comedy (`/pet-comedy`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - TV Series Studio (`/series`) (Priority: P1)

Người dùng tạo và quản lý dự án phim truyền hình nhiều tập (`/studio/api/series/projects`), lưu tuyến nhân vật, bối cảnh và kịch bản từng tập xuyên suốt để giữ tính nhất quán giữa các tập.

**Why this priority**: Phục vụ người dùng làm kênh phim ngắn/series dài kỳ cần quản lý nhiều tập trong cùng một dự án.

**Independent Test**: Tạo project series mới (`POST /studio/api/series/projects`), cập nhật danh sách tập/nhân vật và kiểm tra lưu trữ bền vững.

**Acceptance Scenarios**:

1. **Given** người dùng mở `/series`, **When** tạo mới hoặc mở một dự án series, **Then** hệ thống tải đầy đủ thông tin nhân vật, tập phim và tiến độ sản xuất.

---

### User Story 2 - Drama Studio & Ghép Video Kịch tính (`/drama`) (Priority: P2)

Người dùng xây dựng kịch bản phim ngắn kịch tính tại `/drama`, tạo các cảnh quay và ghép nối thành tập phim hoàn chỉnh qua `/studio/api/drama/merge-videos`.

**Why this priority**: Tận dụng lõi tạo ảnh/video/TTS để phục vụ riêng dòng nội dung drama ngắn.

**Independent Test**: Mở `/drama`, tạo danh sách cảnh và gọi `/studio/api/drama/merge-videos` để xuất MP4.

**Acceptance Scenarios**:

1. **Given** các cảnh drama đã sẵn sàng, **When** nhấn ghép video (`/studio/api/drama/merge-videos`), **Then** hệ thống xuất tệp MP4 hoàn chỉnh kèm âm thanh.

---

### User Story 3 - Tạo Truyện Chữ AI, Hài Kịch, Thế Giới Động Vật & Kiến Thức / Nếu Như (Priority: P3)

Người dùng sử dụng các phân hệ chuyên biệt gồm **Tạo Truyện Chữ AI** (`/story`), **Hài Thú Nhân Hóa** (`/pet-comedy`), **Hài Roblox & Minecraft** (`/blocky-comedy`), **Thế Giới Động Vật** (phim tài liệu/khám phá thế giới tự nhiên) và **Kiến Thức & Nếu Như** (giải thích kiến thức, giả thuyết What-If).

**Why this priority**: Hoàn thiện hệ sinh thái đa dạng thể loại trên thanh điều hướng Sidebar của Studio.

**Independent Test**: Truy cập từng route `/story`, `/blocky-comedy`, `/pet-comedy`, tạo một kịch bản mẫu và kiểm tra phản hồi AI hợp lệ.

**Acceptance Scenarios**:

1. **Given** người dùng chọn một trong các phân hệ trên Sidebar, **When** nhập ý tưởng và chạy sinh nội dung, **Then** hệ thống áp dụng đúng system prompt của thể loại đó và trả về kịch bản/cảnh tương ứng.

### Edge Cases

- Xóa hoặc đóng dở một dự án Series đang chỉnh sửa: dữ liệu đã lưu trước đó vẫn còn nguyên trong `/studio/api/series/projects`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST cung cấp API CRUD cho dự án TV Series (`/studio/api/series/projects`, `/studio/api/series/projects/{project_id}`).
- **FR-002**: Hệ thống MUST cung cấp các route giao diện `/series`, `/drama`, `/story`, `/blocky-comedy`, `/pet-comedy` tuân thủ Light Mode trong [design.md](file:///d:/tool_alltype/design.md).
- **FR-003**: Hệ thống MUST hỗ trợ ghép video cho Drama qua `/studio/api/drama/merge-videos`.

### Key Entities

- **SeriesProject**: `project_id`, `title`, `characters[]`, `episodes[]`, `created_at`, `updated_at`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Tất cả 5 phân hệ mở rộng tải được giao diện sạch sẽ, không lỗi console và dùng chung hệ thống Account/Driver/TTS từ Feature 001 & 002.

## Assumptions

- Đã hoàn thành Feature `001` và `002`.
