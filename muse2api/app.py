"""FastAPI application factory for TK Studio."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from muse2api.accounts.keepalive import KeepaliveService
from muse2api.accounts.pool import AccountPool
from muse2api.accounts.store import AccountStore
from muse2api.api.routes import admin, chat, health, images, lumreels, media, models, product_review, responses, studio, videos, voice
from muse2api.config import Settings
from muse2api.core.media import MediaStore
from muse2api.db import Database
from muse2api.drivers.base import BaseDriver
from muse2api.drivers.browser.driver import BrowserDriver
from muse2api.drivers.http.driver import HTTPDriver
from muse2api.drivers.mock import MockDriver
from muse2api.services.elevenlabs_tts import ElevenLabsTTSService
from muse2api.services.gemini import GeminiService
from muse2api.services.lumreels import LumReelsService
from muse2api.services.media_gen import MediaGenerationService
from muse2api.services.product_review import ProductReviewService
from muse2api.services.proxy import ProxyService
from muse2api.services.request_log import RequestLogService
from muse2api.services.tasks import TaskManager
from muse2api.services.vieneu_tts import VieNeuTTSService


def _build_driver(settings: Settings, gemini_service: GeminiService) -> BaseDriver:
    mode = settings.driver_mode.lower()
    if mode == "mock":
        return MockDriver()
    if mode == "http":
        return HTTPDriver(gemini_key_provider=gemini_service.get_raw_key)
    return BrowserDriver(headless=settings.headless_browser)


def create_app(settings: Settings | None = None, driver: BaseDriver | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    cfg = settings or Settings()
    cfg.ensure_dirs()

    db = Database(cfg.db_path)
    account_store = AccountStore(db)
    account_pool = AccountPool(account_store)
    keepalive = KeepaliveService(account_pool)
    proxy_service = ProxyService(cfg.settings_path)
    gemini_service = GeminiService(cfg.settings_path)
    task_manager = TaskManager(db)
    request_log = RequestLogService(db)
    active_driver = driver or _build_driver(cfg, gemini_service)
    media_store = MediaStore(db, cfg.media_dir)
    vieneu_tts = VieNeuTTSService()
    elevenlabs_tts = ElevenLabsTTSService(cfg.settings_path)
    media_gen = MediaGenerationService(
        media_store=media_store,
        driver=active_driver,
        account_pool=account_pool,
        gemini_service=gemini_service,
        proxy_service=proxy_service,
        task_manager=task_manager,
    )
    product_review_service = ProductReviewService(
        db=db,
        data_dir=cfg.data_dir,
        gemini_service=gemini_service,
        proxy_service=proxy_service,
        media_gen=media_gen,
        media_store=media_store,
        vieneu_tts=vieneu_tts,
    )
    lumreels_service = LumReelsService(
        db=db,
        media_store=media_store,
        vieneu_tts=vieneu_tts,
        gemini_service=gemini_service,
        proxy_service=proxy_service,
        media_gen=media_gen,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await db.init()
        await active_driver.startup()
        keepalive.start()
        try:
            yield
        finally:
            await keepalive.stop()
            await active_driver.shutdown()

    app = FastAPI(title="TK Studio API", version="0.1.0", lifespan=lifespan)
    app.state.settings = cfg
    app.state.db = db
    app.state.account_store = account_store
    app.state.account_pool = account_pool
    app.state.proxy_service = proxy_service
    app.state.gemini_service = gemini_service
    app.state.task_manager = task_manager
    app.state.request_log = request_log
    app.state.driver = active_driver
    app.state.media_store = media_store
    app.state.vieneu_tts = vieneu_tts
    app.state.elevenlabs_tts = elevenlabs_tts
    app.state.media_gen = media_gen
    app.state.product_review = product_review_service
    app.state.lumreels = lumreels_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    web_dir = Path(__file__).resolve().parent / "web"
    if web_dir.exists():
        app.mount("/web", StaticFiles(directory=str(web_dir)), name="web")

    app.include_router(health.router)
    app.include_router(studio.router)
    app.include_router(admin.router)
    app.include_router(models.router)
    app.include_router(chat.router)
    app.include_router(responses.router)
    app.include_router(images.router)
    app.include_router(videos.router)
    app.include_router(voice.router)
    app.include_router(media.router)
    app.include_router(product_review.router)
    app.include_router(lumreels.router)

    return app
