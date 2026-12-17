"""Background task queue and cancellation tracking."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

import aiosqlite

from muse2api.db import Database


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TaskManager:
    """Manages persisted background tasks in SQLite."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self._cancelled: set[str] = set()

    async def create_task(self, task_type: str, payload: dict[str, Any] | None = None) -> str:
        task_id = str(uuid.uuid4())
        now = _utc_now()
        async with self.db.connect() as conn:
            await conn.execute(
                """
                INSERT INTO tasks (task_id, task_type, status, progress, payload_json, created_at, updated_at)
                VALUES (?, ?, 'pending', 0, ?, ?, ?)
                """,
                (task_id, task_type, json.dumps(payload or {}, ensure_ascii=False), now, now),
            )
            await conn.commit()
        return task_id

    async def update_task(
        self,
        task_id: str,
        *,
        status: str | None = None,
        progress: int | None = None,
        result: dict[str, Any] | None = None,
        error_message: str | None = None,
    ) -> None:
        fields: list[str] = ["updated_at = ?"]
        values: list[Any] = [_utc_now()]
        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if progress is not None:
            fields.append("progress = ?")
            values.append(max(0, min(100, progress)))
        if result is not None:
            fields.append("result_json = ?")
            values.append(json.dumps(result, ensure_ascii=False))
        if error_message is not None:
            fields.append("error_message = ?")
            values.append(error_message)
        values.append(task_id)
        async with self.db.connect() as conn:
            await conn.execute(f"UPDATE tasks SET {', '.join(fields)} WHERE task_id = ?", values)
            await conn.commit()

    async def cancel_task(self, task_id: str) -> bool:
        self._cancelled.add(task_id)
        async with self.db.connect() as conn:
            cur = await conn.execute(
                "UPDATE tasks SET status = 'cancelled', updated_at = ? WHERE task_id = ? AND status IN ('pending', 'running')",
                (_utc_now(), task_id),
            )
            await conn.commit()
            return cur.rowcount > 0

    def is_cancelled(self, task_id: str) -> bool:
        return task_id in self._cancelled

    async def list_tasks(self, limit: int = 20) -> list[dict[str, Any]]:
        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute(
                "SELECT task_id, task_type, status, progress, error_message, created_at, updated_at FROM tasks ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
