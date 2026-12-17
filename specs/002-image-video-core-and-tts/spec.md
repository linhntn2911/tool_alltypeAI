# Feature Specification: Core Image/Video Generation, Media Merge & VieNeu-TTS

**Feature Branch**: `002-image-video-core-and-tts`  
**Created**: 2026-12-16  
**Status**: Draft  
**Design Reference**: [design.md](file:///d:/tool_alltype/design.md)  
**Depends On**: `001-studio-shell-and-accounts`  
**Input**: Tách từ `SPEC.md` — Lõi tạo ảnh đa provider, tách nền, tạo video AI đa provider, VieNeu-TTS offline / ElevenLabs / Gemini TTS, lồng tiếng và ghép video FFmpeg

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tạo Ảnh Đa Provider & Tách Nền Cục Bộ (Priority: P1)

Người dùng hoặc các phân hệ studio tạo ảnh từ prompt (kèm ảnh tham chiếu Reference Lock nếu cần) qua **Muse.ai Gateway** (`muse-image`), **Gemini Multimodal Image Generation** (`gemini-2.0-flash-exp-image-generation`), hoặc **Imagen 3** (`imagen-3.0-generate-002`), và tùy chọn tách nền bằng `rembg` / `pymatting`.

**Why this priority**: Là lõi tạo tài nguyên hình ảnh dùng chung cho Product Review, F&B, LumReels và Series.

**Independent Test**: Gọi `POST /v1/images/generations` hoặc `POST /v1/images/edits` (kèm ảnh tham chiếu) và kiểm tra ảnh đầu ra hợp lệ + tùy chọn tách nền PNG trong suốt.

**Acceptance Scenarios**:

1. **Given** đã cấu hình Muse Cookie hoặc Gemini API Key, **When** gửi yêu cầu tạo ảnh kèm tỷ lệ (`16:9` hoặc `9:16`) và ảnh tham chiếu, **Then** hệ thống tạo ảnh qua provider tương ứng và xác thực payload ảnh hợp lệ.
2. **Given** có ảnh đầu vào cần tách nền, **When** gọi module matting (`rembg`/`pymatting`), **Then** hệ thống trả về ảnh PNG đã xóa nền.

---

### User Story 2 - Tạo Video AI Đa Provider (`/v1/videos`) (Priority: P1)

Hệ thống tạo clip video ngắn từ prompt hoặc ảnh keyframe thông qua 3 provider có thể hoán đổi: **Muse.ai Video Gateway** (`muse-video` qua CDP, tự xử lý phê duyệt VM/Hatch), **Google Veo** (`veo-2.0-generate-001` polling theo operation), và **External HTTP Video Provider**.

**Why this priority**: Là lõi chuyển ảnh/prompt thành clip động cho Product Review và F&B.

**Independent Test**: Gọi `POST /v1/videos` và `GET /v1/videos/{task_id}` để nhận về tệp MP4 hợp lệ.

**Acceptance Scenarios**:

1. **Given** ảnh keyframe và prompt chuyển động, **When** gửi yêu cầu tạo video qua Muse hoặc Google Veo, **Then** hệ thống theo dõi tiến trình và tải về tệp MP4 đã được kiểm tra định dạng.
2. **Given** cấu hình External HTTP Video Provider qua biến môi trường, **When** chọn provider `external_http`, **Then** hệ thống gọi đúng endpoint bên thứ ba và trả về MP4.

---

### User Story 3 - Tổng hợp Giọng nói (VieNeu-TTS Offline, ElevenLabs, Gemini TTS) & Lồng tiếng (Priority: P1)

Người dùng tổng hợp giọng nói tiếng Việt offline bằng **VieNeu-TTS v3 Turbo/Nano** (hỗ trợ giọng mẫu Bình, Ly, Ngọc, Tuyên, Vĩnh, Đoan và voice cloning từ file `.wav`), hoặc dùng **ElevenLabs / Gemini TTS / Muse Voice**, và lồng tiếng trực tiếp vào video (`/studio/api/dub-video`).

**Why this priority**: Giọng đọc tiếng Việt offline tự nhiên là điểm mạnh cốt lõi cho mọi pipeline làm video.

**Independent Test**: Gọi `POST /v1/voice/load`, `POST /v1/voice/generate` (chọn giọng mẫu hoặc clone) và kiểm tra file WAV đầu ra.

**Acceptance Scenarios**:

1. **Given** không có kết nối Internet, **When** người dùng chọn VieNeu-TTS và nhập văn bản tiếng Việt, **Then** hệ thống tổng hợp được audio WAV thông qua `onnxruntime` và `sea_g2p`.
2. **Given** người dùng có video gốc và lời thoại mới, **When** gọi `/studio/api/dub-video`, **Then** hệ thống tổng hợp audio và trộn vào video bằng FFmpeg.

---

### User Story 4 - Ghép Đa Cảnh FFmpeg, Đồng Bộ Narration & Xuất Phụ Đề SRT (Priority: P2)

Hệ thống sử dụng `FFmpeg` (`imageio_ffmpeg`) để probe clip, phát hiện khoảng giọng nói (`_detect_speech_bounds`), cắt/đồng bộ thời lượng các video cảnh khớp với audio liên tục, tự động tách lời thoại thành phụ đề `.srt` và xuất MP4 hoàn chỉnh.

**Why this priority**: Đảm bảo video thành phẩm có âm thanh mượt mà, khớp nhịp và có phụ đề sẵn sàng đăng tải.

**Independent Test**: Đưa vào danh sách 2–3 clip MP4 + 1 file audio narration, gọi hàm `merge_videos_with_continuous_narration` và kiểm tra MP4 + SRT đầu ra.

**Acceptance Scenarios**:

1. **Given** nhiều clip cảnh ngắn và một bản thu narration liên tục, **When** chạy merge FFmpeg, **Then** hệ thống xuất 1 file MP4 duy nhất có thời lượng khớp audio và kèm file `.srt` chuẩn timestamp.

### User Story 5 - Thay Đổi Trang Phục (Virtual Try-On) & Thư Viện Media (Priority: P2)

Người dùng tải ảnh nhân vật + ảnh trang phục mẫu để AI ghép trang phục giữ nguyên khuôn mặt/dáng người (**Thay đổi trang phục**), đồng thời quản lý toàn bộ tài nguyên đã tạo trong **Thư viện** (tìm kiếm, lọc, xem lại, chuyển thành video hoặc tải xuống).

**Why this priority**: Xuất hiện trực tiếp trên Sidebar (`Thay đổi trang phục`, `Thư viện`) và thanh công cụ nhanh dưới khung Preview.

**Independent Test**: Gửi ảnh người mẫu + ảnh trang phục qua `/v1/images/edits` (chế độ outfit swap), kiểm tra ảnh kết quả và hiển thị trong danh sách **Thư viện**.

**Acceptance Scenarios**:

1. **Given** người dùng có ảnh nhân vật và ảnh trang phục (hoặc bấm **👕 Thay đồ** từ ảnh đã tạo để nạp sẵn vào ô **#1 Người mẫu**, hoặc chọn từ **Thư viện**), **When** chạy **Thay đổi trang phục** (hỗ trợ đảo `#1 ⇄ #2`, ghi chú thêm, `Tự động khớp tỷ lệ theo ảnh người mẫu`, cấu hình động `GET /studio/api/tryon-options` cho **Số ảnh tạo** `1..4` và **Phông nền** `Giữ theo ảnh gốc` / `Nền đặc Studio` / `Tách nền PNG`), **Then** hệ thống giữ nguyên nhân vật, tạo 1–4 biến thể trang phục kèm tiến trình `%` và lưu vào Thư viện.
2. **Given** đã có ảnh/video được tạo, **When** mở **Thư viện**, **Then** hiển thị danh sách tài nguyên kèm bộ đếm số lượng và hỗ trợ tìm kiếm.

### Edge Cases

- File ảnh/MP4 tải về từ upstream bị lỗi hoặc rỗng: `_validate_media_payload` phải phát hiện và báo lỗi rõ ràng, không lưu file hỏng.
- Google Veo hoặc Muse VM timeout: hệ thống ngắt chờ sau ngưỡng timeout, cập nhật trạng thái task lỗi để người dùng thử lại.
- Chạy VieNeu-TTS hoặc `rembg` đồng thời nhiều request: dùng khóa/hàng đợi (`capture_lock`) tránh tràn RAM.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Hệ thống MUST hỗ trợ tạo ảnh qua **Muse.ai Gateway**, **Gemini Multimodal** (Reference Lock) và **Imagen 3** (`/v1/images/generations`, `/v1/images/edits`).
- **FR-002**: Hệ thống MUST tích hợp tách nền ảnh cục bộ bằng `rembg` / `pymatting`.
- **FR-003**: Hệ thống MUST hỗ trợ tạo video qua **Muse.ai Video Gateway**, **Google Veo (`veo-2.0-generate-001`)** và **External HTTP Video Provider** (`/v1/videos`).
- **FR-004**: Hệ thống MUST tích hợp **VieNeu-TTS v3 Turbo/Nano** (offline + voice cloning), **ElevenLabs**, **Gemini TTS**, **Muse Voice** (`/v1/voice/*`) và lồng tiếng video (`/studio/api/dub-video`).
- **FR-005**: Hệ thống MUST cung cấp engine ghép video FFmpeg hỗ trợ probe, phát hiện khoảng lặng/giọng nói, đồng bộ narration liên tục và tạo phụ đề `.srt`.

- **FR-006**: Hệ thống MUST hỗ trợ **AI nâng cấp prompt**, **Thư viện prompt mẫu** (`GET /studio/api/prompt-templates`), tạo ảnh hàng loạt (**Batch** — mỗi dòng 1 prompt), **Số ảnh/prompt** (`1`, `2`, `4`), **Phông nền** (`Mặc định`, `Tách nền PNG`), tối đa 4 ảnh tham chiếu, bộ **Phong cách nghệ thuật** cấu hình động (`GET /studio/api/styles` kèm `prompt_suffix` tự động ghép vào prompt), **xoay vòng hoặc chọn tài khoản cụ thể**, hiển thị **tiến trình % trực tiếp**, **4 ô thumbnail dạng hàng đợi** (tạo mới / **Biến thể** sẽ thêm card mới ở đầu dải thumbnail và đẩy ảnh cũ sang phải mà không ghi đè), **3 nút nhanh trên thumbnail** (`Thay đồ`, `Biến thể`, `Tạo video`), **Thay đổi trang phục (Virtual Try-On)**, và bảng **Lịch sử** + **Thư viện (Media Library)** có thể click xem lại.

### Key Entities

- **MediaAsset**: `asset_id`, `type` (`image`/`video`/`audio`/`srt`), `file_path`, `duration_s`, `resolution`, `provider`.
- **VoiceProfile**: `voice_id`, `name`, `engine` (`vieneu`/`elevenlabs`/`gemini`/`muse`), `region`, `sample_wav_path`, `sample_text`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: VieNeu-TTS tổng hợp được câu thoại tiếng Việt ngắn hoàn toàn offline trong dưới 5 giây trên CPU phổ thông.
- **SC-002**: 100% file ảnh/video trả về từ các provider đều qua bước kiểm tra tính hợp lệ trước khi lưu vào thư mục media.
- **SC-003**: Video ghép bằng FFmpeg có âm thanh và phụ đề `.srt` đồng bộ, không bị lệch tiếng/hình.

## Assumptions

- Đã hoàn thành Feature `001-studio-shell-and-accounts`.
- Máy khách có sẵn `ffmpeg` (qua `imageio_ffmpeg` hoặc PATH) và model ONNX cho VieNeu-TTS.
