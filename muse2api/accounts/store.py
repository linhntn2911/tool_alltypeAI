"""SQLite persistence for Account Pool."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

import aiosqlite

from muse2api.accounts.model import Account, AccountStatus
from muse2api.db import Database


def _parse_cookies(raw: list[dict[str, Any]] | str) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        return raw
    text = raw.strip()
    if not text:
        return []
    if text.startswith("["):
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return parsed
    # Parse header cookie string: "a=1; b=2"
    cookies: list[dict[str, Any]] = []
    for part in text.split(";"):
        if "=" in part:
            name, val = part.strip().split("=", 1)
            cookies.append({"name": name.strip(), "value": val.strip(), "domain": ".muse.ai", "path": "/"})
    return cookies


class AccountStore:
    """CRUD store for accounts in SQLite."""

    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _row_to_account(row: aiosqlite.Row) -> Account:
        cookies = json.loads(row["cookies_json"] or "[]")
        return Account(
            id=row["id"],
            label=row["label"],
            cookies=cookies,
            status=AccountStatus(row["status"]),
            enabled=bool(row["enabled"]),
            quota_remaining=row["quota_remaining"],
            last_checked_at=row["last_checked_at"],
            last_error=row["last_error"],
            created_at=row["created_at"],
        )

    async def list_accounts(self) -> list[Account]:
        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute("SELECT * FROM accounts ORDER BY created_at DESC")
            rows = await cur.fetchall()
            return [self._row_to_account(r) for r in rows]

    async def get_account(self, account_id: str) -> Account | None:
        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,))
            row = await cur.fetchone()
            return self._row_to_account(row) if row else None

    async def add_account(self, label: str, cookies_input: list[dict[str, Any]] | str) -> Account:
        account_id = str(uuid.uuid4())[:8]
        cookies = _parse_cookies(cookies_input)
        now = datetime.now(timezone.utc).isoformat()
        async with self.db.connect() as conn:
            await conn.execute(
                """
                INSERT INTO accounts (id, label, cookies_json, status, enabled, created_at)
                VALUES (?, ?, ?, 'active', 1, ?)
                """,
                (account_id, label, json.dumps(cookies, ensure_ascii=False), now),
            )
            await conn.commit()
        return Account(id=account_id, label=label, cookies=cookies, status=AccountStatus.ACTIVE, enabled=True, created_at=now)

    async def upsert_by_label(self, label: str, cookies_input: list[dict[str, Any]] | str) -> Account:
        cookies = _parse_cookies(cookies_input)
        async with self.db.connect() as conn:
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute("SELECT id FROM accounts WHERE label = ?", (label,))
            existing = await cur.fetchone()
            if existing:
                account_id = existing["id"]
                await conn.execute(
                    """
                    UPDATE accounts
                    SET cookies_json = ?, status = 'active', enabled = 1, last_error = NULL
                    WHERE id = ?
                    """,
                    (json.dumps(cookies, ensure_ascii=False), account_id),
                )
                await conn.commit()
                acc = await self.get_account(account_id)
                assert acc is not None
                return acc
        return await self.add_account(label, cookies)

    async def update_status(
        self,
        account_id: str,
        *,
        status: AccountStatus | None = None,
        enabled: bool | None = None,
        quota_remaining: int | None = None,
        last_checked_at: str | None = None,
        last_error: str | None = None,
    ) -> Account | None:
        fields: list[str] = []
        values: list[Any] = []
        if status is not None:
            fields.append("status = ?")
            values.append(status.value)
        if enabled is not None:
            fields.append("enabled = ?")
            values.append(1 if enabled else 0)
        if quota_remaining is not None:
            fields.append("quota_remaining = ?")
            values.append(quota_remaining)
        if last_checked_at is not None:
            fields.append("last_checked_at = ?")
            values.append(last_checked_at)
        if last_error is not None:
            fields.append("last_error = ?")
            values.append(last_error)
        if not fields:
            return await self.get_account(account_id)
        values.append(account_id)
        async with self.db.connect() as conn:
            await conn.execute(f"UPDATE accounts SET {', '.join(fields)} WHERE id = ?", values)
            await conn.commit()
        return await self.get_account(account_id)

    async def delete_account(self, account_id: str) -> bool:
        async with self.db.connect() as conn:
            cur = await conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
            await conn.commit()
            return cur.rowcount > 0
