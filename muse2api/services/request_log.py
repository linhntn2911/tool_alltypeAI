"""Structured request logging persisted to SQLite."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import aiosqlite

from muse2api.db import Database


class RequestLogService:
    """Records API and upstream execution logs for UI observability."""

    def __init__(self, db: Database) -> None:
        self.db = db

    async def log(
        self,
        *,
        endpoint: str,
        status_code: int,
        latency_ms: int,
        model: str | None = None,
        account_id: str | None = None,
        error_detail: str | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        async with self.db.connect() as conn:
            await conn.execute(
                """
                INSERT INTO request_logs (endpoint, model, account_id, status_code, latency_ms, error_detail, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (endpoint, model, account_id, status_code, latency_ms, error_detail, now),
            )
            await conn.commit()

    async def recent(self, limit: int = 30) -> list[dict[str, Any]]:
        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute(
                "SELECT id, endpoint, model, account_id, status_code, latency_ms, error_detail, created_at FROM request_logs ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
