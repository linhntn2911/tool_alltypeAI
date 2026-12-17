"""Async SQLite database initialization and helpers."""

from __future__ import annotations

from pathlib import Path

import aiosqlite

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    cookies_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    enabled INTEGER NOT NULL DEFAULT 1,
    quota_remaining INTEGER,
    last_checked_at TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL,
    status TEXT NOT NULL,
    progress INTEGER NOT NULL DEFAULT 0,
    payload_json TEXT,
    result_json TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS request_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT NOT NULL,
    model TEXT,
    account_id TEXT,
    status_code INTEGER NOT NULL,
    latency_ms INTEGER NOT NULL,
    error_detail TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS media_assets (
    asset_id TEXT PRIMARY KEY,
    asset_type TEXT NOT NULL,
    file_path TEXT NOT NULL,
    prompt TEXT,
    negative_prompt TEXT,
    aspect_ratio TEXT,
    provider TEXT NOT NULL,
    duration_s REAL,
    metadata_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS voice_profiles (
    voice_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    engine TEXT NOT NULL,
    region TEXT,
    sample_wav_path TEXT,
    sample_text TEXT
);

CREATE TABLE IF NOT EXISTS product_review_projects (
    project_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    product_image_b64 TEXT,
    analysis_json TEXT,
    selected_style TEXT,
    scenes_json TEXT NOT NULL,
    final_video_asset_id TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lumreels_jobs (
    job_id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    host_name TEXT,
    category TEXT,
    style_id TEXT NOT NULL,
    style_name TEXT NOT NULL,
    duration_s INTEGER NOT NULL,
    aspect_ratio TEXT NOT NULL,
    voice_id TEXT NOT NULL,
    audio_mode TEXT NOT NULL,
    status TEXT NOT NULL,
    step TEXT NOT NULL,
    step_index INTEGER NOT NULL DEFAULT 1,
    progress INTEGER NOT NULL DEFAULT 0,
    logs_json TEXT NOT NULL,
    script_json TEXT,
    output_asset_id TEXT,
    output_url TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class Database:
    """Lightweight async SQLite wrapper for TK Studio."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    async def init(self) -> None:
        """Create database file and tables if they do not exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.executescript(SCHEMA_SQL)
            await conn.commit()

    def connect(self) -> aiosqlite.Connection:
        """Return an async connection context manager."""
        return aiosqlite.connect(self.db_path)
