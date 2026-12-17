"""Unit tests for AccountStore and AccountPool."""

from __future__ import annotations

import asyncio
from pathlib import Path

from muse2api.accounts.model import AccountStatus
from muse2api.accounts.pool import AccountPool, NoAvailableAccountError
from muse2api.accounts.store import AccountStore
from muse2api.db import Database


def test_account_pool_rotation_and_status_transitions(tmp_path: Path) -> None:
    async def scenario() -> None:
        db = Database(tmp_path / "test.db")
        await db.init()
        store = AccountStore(db)
        pool = AccountPool(store)

        a1 = await store.add_account("Acc 1", "session=abc; csrf=123")
        a2 = await store.add_account("Acc 2", [{"name": "session", "value": "xyz"}])

        first = await pool.acquire()
        second = await pool.acquire()
        assert {first.id, second.id} == {a1.id, a2.id}

        # Cooldown skips a1
        await pool.mark_cooldown(a1.id, "429")
        picked = await pool.acquire()
        assert picked.id == a2.id

        # Toggle disables a2 -> pool raises NoAvailableAccountError
        await pool.toggle_account(a2.id)
        try:
            await pool.acquire()
            assert False, "Expected NoAvailableAccountError"
        except NoAvailableAccountError:
            pass

        # Reset a1 restores active
        restored = await pool.reset_account(a1.id)
        assert restored is not None
        assert restored.status == AccountStatus.ACTIVE
        assert (await pool.acquire()).id == a1.id

    asyncio.run(scenario())
