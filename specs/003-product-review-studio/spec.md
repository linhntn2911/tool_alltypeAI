# Feature Specification: Product Review AI Studio

**Feature Branch**: `003-product-review-studio`  
**Created**: 2026-12-16  
**Status**: Draft  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Depends On**: `001-studio-shell-and-accounts`, `002-image-video-core-and-tts`  
**Input**: Tách từ `SPEC.md` — Phân hệ Kịch bản & Video Review Sản phẩm Đa Ngành hàng (`/product-review`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Phân tích Ảnh Sản phẩm & Đề xuất Phong cách (Priority: P1)

Người dùng tải ảnh sản phẩm lên màn hình **Product Review** (`/product-review`), AI phân tích đặc điểm sản phẩm (`/studio/api/gemini/product/analyze-image`) và gợi ý các phong cách review phù hợp (`/studio/api/gemini/product/generate-styles`).

**Why this priority**: Bước đầu tiên giúp tự động hóa việc hiểu sản phẩm từ ảnh chụp thực tế.

**Independent Test**: Upload 1 ảnh sản phẩm, gọi endpoint phân tích và gợi ý phong cách, nhận về mô tả sản phẩm + danh sách style.

**Acceptance Scenarios**:

1. **Given** người dùng đã cấu hình Gemini API hoặc Muse, **When** upload ảnh sản phẩm và nhấn "Phân tích ảnh", **Then** hệ thống trả về thông tin sản phẩm (tên, công dụng, điểm nổi bật) và gợi ý phong cách review.

---

### User Story 2 - Sinh Kịch bản, Chỉnh sửa Lời thoại & Tạo Ảnh Cảnh (Priority: P1)

Từ kết quả phân tích và phong cách đã chọn, hệ thống sinh kịch bản theo từng phân cảnh (`/studio/api/gemini/product/generate-script`), cho phép người dùng chỉnh sửa hoặc nhờ AI viết lại lời thoại (`/studio/api/gemini/product/rewrite-dialogue`), và tạo ảnh minh họa cho từng cảnh (`/studio/api/gemini/product/generate-image`).

**Why this priority**: Tạo ra bộ khung kịch bản + hình ảnh đồng nhất sản phẩm cho video review.

**Independent Test**: Sinh kịch bản 3–5 cảnh, gọi viết lại thoại cho 1 cảnh và tạo ảnh minh họa cho cảnh đó.

**Acceptance Scenarios**:

1. **Given** người dùng chọn phong cách review, **When** nhấn "Sinh kịch bản", **Then** hiển thị danh sách Scene Card (mỗi card có mô tả cảnh, prompt ảnh và lời thoại).
2. **Given** người dùng không ưng lời thoại của một cảnh, **When** nhấn "Viết lại thoại", **Then** chỉ lời thoại của cảnh đó được cập nhật mà không mất các cảnh khác.

---

### User Story 3 - Tạo Giọng đọc & Ghép Video Review Hoàn Chỉnh (Priority: P2)

Người dùng chọn giọng đọc (VieNeu-TTS / Gemini TTS / ElevenLabs), hệ thống tạo âm thanh, tạo/nhận clip cảnh và ghép thành video review hoàn chỉnh kèm phụ đề qua `/studio/api/product/merge-videos`.

**Why this priority**: Hoàn tất đầu ra MP4 sẵn sàng đăng tải cho người dùng.

**Independent Test**: Chọn giọng đọc và nhấn "Ghép Video Hoàn Chỉnh", kiểm tra file MP4 đầu ra trong `/studio/api/media`.

**Acceptance Scenarios**:

1. **Given** các cảnh đã có ảnh/clip và lời thoại, **When** nhấn "Ghép Video Hoàn Chỉnh", **Then** hệ thống tổng hợp TTS, ghép video bằng FFmpeg và cho phép xem trước trực tiếp trên Right Panel.

### Edge Cases

- Ảnh sản phẩm tải lên quá lớn hoặc sai định dạng: kiểm tra định dạng ảnh hợp lệ trước khi gửi sang AI.
- Mất kết nối khi đang tạo ảnh cảnh thứ 3: giữ nguyên các cảnh 1, 2 và cho phép tạo lại riêng cảnh 3.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST cung cấp giao diện `/product-review` (tab **Review Affiliate**) tuân thủ bố cục Light Mode Navy-Header trong [design.md](file:///d:/tool_alltype/design.md), hỗ trợ tối đa 4 ảnh tham chiếu có nhãn (`Sản phẩm/Bao bì`, `Bên trong/Ruột sản phẩm`, `Người mẫu`, `Bối cảnh`), cấu hình ngành hàng & chế độ tương tác động (`GET /studio/api/product/options`).
- **FR-002**: Hệ thống MUST cung cấp đầy đủ các API `/studio/api/gemini/product/analyze-image`, `generate-styles`, `generate-script` (kèm `preservation_rule`, `preserve_packaging_labels`, `pov_hands_only`, giọng vùng miền `bac`/`nam`), `rewrite-dialogue` (chế độ `fit` căn độ dài theo giây & `fresh` viết mới), `generate-image`.
- **FR-003**: Hệ thống MUST giữ ảnh sản phẩm gốc + ảnh nhân vật/bối cảnh làm tham chiếu có nhãn (`_collect_product_ref_images`) khi sinh ảnh các phân cảnh.
- **FR-004**: Hệ thống MUST hỗ trợ ghép video review (`video_urls` / `scene_video_asset_ids`), lồng tiếng theo vùng miền (`dub_mode`), chỉnh tốc độ (`speed`), cắt khoảng lặng (`trim_silence`) và xuất phụ đề `.srt` qua `/studio/api/product/merge-videos`.

### Key Entities

- **ProductReviewProject**: `project_id`, `product_image_path`, `analysis_result`, `selected_style`, `scenes[]`, `final_video_path`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Người dùng hoàn thành quy trình từ upload ảnh sản phẩm đến xuất video review MP4 trong dưới 5 phút.
- **SC-002**: Có thể chỉnh sửa thoại và tạo lại ảnh từng cảnh riêng lẻ mà không phải chạy lại toàn bộ kịch bản.

## Assumptions

- Đã hoàn thành Feature `001` và `002`.
