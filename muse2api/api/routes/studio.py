"""Studio UI and account/proxy/gemini/driver endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from muse2api.accounts.model import Account
from muse2api.api.schemas import (
    AccountCreateRequest,
    AccountView,
    CookieConnectRequest,
    GeminiConfigRequest,
    GeminiConfigView,
    ProxyConfigRequest,
    ProxyConfigView,
)
from muse2api.core.styles import load_art_styles, load_prompt_templates, load_studio_options, load_tryon_options, load_video_options

router = APIRouter(tags=["studio"])

WEB_DIR = Path(__file__).resolve().parents[2] / "web"


def _to_account_view(acc: Account) -> AccountView:
    return AccountView(
        id=acc.id,
        label=acc.label,
        status=acc.status.value,
        enabled=acc.enabled,
        quota_remaining=acc.quota_remaining,
        last_checked_at=acc.last_checked_at,
        last_error=acc.last_error,
        created_at=acc.created_at,
        cookie_count=len(acc.cookies),
    )


@router.get("/", response_class=HTMLResponse)
@router.get("/studio", response_class=HTMLResponse)
async def studio_page() -> HTMLResponse:
    html_path = WEB_DIR / "studio.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="studio.html not found")
    import time

    ver = str(int(time.time()))
    html = html_path.read_text(encoding="utf-8")
    html = html.replace("/web/css/theme.css", f"/web/css/theme.css?v={ver}")
    html = html.replace("/web/js/studio.js", f"/web/js/studio.js?v={ver}")
    return HTMLResponse(
        html,
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


@router.get("/studio/api/bootstrap")
async def bootstrap(request: Request) -> dict[str, Any]:
    state = request.app.state
    accounts = await state.account_pool.list_all()
    active_count = sum(1 for a in accounts if a.is_usable())
    driver_health = await state.driver.health()
    proxy_cfg = state.proxy_service.get_public_config()
    gemini_cfg = state.gemini_service.get_public_config()
    tasks = await state.task_manager.list_tasks(limit=15)
    logs = await state.request_log.recent(limit=20)
    return {
        "app": "TK Studio",
        "theme": "light",
        "accounts_summary": {"total": len(accounts), "active": active_count},
        "driver": driver_health,
        "proxy": proxy_cfg,
        "gemini": gemini_cfg,
        "tasks": tasks,
        "logs": logs,
    }


@router.get("/studio/api/accounts", response_model=list[AccountView])
async def list_accounts(request: Request) -> list[AccountView]:
    accounts = await request.app.state.account_pool.list_all()
    return [_to_account_view(a) for a in accounts]


@router.post("/studio/api/accounts", response_model=AccountView, status_code=201)
async def create_account(body: AccountCreateRequest, request: Request) -> AccountView:
    acc = await request.app.state.account_store.add_account(body.label, body.cookies)
    return _to_account_view(acc)


@router.delete("/studio/api/accounts/{account_id}")
async def delete_account(account_id: str, request: Request) -> dict[str, Any]:
    deleted = await request.app.state.account_store.delete_account(account_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"ok": True, "id": account_id}


@router.post("/studio/api/accounts/{account_id}/check", response_model=AccountView)
async def check_account(account_id: str, request: Request) -> AccountView:
    acc = await request.app.state.account_pool.check_account(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    return _to_account_view(acc)


@router.get("/studio/api/accounts/{account_id}/quota")
async def get_account_quota(account_id: str, request: Request) -> dict[str, Any]:
    acc = await request.app.state.account_store.get_account(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": acc.id, "status": acc.status.value, "quota_remaining": acc.quota_remaining}


@router.post("/studio/api/accounts/{account_id}/toggle", response_model=AccountView)
async def toggle_account(account_id: str, request: Request) -> AccountView:
    acc = await request.app.state.account_pool.toggle_account(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    return _to_account_view(acc)


@router.post("/studio/api/accounts/{account_id}/reset", response_model=AccountView)
async def reset_account(account_id: str, request: Request) -> AccountView:
    acc = await request.app.state.account_pool.reset_account(account_id)
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")
    return _to_account_view(acc)


@router.post("/studio/api/cookie-connect", response_model=AccountView)
async def cookie_connect(body: CookieConnectRequest, request: Request) -> AccountView:
    acc = await request.app.state.account_store.upsert_by_label(body.label, body.cookies)
    return _to_account_view(acc)


@router.get("/studio/api/proxy/config", response_model=ProxyConfigView)
async def get_proxy_config(request: Request) -> ProxyConfigView:
    return ProxyConfigView(**request.app.state.proxy_service.get_public_config())


@router.post("/studio/api/proxy/config", response_model=ProxyConfigView)
async def save_proxy_config(body: ProxyConfigRequest, request: Request) -> ProxyConfigView:
    cfg = request.app.state.proxy_service.update_config(body.model_dump())
    return ProxyConfigView(**cfg)


@router.post("/studio/api/proxy/test")
async def test_proxy(request: Request) -> dict[str, Any]:
    return await request.app.state.proxy_service.test_connection()


@router.get("/studio/api/gemini/config", response_model=GeminiConfigView)
async def get_gemini_config(request: Request) -> GeminiConfigView:
    return GeminiConfigView(**request.app.state.gemini_service.get_public_config())


@router.post("/studio/api/gemini/config", response_model=GeminiConfigView)
async def save_gemini_config(body: GeminiConfigRequest, request: Request) -> GeminiConfigView:
    cfg = request.app.state.gemini_service.update_config(body.api_key, body.default_model)
    return GeminiConfigView(**cfg)


@router.post("/studio/api/gemini/test")
async def test_gemini(request: Request) -> dict[str, Any]:
    return await request.app.state.gemini_service.verify_connection()


@router.get("/studio/api/driver")
async def get_driver_status(request: Request) -> dict[str, Any]:
    return await request.app.state.driver.health()


@router.get("/studio/api/styles")
async def list_art_styles(request: Request) -> list[dict[str, str]]:
    """Return configurable art styles (loaded from data/art_styles.json)."""
    return load_art_styles(request.app.state.settings.data_dir)


@router.get("/studio/api/prompt-templates")
async def list_prompt_templates(request: Request) -> list[dict[str, Any]]:
    """Return configurable prompt templates (loaded from data/prompt_templates.json)."""
    return load_prompt_templates(request.app.state.settings.data_dir)


@router.get("/studio/api/tryon-options")
async def get_tryon_options(request: Request) -> dict[str, Any]:
    """Return configurable Try-On counts and background modes (loaded from data/tryon_options.json)."""
    return load_tryon_options(request.app.state.settings.data_dir)


@router.get("/studio/api/studio-options")
async def get_studio_options(request: Request) -> dict[str, Any]:
    """Return configurable aspect ratios, counts, backgrounds, and video providers."""
    return load_studio_options(request.app.state.settings.data_dir)


@router.get("/studio/api/video-options")
async def get_video_options(request: Request) -> dict[str, Any]:
    """Return configurable video durations, clip counts, locks, and templates."""
    return load_video_options(request.app.state.settings.data_dir)
