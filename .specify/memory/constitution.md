<!--
Sync Impact Report
- Version change: template/1.0.0 (draft) -> 1.0.0 (Ratified)
- Modified principles:
  - [PRINCIPLE_1_NAME] -> I. Specification & Design-First
  - [PRINCIPLE_2_NAME] -> II. Eye-Comfort Light UI Standard
  - [PRINCIPLE_3_NAME] -> III. Modular Backend & Local-First Media Processing
  - [PRINCIPLE_4_NAME] -> IV. Resumable Pipelines & Fault Tolerance
  - [PRINCIPLE_5_NAME] -> V. Observability & Clear Error Feedback
- Added sections:
  - Technology & Environment Constraints
  - Development Workflow
- Removed sections: None
- Follow-up TODOs: None
-->
# TK Studio Constitution

## Core Principles

### I. Specification & Design-First
Mọi tính năng, endpoint và màn hình mới MUST bám sát đặc tả trong [SPEC.md](file:///d:/tool_alltype/SPEC.md) và hệ thống thiết kế trong [design.md](file:///d:/tool_alltype/design.md) trước khi viết mã nguồn. Không triển khai tính năng nằm ngoài phạm vi SPEC đã duyệt (bao gồm việc loại bỏ luồng key kích hoạt bản quyền).

### II. Eye-Comfort Light UI Standard
Toàn bộ giao diện (Desktop Launcher `customtkinter` và Web Studio UI) MUST tuân thủ bảng màu Light Mode dịu mắt đã quy định trong [design.md](file:///d:/tool_alltype/design.md) (`--bg-canvas: #F6F8FB`, `--bg-sidebar: #EFF3F8`, `--bg-surface: #FFFFFF`, `--primary: #2563EB`, `--accent-creative: #0D9488`), bộ font hỗ trợ tiếng Việt (`Be Vietnam Pro`, `Quicksand`, `JetBrains Mono`) và bố cục 3 vùng nhất quán.

### III. Modular Backend & Local-First Media Processing
Backend MUST tổ chức theo kiến trúc module hóa (`FastAPI` + `Uvicorn`), tách biệt rõ lớp API routes (`/studio/api/*`, `/v1/*`), drivers (`BrowserDriver` CDP / `HTTPDriver`), services (Gemini, LumReels, VieNeu-TTS, Account Pool) và lõi xử lý media cục bộ (`FFmpeg`, `rembg`/`pymatting`, `onnxruntime`). Các tác vụ tạo ảnh và tạo video MUST hỗ trợ đa nhà cung cấp (Muse.ai Gateway, Gemini/Imagen 3, Google Veo, External HTTP, và HyperFrames + FFmpeg).

### IV. Resumable Pipelines & Fault Tolerance
Mọi quy trình tạo ảnh/video nhiều bước (Product Review, F&B 10 bước, LumReels) MUST lưu trạng thái bền vững (SQLite/JSON) theo từng cảnh hoặc từng bước, cho phép khôi phục (`resume`), hủy tác vụ (`cancel`) hoặc chạy lại từng thành phần độc lập mà không làm mất kết quả các bước đã hoàn thành.

### V. Observability & Clear Error Feedback
Mọi tác vụ nền (`tasks`), trạng thái driver/proxy/quota và lỗi từ upstream MUST được ghi log có cấu trúc và phản hồi rõ ràng lên UI thông qua các semantic badge chuẩn (`--success`, `--warning`, `--danger`), giúp người dùng nhận biết nguyên nhân mà không bị treo giao diện.

## Technology & Environment Constraints

- **Nền tảng mục tiêu**: Windows 64-bit (`x86_64`), Python 3.13.
- **Backend & Storage**: FastAPI, Uvicorn, Pydantic, SQLite / `aiosqlite`.
- **Desktop & Browser Automation**: `customtkinter` (Launcher), `nodriver` / Chrome DevTools Protocol (CDP), `curl_cffi` / `httpx`.
- **AI & Media**: `vieneu` / `onnxruntime` / `sea_g2p` (TTS tiếng Việt offline), `rembg` / `pymatting`, `imageio_ffmpeg` (FFmpeg), Google Gemini / Imagen 3 / Veo APIs, ElevenLabs TTS.

## Development Workflow

1. **Specify & Design**: Chốt yêu cầu chức năng trong `SPEC.md` và giao diện Light Mode trong `design.md`.
2. **Plan**: Lập kế hoạch kỹ thuật (`plan.md`), thiết kế dữ liệu (`data-model.md`) và API contracts (`contracts/`).
3. **Tasks**: Chia nhỏ công việc thành `tasks.md` theo từng phase có thể kiểm thử độc lập.
4. **Implement & Verify**: Triển khai mã nguồn, kiểm tra API/UI theo acceptance scenarios và đối chiếu bảng màu/layout của `design.md`.

## Governance

- Constitution này là chuẩn mực cao nhất cho mọi kế hoạch (`plan.md`), danh sách công việc (`tasks.md`) và mã nguồn của dự án **TK Studio**.
- Mọi sửa đổi nguyên tắc hoặc ràng buộc kỹ thuật MUST cập nhật tài liệu này theo quy tắc semantic versioning (`MAJOR.MINOR.PATCH`), kèm lý do thay đổi và kiểm tra đồng bộ với `SPEC.md` và `design.md`.
- Mọi PR/phase triển khai đều MUST vượt qua Constitution Check trước khi code và trước khi nghiệm thu.

**Version**: 1.0.0 | **Ratified**: 2026-12-16 | **Last Amended**: 2026-12-16
