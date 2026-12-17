"""Account domain model and status constants."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AccountStatus(str, Enum):
    ACTIVE = "active"
    COOLDOWN = "cooldown"
    EXPIRED = "expired"
    DISABLED = "disabled"


@dataclass
class Account:
    """Represents a muse.ai account in the pool."""

    id: str
    label: str
    cookies: list[dict[str, Any]] = field(default_factory=list)
    status: AccountStatus = AccountStatus.ACTIVE
    enabled: bool = True
    quota_remaining: int | None = None
    last_checked_at: str | None = None
    last_error: str | None = None
    created_at: str = ""

    def is_usable(self) -> bool:
        return self.enabled and self.status == AccountStatus.ACTIVE
