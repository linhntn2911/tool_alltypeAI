"""Account pool rotation, cooldown, and quota management."""

from __future__ import annotations

from datetime import datetime, timezone

from muse2api.accounts.model import Account, AccountStatus
from muse2api.accounts.store import AccountStore


class NoAvailableAccountError(RuntimeError):
    """Raised when no active, enabled account is available in the pool."""


class AccountPool:
    """Manages round-robin selection and status transitions across accounts."""

    def __init__(self, store: AccountStore) -> None:
        self.store = store
        self._cursor = 0

    async def list_all(self) -> list[Account]:
        return await self.store.list_accounts()

    async def acquire(self, account_id: str | None = None) -> Account:
        accounts = await self.store.list_accounts()
        usable = [a for a in accounts if a.is_usable()]
        if not usable:
            raise NoAvailableAccountError(
                "Chưa có tài khoản khả dụng trong Pool. Vui lòng thêm Cookie hoặc bật lại tài khoản."
            )
        if account_id:
            for a in usable:
                if a.id == account_id:
                    return a
            raise NoAvailableAccountError(f"Tài khoản '{account_id}' hiện không khả dụng hoặc đã tắt.")
        idx = self._cursor % len(usable)
        self._cursor += 1
        return usable[idx]

    async def mark_cooldown(
        self,
        account_id: str,
        reason: str = "Rate limit / quota",
        quota_remaining: int | None = 0,
    ) -> Account | None:
        return await self.store.update_status(
            account_id,
            status=AccountStatus.COOLDOWN,
            quota_remaining=quota_remaining,
            last_error=reason,
            last_checked_at=datetime.now(timezone.utc).isoformat(),
        )

    async def mark_expired(self, account_id: str, reason: str = "Cookie hết hạn") -> Account | None:
        return await self.store.update_status(
            account_id,
            status=AccountStatus.EXPIRED,
            last_error=reason,
            last_checked_at=datetime.now(timezone.utc).isoformat(),
        )

    async def reset_account(self, account_id: str) -> Account | None:
        acc = await self.store.get_account(account_id)
        if not acc:
            return None
        next_status = AccountStatus.ACTIVE if acc.enabled else AccountStatus.DISABLED
        return await self.store.update_status(
            account_id,
            status=next_status,
            last_error="",
            last_checked_at=datetime.now(timezone.utc).isoformat(),
        )

    async def toggle_account(self, account_id: str) -> Account | None:
        acc = await self.store.get_account(account_id)
        if not acc:
            return None
        new_enabled = not acc.enabled
        new_status = AccountStatus.ACTIVE if new_enabled else AccountStatus.DISABLED
        return await self.store.update_status(account_id, enabled=new_enabled, status=new_status)

    async def check_account(self, account_id: str) -> Account | None:
        acc = await self.store.get_account(account_id)
        if not acc:
            return None
        now = datetime.now(timezone.utc).isoformat()
        if not acc.cookies:
            return await self.store.update_status(
                account_id,
                status=AccountStatus.EXPIRED,
                last_checked_at=now,
                last_error="Danh sách cookie trống",
            )
        return await self.store.update_status(
            account_id,
            status=AccountStatus.ACTIVE if acc.enabled else AccountStatus.DISABLED,
            quota_remaining=100 if (acc.quota_remaining is None or acc.quota_remaining <= 0) else acc.quota_remaining,
            last_checked_at=now,
            last_error="",
        )
