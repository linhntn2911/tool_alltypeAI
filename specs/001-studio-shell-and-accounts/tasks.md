---

description: "Task list for Feature 001 - Studio Launcher, Light UI Shell & Account/Proxy Gateway"
---

# Tasks: Studio Launcher, Light UI Shell & Account/Proxy Gateway

**Input**: Design documents from `/specs/001-studio-shell-and-accounts/`  
**Prerequisites**: `plan.md` (required), `spec.md` (required), `research.md`, `data-model.md`, `contracts/openapi-001.yaml`, `design.md`

**Tests**: Bao gồm các unit/integration tests thiết yếu trong `tests/` để xác minh độc lập từng User Story.

**Organization**: Các task được chia theo Phase và User Story (US1, US2, US3) để có thể triển khai và kiểm thử độc lập theo từng mốc MVP.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Có thể chạy song song (khác file, không phụ thuộc nhau)
- **[Story]**: User Story tương ứng (`[US1]`, `[US2]`, `[US3]`)
- Mọi task đều ghi rõ đường dẫn tệp cụ thể.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Khởi tạo cấu trúc dự án Python `run_studio/` + `muse2api/` + `tests/` và cấu hình phụ thuộc.

- [x] T001 Create repository directory skeleton (`run_studio/`, `muse2api/`, `muse2api/accounts/`, `muse2api/drivers/`, `muse2api/services/`, `muse2api/api/routes/`, `muse2api/web/`, `tests/unit/`, `tests/integration/`) per `specs/001-studio-shell-and-accounts/plan.md`
- [x] T002 Create `pyproject.toml` and `requirements.txt` with Python 3.13 dependencies (`fastapi`, `uvicorn`, `aiosqlite`, `pydantic`, `pydantic-settings`, `customtkinter`, `nodriver`, `curl_cffi`, `httpx`, `pytest`)
- [x] T003 [P] Create package `__init__.py` markers in `run_studio/__init__.py`, `muse2api/__init__.py`, `muse2api/accounts/__init__.py`, `muse2api/drivers/__init__.py`, `muse2api/drivers/browser/__init__.py`, `muse2api/drivers/http/__init__.py`, `muse2api/services/__init__.py`, `muse2api/api/__init__.py`, `muse2api/api/routes/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Hạ tầng lõi bắt buộc phải hoàn thành trước khi triển khai các User Story.

**⚠️ CRITICAL**: Không bắt đầu US1, US2, US3 khi Phase 2 chưa xong.

- [x] T004 Implement runtime settings and local data directory paths in `muse2api/config.py` (data dir, SQLite path `data/tk_studio.db`, `data/settings.json`, masked secret helpers)
- [x] T005 Implement async SQLite initialization and schema for `accounts` (`Account.status`, `Account.enabled`), `tasks` (`BackgroundTask.status`, `BackgroundTask.progress`), and `request_logs` (`RequestLog.status_code`) per `specs/001-studio-shell-and-accounts/data-model.md` in `muse2api/db.py`
- [x] T006 [P] Define Pydantic request/response schemas for health, bootstrap, accounts, proxy, gemini, tasks, and OpenAI chat/responses in `muse2api/api/schemas.py` per `specs/001-studio-shell-and-accounts/contracts/openapi-001.yaml`
- [x] T007 [P] Implement background task queue (`TaskManager`: create, update `BackgroundTask.progress`, `BackgroundTask.status` transitions, cancel) in `muse2api/services/tasks.py`
- [x] T008 [P] Implement structured request logging service (`RequestLogService` persisting `RequestLog.endpoint`, `RequestLog.status_code`, `RequestLog.latency_ms`) in `muse2api/services/request_log.py`
- [x] T009 Implement FastAPI app factory, CORS, static file mounting (`/web`), and router registration in `muse2api/app.py`
- [x] T010 [P] Implement `/healthz` endpoint in `muse2api/api/routes/health.py`

**Checkpoint**: Foundation ready — backend có thể khởi động FastAPI + SQLite và phục vụ `/healthz`.

---

## Phase 3: User Story 1 - Khởi chạy Desktop Launcher & Web Studio Light UI (Priority: P1) 🎯 MVP

**Goal**: Người dùng mở app qua Desktop Launcher (`customtkinter` Light Theme), backend tự chạy và mở giao diện Web Studio 3 vùng theo đúng bảng màu dịu mắt trong `design.md`.

**Independent Test**: Chạy `python -m run_studio` hoặc `uvicorn muse2api.app:create_app --factory`, kiểm tra `/healthz`, `/studio/api/bootstrap`, và mở `/studio` hiển thị đúng Light Mode (`#F6F8FB`, `#EFF3F8`, `#FFFFFF`, `#2563EB`, `#0D9488`).

### Tests for User Story 1

- [x] T011 [P] [US1] Add integration test for `/healthz`, `/studio`, and `/studio/api/bootstrap` in `tests/integration/test_studio_api.py`

### Implementation for User Story 1

- [x] T012 [P] [US1] Create Light Mode CSS design tokens (`--bg-canvas: #F6F8FB`, `--bg-sidebar: #EFF3F8`, `--bg-surface: #FFFFFF`, `--primary: #2563EB`, `--accent-creative: #0D9488`, semantic badges, `Be Vietnam Pro` / `Quicksand` / `JetBrains Mono`) in `muse2api/web/css/theme.css` per `design.md`
- [x] T013 [P] [US1] Build 3-column Web Studio HTML shell (Top Bar 56px, Sidebar 240px, Main Workspace, Right Panel 340px, Overview 4 status cards) in `muse2api/web/studio.html` per `design.md`
- [x] T014 [US1] Implement client-side state, sidebar navigation, bootstrap hydration, and task queue drawer polling in `muse2api/web/js/studio.js` (depends on T012, T013)
- [x] T015 [US1] Implement `/studio` HTML route and `/studio/api/bootstrap` endpoint in `muse2api/api/routes/studio.py`
- [x] T016 [US1] Implement CustomTkinter Light Theme Desktop Launcher (`520x380`, `#F6F8FB` background, embedded Uvicorn thread, "Mở Studio trên Trình duyệt" & "Mở Thư mục Media" buttons) in `run_studio/launcher.py`, `run_studio/__main__.py`, and verify `run.bat` double-click launch

**Checkpoint**: User Story 1 hoạt động độc lập (MVP có thể khởi chạy và hiển thị Web Studio Light UI).

---

## Phase 4: User Story 2 - Quản lý Account Pool, Cookie Extension & Proxy (Priority: P1)

**Goal**: Người dùng quản lý nhiều tài khoản `muse.ai` (thêm/xóa/bật-tắt/check/quota/reset/keepalive), import cookie 1-click qua Chrome Extension, cấu hình & test Proxy và Gemini API Key.

**Independent Test**: Thêm tài khoản qua `/studio/api/accounts`, tải `/admin/extension.zip`, gọi `/studio/api/cookie-connect`, test `/studio/api/proxy/test` và `/studio/api/gemini/test`.

### Tests for User Story 2

- [x] T017 [P] [US2] Add unit tests for `AccountPool` rotation, `Account.status` transitions (`active`/`cooldown`/`expired`/`disabled` per `data-model.md`), and quota tracking in `tests/unit/test_account_pool.py`
- [x] T018 [P] [US2] Add unit tests for `ProxyService` and `GeminiService` secret masking in `tests/unit/test_proxy_and_config.py`

### Implementation for User Story 2

- [x] T019 [P] [US2] Define `Account` domain model and status enum (`Account.status`, `Account.enabled`, `Account.quota_remaining` per `data-model.md`) in `muse2api/accounts/model.py`
- [x] T020 [US2] Implement `AccountStore` (SQLite CRUD) in `muse2api/accounts/store.py` (depends on T005, T019)
- [x] T021 [US2] Implement `AccountPool` (selection, rotation, cooldown/reset, quota update) and `KeepaliveService` in `muse2api/accounts/pool.py` and `muse2api/accounts/keepalive.py` (depends on T020)
- [x] T022 [P] [US2] Implement `ProxyService` (save `settings.json` proxy config, mask password, HTTP/SOCKS5 latency test) in `muse2api/services/proxy.py`
- [x] T023 [P] [US2] Implement `GeminiService` (save/mask API key, verify connection via `verify_connection`) in `muse2api/services/gemini.py`
- [x] T024 [P] [US2] Create Chrome Extension Manifest V3 (`manifest.json`, `popup.html`, `popup.js` posting cookies to `/studio/api/cookie-connect`) in `muse2api/web/extension/`
- [x] T025 [US2] Implement `/studio/api/accounts*`, `/studio/api/cookie-connect`, `/studio/api/proxy/*`, and `/studio/api/gemini/*` endpoints in `muse2api/api/routes/studio.py`
- [x] T026 [US2] Implement `/admin/extension.zip` (dynamic ZIP packaging of `muse2api/web/extension/`) and `/admin/tasks/{task_id}/cancel` in `muse2api/api/routes/admin.py`
- [x] T027 [US2] Wire Account Pool table, Proxy config/test form, Gemini API key form, and Extension download button in `muse2api/web/studio.html` and `muse2api/web/js/studio.js`

**Checkpoint**: User Stories 1 và 2 hoạt động đầy đủ; người dùng có thể nạp/kiểm tra tài khoản, proxy và Gemini key trên Light UI.

---

## Phase 5: User Story 3 - Browser/HTTP Driver & OpenAI-Compatible Chat Gateway (Priority: P2)

**Goal**: Hệ thống điều phối chat/completion (`/v1/chat/completions`, `/v1/responses`, `/v1/models`) qua `BrowserDriver` (`nodriver`/CDP với isolated `BrowserContext` per account) hoặc `HTTPDriver`, kèm `MockDriver` cho kiểm thử.

**Independent Test**: Gửi `POST /v1/chat/completions` và `GET /v1/models` với `MockDriver` (hoặc tài khoản thật), kiểm tra response chuẩn OpenAI và bản ghi trong `request_logs`.

### Tests for User Story 3

- [x] T028 [P] [US3] Add integration tests for `/v1/models`, `/v1/chat/completions`, `/v1/responses`, and `/studio/api/driver` using `MockDriver` in `tests/integration/test_chat_gateway.py`

### Implementation for User Story 3

- [x] T029 [P] [US3] Define abstract `BaseDriver` interface (`startup`, `shutdown`, `health`, `chat_complete`) in `muse2api/drivers/base.py`
- [x] T030 [P] [US3] Implement `MockDriver` for deterministic offline testing in `muse2api/drivers/mock.py`
- [x] T031 [P] [US3] Implement `HTTPDriver` (`curl_cffi`/`httpx` with proxy support) in `muse2api/drivers/http/driver.py`
- [x] T032 [US3] Implement `BrowserDriver` (`nodriver`/CDP Chromium manager with isolated `BrowserContext` per account and DOM helpers) in `muse2api/drivers/browser/dom.py` and `muse2api/drivers/browser/driver.py`
- [x] T033 [US3] Implement `/studio/api/driver` status endpoint in `muse2api/api/routes/studio.py`
- [x] T034 [P] [US3] Implement `/v1/models` endpoint in `muse2api/api/routes/models.py`
- [x] T035 [US3] Implement `/v1/chat/completions` and `/v1/responses` endpoints integrating `AccountPool`, `BaseDriver`, and `RequestLogService` in `muse2api/api/routes/chat.py` and `muse2api/api/routes/responses.py`

**Checkpoint**: Toàn bộ 3 User Stories của Feature 001 hoạt động và kiểm thử độc lập thành công.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Rà soát chất lượng, bảo mật thông tin nhạy cảm và xác nhận quickstart.

- [x] T036 [P] Verify all API responses mask cookies, proxy passwords, and Gemini API keys in `muse2api/api/routes/studio.py`
- [x] T037 [P] Verify Light UI contrast, semantic badges (`--success`, `--warning`, `--danger`), and error messages across all panels in `muse2api/web/css/theme.css` and `muse2api/web/js/studio.js`
- [x] T038 Run full `pytest tests/ -v` suite and validate `specs/001-studio-shell-and-accounts/quickstart.md` end-to-end

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Bắt đầu ngay.
- **Phase 2 (Foundational)**: Phụ thuộc Phase 1 — **CHẶN** toàn bộ Phase 3, 4, 5.
- **Phase 3 (US1 - P1 MVP)**: Phụ thuộc Phase 2.
- **Phase 4 (US2 - P1)**: Phụ thuộc Phase 2; tích hợp UI vào `studio.html`/`studio.js` sau US1.
- **Phase 5 (US3 - P2)**: Phụ thuộc Phase 2 và `AccountPool` từ US2 (`T021`).
- **Phase 6 (Polish)**: Phụ thuộc Phase 3, 4, 5.

### Parallel Opportunities

- **Phase 2**: `T006`, `T007`, `T008`, `T010` có thể làm song song sau `T004`–`T005`.
- **Phase 3**: `T011`, `T012`, `T013` có thể làm song song.
- **Phase 4**: `T017`, `T018`, `T019`, `T022`, `T023`, `T024` có thể làm song song.
- **Phase 5**: `T028`, `T029`, `T030`, `T031`, `T034` có thể làm song song.

---

## Parallel Example: User Story 1

```text
# Chạy song song UI tokens, HTML shell và integration test cho US1:
T011: tests/integration/test_studio_api.py
T012: muse2api/web/css/theme.css
T013: muse2api/web/studio.html
```

---

## Implementation Strategy

### MVP First (User Story 1 + User Story 2)
1. Hoàn thành **Phase 1 (Setup)** + **Phase 2 (Foundational)**.
2. Hoàn thành **Phase 3 (US1)** → kiểm tra mở Desktop Launcher + Web Studio Light UI thành công.
3. Hoàn thành **Phase 4 (US2)** → kiểm tra nạp Cookie/Extension, Proxy, Gemini Key thành công.
4. Hoàn thành **Phase 5 (US3)** → kiểm tra Driver CDP/HTTP và `/v1/chat/completions`.
5. Hoàn thành **Phase 6 (Polish)** → chạy toàn bộ `pytest` và chuyển `.specify/feature.json` sang Feature `002-image-video-core-and-tts`.
