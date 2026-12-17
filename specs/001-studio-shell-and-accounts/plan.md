# Implementation Plan: Studio Launcher, Light UI Shell & Account/Proxy Gateway

**Branch**: `001-studio-shell-and-accounts` | **Date**: 2026-12-16 | **Spec**: [spec.md](./spec.md)  
**Design**: [design.md](../../design.md)

## Summary

Xây dựng nền tảng cốt lõi cho **TK Studio**: Desktop Launcher (`run_studio` bằng `customtkinter` Light Theme), Local Backend Server (`FastAPI` + `Uvicorn`), giao diện **Web Studio Light UI** 3 vùng tuân thủ nghiêm ngặt bảng màu dịu mắt trong [design.md](../../design.md), hệ thống quản lý Account Pool (`muse.ai` cookie + Chrome Extension `/admin/extension.zip`), Proxy, Gemini API config, Browser/HTTP Drivers (`nodriver`/CDP + `curl_cffi`/`httpx`), hàng đợi tác vụ nền (`tasks`) và OpenAI-compatible Chat Gateway (`/v1/chat/completions`, `/v1/responses`, `/v1/models`).

## Technical Context

**Language/Version**: Python 3.13  
**Primary Dependencies**: FastAPI, Uvicorn, Pydantic v2, `aiosqlite`, `customtkinter`, `nodriver`, `curl_cffi`, `httpx`  
**Storage**: SQLite (`data/tk_studio.db` via `aiosqlite`) + local JSON settings (`data/settings.json`)  
**Testing**: `pytest`, `httpx` (`TestClient` / `AsyncClient`)  
**Target Platform**: Windows 64-bit (`x86_64`)  
**Project Type**: Desktop Launcher + Local Web Application / API Gateway  
**Performance Goals**: Local server phản hồi `/healthz` và mở `/studio` trong < 5s (dev); UI không bị block khi driver/upstream đang chạy  
**Constraints**: Không có luồng license/activation key; bắt buộc Light Mode theo `design.md`; không lưu plaintext secret ra API response  
**Scale/Scope**: Single-user desktop app, hỗ trợ pool nhiều tài khoản song song với isolated BrowserContext per account

## Constitution Check

*GATE: Checked against [constitution.md](../../.specify/memory/constitution.md) v1.0.0.*

- **I. Specification & Design-First**: PASS — Bám sát `specs/001-studio-shell-and-accounts/spec.md` và `design.md`, không chứa logic activation key.
- **II. Eye-Comfort Light UI Standard**: PASS — Áp dụng CSS variables (`#F6F8FB`, `#EFF3F8`, `#FFFFFF`, `#2563EB`, `#0D9488`), font `Be Vietnam Pro` / `Quicksand` / `JetBrains Mono`, bố cục 3 vùng và CustomTkinter Light Theme.
- **III. Modular Backend & Local-First**: PASS — Tách rõ `run_studio/`, `muse2api/api/`, `muse2api/accounts/`, `muse2api/drivers/`, `muse2api/services/`, `muse2api/web/`.
- **IV. Resumable Pipelines & Fault Tolerance**: PASS — Lưu trạng thái `tasks` và `accounts` bền vững trong SQLite, hỗ trợ `cancel` và xoay vòng tài khoản khi lỗi.
- **V. Observability & Clear Error Feedback**: PASS — Bảng `request_logs`, `tasks`, trạng thái driver/proxy/quota trả về semantic status rõ ràng.

## Project Structure

### Documentation (this feature)

```text
specs/001-studio-shell-and-accounts/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── openapi-001.yaml
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
run_studio/
├── __init__.py
├── __main__.py
└── launcher.py              # CustomTkinter Light UI launcher + Uvicorn lifecycle

muse2api/
├── __init__.py
├── app.py                   # FastAPI app factory & static/web mounting
├── config.py                # Pydantic settings & data paths
├── db.py                    # SQLite (aiosqlite) initialization & connection pool
├── accounts/
│   ├── model.py
│   ├── pool.py              # Account rotation, cooldown, quota tracking
│   ├── keepalive.py         # Background session keepalive
│   └── store.py             # SQLite persistence for accounts
├── drivers/
│   ├── base.py              # Abstract BaseDriver
│   ├── browser/
│   │   ├── driver.py        # nodriver / CDP Chromium manager (isolated contexts)
│   │   └── dom.py           # Page helpers
│   ├── http/
│   │   └── driver.py        # curl_cffi / httpx driver
│   └── mock.py              # Mock driver for offline unit/contract tests
├── services/
│   ├── proxy.py             # Proxy config & latency test
│   ├── gemini.py            # Gemini API key config & connection test
│   ├── tasks.py             # Background task queue & cancellation
│   └── request_log.py       # Request logging service
├── api/
│   ├── schemas.py           # Pydantic request/response models
│   └── routes/
│       ├── health.py        # /healthz
│       ├── studio.py        # /studio, /studio/api/bootstrap, accounts, proxy, gemini, driver
│       ├── admin.py         # /admin/extension.zip, /admin/tasks/{id}/cancel
│       ├── models.py        # /v1/models
│       ├── chat.py          # /v1/chat/completions
│       └── responses.py     # /v1/responses
└── web/
    ├── css/
    │   └── theme.css        # Light Mode tokens from design.md
    ├── js/
    │   └── studio.js        # 3-column shell, sidebar routing, status badges, task drawer
    ├── studio.html          # Main Web Studio Light UI
    └── extension/           # Chrome Extension (manifest.json, popup.html, popup.js)

tests/
├── unit/
│   ├── test_account_pool.py
│   └── test_proxy_and_config.py
└── integration/
    ├── test_studio_api.py
    └── test_chat_gateway.py
```

**Structure Decision**: Single Python repository với package `run_studio` (Desktop Launcher) và `muse2api` (Backend + Web UI), bám sát cấu trúc thực tế đã phân tích từ `TK Studio.exe` nhưng sạch sẽ, module hóa và không có code bản quyền/admin lock.

## Complexity Tracking

*Không có vi phạm Constitution nào cần giải trình.*
