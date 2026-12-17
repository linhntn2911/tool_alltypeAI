# Quickstart: Feature 001 - Studio Launcher, Light UI Shell & Gateway

**Feature**: `001-studio-shell-and-accounts`

## 1. Yêu cầu môi trường
- Windows 10/11 64-bit
- Python 3.13+
- Google Chrome hoặc Microsoft Edge (dùng cho `BrowserDriver` CDP)

## 2. Cài đặt dependencies (dự kiến)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install fastapi uvicorn aiosqlite pydantic pydantic-settings customtkinter nodriver curl-cffi httpx pytest
```

## 3. Khởi chạy
```powershell
# Chạy Desktop Launcher (tự khởi động FastAPI + mở trình duyệt)
python -m run_studio

# Hoặc chạy trực tiếp backend server để dev UI/API
uvicorn muse2api.app:create_app --factory --host 127.0.0.1 --port 8000 --reload
```

## 4. Kiểm tra nhanh
1. Mở `http://127.0.0.1:8000/healthz` -> nhận `{"status": "ok"}`.
2. Mở `http://127.0.0.1:8000/studio` -> kiểm tra giao diện **Light Mode** (`#F6F8FB` / `#EFF3F8` / `#FFFFFF`), 3 vùng bố cục và 4 card trạng thái.
3. Chạy unit & contract tests:
```powershell
pytest tests/ -v
```
