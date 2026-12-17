"""Periodic background keepalive for active accounts."""

from __future__ import annotations

import asyncio
from contextlib import suppress

from muse2api.accounts.pool import AccountPool


class KeepaliveService:
    """Runs periodic lightweight session checks on active accounts."""

    def __init__(self, pool: AccountPool, interval_seconds: int = 300) -> None:
        self.pool = pool
        self.interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task

    async def _loop(self) -> None:
        while True:
            await asyncio.sleep(self.interval_seconds)
            accounts = await self.pool.list_all()
            for acc in accounts:
                if acc.is_usable():
                    await self.pool.check_account(acc.id)
