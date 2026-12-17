# Design System & UI Specification: TK Studio

**Related Spec**: [SPEC.md](file:///d:/tool_alltype/SPEC.md)  
**Theme Mode**: Light Mode — Ice-Slate & Deep Navy Headers (Sáng, dịu mắt, header card xanh navy đậm `#0B1E36` tạo độ tương phản sắc nét)  
**Created**: 2026-12-16

---

## 1. Triết lý Thiết kế (Design Principles)

1. **Dịu mắt khi làm việc lâu (Eye-Comfort Light Theme)**: Tránh dùng nền trắng gắt `#FFFFFF` toàn màn hình. Sử dụng nền tổng thể trắng xám dịu (`#F6F8FB`) kết hợp thẻ nội dung trắng (`#FFFFFF`) và viền mảnh (`#E2E8F0`) để phân tách lớp tự nhiên.
2. **Rõ ràng theo quy trình (Pipeline-First Clarity)**: Mọi workflow nhiều bước (Product Review, F&B 10 bước, LumReels) đều hiển thị thanh tiến trình trực quan, trạng thái từng cảnh (`pending`, `running`, `done`, `error`) và nút khôi phục (`Resume`) ngay tại chỗ.
3. **Tối ưu tiếng Việt**: Sử dụng bộ font hỗ trợ đầy đủ dấu tiếng Việt (`Be Vietnam Pro`, `Inter`), số liệu/mã dùng font monospace (`JetBrains Mono`).
4. **Phân tầng thông tin gọn gàng**: Tách biệt rõ thanh điều hướng trái (Workflow), vùng thao tác chính ở giữa (Canvas/Scene Grid) và bảng thông số/preview bên phải (Inspector & Render Queue).

---

## 2. Bảng Màu Sáng Dễ Nhìn (Light Color Palette)

### 2.1. Màu Nền & Bề Mặt (Surfaces & Backgrounds)

| Token | Hex | Vai trò sử dụng |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F1F5F9` | Nền chính toàn ứng dụng (xám băng dịu mắt) |
| `--bg-sidebar` | `#FFFFFF` | Nền thanh điều hướng trái, viền phải `#E2E8F0` |
| `--bg-surface` | `#FFFFFF` | Nền Card, Modal, Input |
| `--bg-surface-hover` | `#F8FAFC` | Nền khi hover vào hàng, nút phụ, item menu |
| `--bg-surface-active` | `#0B1E36` | Nền item Sidebar / nút tỷ lệ khung hình đang được chọn (Xanh Navy đậm, chữ trắng) |
| `--bg-card-header` | `#0B1E36` | Thanh tiêu đề trên cùng của các Card chức năng (`Prompt`, `Cấu hình`, `Kết quả & tiến trình`, `Lịch sử`) |
| `--bg-preview-stage` | `#FFFFFF` | Nền khu vực xem trước ảnh / khung video 9:16 & 16:9 |

### 2.2. Màu Chữ (Typography Colors)

| Token | Hex | Vai trò sử dụng |
| :--- | :--- | :--- |
| `--text-primary` | `#0F172A` | Tiêu đề chính, nội dung quan trọng (tương phản cao, dễ đọc) |
| `--text-secondary` | `#475569` | Mô tả, nhãn phụ, nội dung bảng |
| `--text-muted` | `#64748B` | Placeholder, timestamp, chú thích nhỏ |
| `--text-on-primary` | `#FFFFFF` | Chữ trên nền nút Primary |

### 2.3. Màu Thương Hiệu & Nhấn (Brand & Accent)

| Token | Hex | Vai trò sử dụng |
| :--- | :--- | :--- |
| `--primary` | `#0B1E36` | Màu nhấn chính (Active Sidebar pill, Card Header, Aspect Ratio active, nút chính) |
| `--primary-hover` | `#162E4D` | Trạng thái hover của nút/header Navy |
| `--primary-soft` | `#E2E8F0` | Nền badge nhẹ |
| `--accent-creative` | `#0D9488` | Điểm nhấn Teal cho badge provider (`Muse Image`, `Khung 9:16`, TTS) |
| `--accent-creative-soft` | `#CCFBF1` | Nền badge cho TTS / Provider |

### 2.4. Màu Trạng Thái & Viền (Semantic & Borders)

| Token | Hex | Vai trò sử dụng |
| :--- | :--- | :--- |
| `--border-subtle` | `#E2E8F0` | Viền card, đường chia panel |
| `--border-strong` | `#CBD5E1` | Viền input, nút secondary |
| `--success` | `#15803D` | Trạng thái hoàn thành, kết nối OK, MP4 hợp lệ |
| `--success-bg` | `#DCFCE7` | Nền badge Success |
| `--warning` | `#B45309` | Cảnh báo quota thấp, proxy chậm, cần kiểm tra cookie |
| `--warning-bg` | `#FEF3C7` | Nền badge Warning |
| `--danger` | `#B91C1C` | Lỗi render, mất kết nối driver, nút Hủy/Xóa |
| `--danger-bg` | `#FEE2E2` | Nền badge Error |

### 2.5. CSS Variables Mẫu (`:root`)

```css
:root {
  --bg-canvas: #F6F8FB;
  --bg-sidebar: #EFF3F8;
  --bg-surface: #FFFFFF;
  --bg-surface-hover: #F1F5F9;
  --bg-surface-active: #E8F0FE;
  --bg-preview-stage: #EEF2F6;

  --text-primary: #0F172A;
  --text-secondary: #475569;
  --text-muted: #64748B;
  --text-on-primary: #FFFFFF;

  --primary: #2563EB;
  --primary-hover: #1D4ED8;
  --primary-soft: #DBEAFE;
  --accent-creative: #0D9488;
  --accent-creative-soft: #CCFBF1;

  --border-subtle: #E2E8F0;
  --border-strong: #CBD5E1;

  --success: #15803D;
  --success-bg: #DCFCE7;
  --warning: #B45309;
  --warning-bg: #FEF3C7;
  --danger: #B91C1C;
  --danger-bg: #FEE2E2;

  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --shadow-card: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-modal: 0 10px 25px rgba(15, 23, 42, 0.10);
}
```

---

## 3. Typography & Spacing

- **Font chính**: `'Be Vietnam Pro', 'Segoe UI', system-ui, sans-serif`
- **Font phụ (Preset/Thẻ sáng tạo)**: `'Quicksand', 'Be Vietnam Pro', sans-serif`
- **Font kỹ thuật (Log, API Key, SRT timestamp, Port)**: `'JetBrains Mono', Consolas, monospace`
- **Thang kích thước chữ**:
  - `H1` (Tiêu đề trang): `22px` / Bold (`700`) / Line-height `1.3`
  - `H2` (Tiêu đề phân hệ / Card lớn): `17px` / SemiBold (`600`)
  - `H3` (Tiêu đề Scene / Nhóm thiết lập): `15px` / SemiBold (`600`)
  - `Body` (Văn bản chính, kịch bản): `14px` / Regular (`400`) / Line-height `1.55`
  - `Caption / Badge`: `12px` / Medium (`500`)
- **Khoảng cách chuẩn**: Bội số `4px` (`8px`, `12px`, `16px`, `24px`). Padding trong Card tối thiểu `16px`–`20px` để giao diện thoáng, không bị bí.

---

## 4. Kiến trúc Bố cục (Layout Architecture)

### 4.1. Desktop Launcher (`run_studio` — CustomTkinter)
- Cửa sổ gọn (`520 x 380 px`), nền `#F6F8FB`, thẻ trung tâm `#FFFFFF` bo góc `12px`.
- Hiển thị:
  - Logo **TK Studio** + trạng thái Local Server (`http://127.0.0.1:<port>`, badge xanh `Running`).
  - Nút chính `#2563EB`: **Mở Studio trên Trình duyệt** (`/studio`).
  - Nút phụ viền `#CBD5E1`: **Mở Thư mục Media**, **Kiểm tra FFmpeg / VieNeu-TTS**.

### 4.2. Web Studio App Shell (`/studio`)
Bố cục 4 vùng chuẩn theo giao diện mẫu (trên desktop `min-width: 1280px`, không có banner key bản quyền):

```text
+------------------+-------------------------------------------------------------------+
| Sidebar (230px)  | Top Bar (54px): [TK Studio]          [Tìm kiếm...] [Grid] [TK 1/1]|
|                  +-----------------------+-------------------------+-----------------+
| [TK Studio]      | Col 1: Controls (310) | Col 2: Preview (Fluid)  | Col 3: History  |
|                  |                       |                         | (250px)         |
| SÁNG TẠO         | +-------------------+ | +---------------------+ | +-------------+ |
| - Tạo hình ảnh * | | Prompt * [AI nâng] | | | Kết quả & tiến trình| | | Lịch sử     | |
| - Thay trang phục| | [Textarea]        | | +---------------------+ | +-------------+ |
| - Tạo video      | | [Negative]        | | |                     | | | [Thumb] ... | |
| - Video AI Studio| | [Ảnh tham chiếu]  | | |   Vùng Preview      | | | [Thumb] ... | |
| - Review Aff...  | +-------------------+ | |   + Floating Tools  | | | [Thumb] ... | |
| - Video Drama    |                       | +---------------------+ | | [Thumb] ... | |
| - Hài Thú/Roblox | +-------------------+ | +----+ +----+ +----+ +----+ +-------------+ |
| - Truyện / Voice | | Cấu hình tạo ảnh  | | | T1 | | T2 | | T3 | | T4 |                 |
|                  | | Phong cách / Nguồn| | +----+ +----+ +----+ +----+                 |
| QUẢN LÝ & TK     | | Tỷ lệ: 1:1 16:9   |                                                 |
| - Thư viện       | |        9:16* 4:3  |                                                 |
| - Tài khoản      | +-------------------+                                                 |
| - Kết nối Muse   |                                                                       |
| - Settings       |                                                                       |
| [Pool Card]      |                                                                       |
+------------------+-----------------------------------------------------------------------+
```

---

## 5. Thiết kế Chi tiết theo Phân hệ

### 5.1. Tổng quan & Kết nối nhanh (`/studio` Home)
- **4 Card trạng thái trên cùng**:
  1. **Muse Account Pool**: Số tài khoản hoạt động / tổng số, nút `Import Cookie` / `Tải Extension`.
  2. **Gemini & Veo API**: Trạng thái API Key (`Active` / `Chưa cấu hình`), nút `Test`.
  3. **Local Voice (VieNeu-TTS)**: Trạng thái model ONNX offline (`Ready`).
  4. **Media Toolchain**: Trạng thái `FFmpeg`, `Chrome/CDP`, `Proxy`.

### 5.2. Product Review Studio (`/product-review`)
- **Bố cục 2 cột trong Main Workspace**:
  - **Trái**: Upload ảnh sản phẩm (kéo-thả, nền `#EEF2F6` viền nét đứt `#CBD5E1`), chọn ngành hàng & phong cách, nút **Phân tích ảnh** & **Sinh kịch bản**.
  - **Phải**: Danh sách phân cảnh dạng Card ngang — mỗi Card gồm: Ảnh tham chiếu / Ảnh AI tạo, Lời thoại (chỉnh sửa trực tiếp + nút *Viết lại thoại*), nút tạo clip và trạng thái.
- **Thanh hành động dưới cùng (Sticky Footer)**: Chọn giọng đọc + nhạc nền + **Ghép Video Hoàn Chỉnh** (`/studio/api/product/merge-videos`).

### 5.3. F&B 10-Step Video Ad Pipeline (`/studio/api/fnb/*`)
- **Stepper ngang 10 bước** ở đầu trang với 4 trạng thái màu:
  - Đã xong: nền `#DCFCE7`, chữ `#15803D`.
  - Đang chạy: nền `#DBEAFE`, chữ `#2563EB`, có spinner nhỏ.
  - Chưa chạy: nền `#F1F5F9`, chữ `#64748B`.
  - Lỗi: nền `#FEE2E2`, chữ `#B91C1C` kèm nút **Thử lại bước này** / **Resume**.
- **Scene Card**: Cho phép chạy lại độc lập từng thành phần (`Tạo lại Ảnh`, `Tạo lại Audio`, `Tạo lại Video`) mà không ảnh hưởng các cảnh khác.

### 5.4. LumReels Video Studio (`/studio/api/lumreels/*`)
- **Preset Style Gallery**: Lưới thẻ chọn phong cách (`Bản đồ sử Việt`, `Hồ sơ mật`, `Hoạt hình Chibi`, `Kodai Doodle`, `Minimal 2D`, `Pill Story`, `Quân sự 2D`, `Sử giấy`, `What If Canvas`), mỗi thẻ có ảnh preview nhỏ trên nền `#EEF2F6`.
- **Stage Preview (Right Panel)**: Khung xem trước tỷ lệ `9:16` hoặc `16:9` đặt trên nền `#EEF2F6` để nổi bật khung hình, kèm thanh tiến độ 4 bước render cục bộ (**HTML5 Scene → FFmpeg Frame → TTS/SFX → MP4**).

### 5.5. Voice, TTS & Lồng tiếng (`/v1/voice/*`, `/studio/api/dub-video`)
- **Bộ chọn Engine dạng Segmented Control**: `VieNeu-TTS (Offline)` | `Gemini TTS` | `ElevenLabs` | `Muse Voice`.
- **Danh sách giọng mẫu**: Thẻ giọng đọc kèm tag vùng miền (`Nam Bắc`, `Nữ Bắc`, `Nam Nam`, `Nữ Nam`) và nút **Nghe thử** ngay trên thẻ.
- **Voice Cloning**: Vùng upload file `.wav` mẫu + nhập văn bản mẫu ngắn.
- **Video Dubbing**: Player so sánh âm thanh gốc / âm thanh mới và thanh tiến độ ghép FFmpeg.

### 5.6. Account Pool & Proxy Manager (`/studio/api/accounts*`, `/studio/api/proxy/*`)
- **Bảng dữ liệu nền `#FFFFFF`**, hàng xen kẽ hover `#F1F5F9`, cột rõ ràng:
  - Tên/Email tài khoản | Trạng thái (`Active` / `Cooldown` / `Expired`) | Quota | Keepalive | Hành động (`Check`, `Reset`, `Bật/Tắt`).
- **Cấu hình Proxy**: Form nhập `HTTP/SOCKS5` + nút **Kiểm tra kết nối** trả về độ trễ (ms) bằng badge màu.

---

## 6. Quy chuẩn Thành phần UI (Component Guidelines)

- **Buttons**:
  - `Primary`: nền `#2563EB`, chữ `#FFFFFF`, bo góc `8px`, chiều cao `38px`.
  - `Secondary`: nền `#FFFFFF`, viền `1px solid #CBD5E1`, chữ `#0F172A`.
  - `Ghost`: nền trong suốt, hover `#F1F5F9`, chữ `#475569`.
  - `Danger`: nền `#FEE2E2`, chữ `#B91C1C` (chỉ dùng cho Hủy tác vụ / Xóa).
- **Inputs & Textareas**:
  - Nền `#FFFFFF`, viền `1px solid #CBD5E1`, khi focus đổi viền thành `#2563EB` kèm ring nhẹ `0 0 0 3px rgba(37, 99, 235, 0.15)`.
- **Cards**:
  - Nền `#FFFFFF`, viền `1px solid #E2E8F0`, bo góc `12px`, `--shadow-card`.
- **Toasts & Alerts**:
  - Hiển thị góc dưới bên phải, dùng cặp màu nền nhạt + chữ đậm (`--success-bg`/`--success`, `--warning-bg`/`--warning`, `--danger-bg`/`--danger`) để dễ đọc mà không gắt.
