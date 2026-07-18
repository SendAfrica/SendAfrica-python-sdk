"""Response models.

Plain dataclasses, not pydantic — keeps the SDK dependency-light and the
objects easy to introspect/print, matching the design doc's REPL examples
(e.g. `SMSResult(message_id=..., status=..., credits_used=...)`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _from_dict(cls, data: Dict[str, Any]):
    """Build a dataclass from a dict, ignoring unknown keys (forward compat)."""
    known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
    filtered = {k: v for k, v in data.items() if k in known}
    return cls(**filtered)


@dataclass
class SMSResult:
    message_id: str
    status: str
    credits_used: int = 0
    cost: Optional[str] = None
    to: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SMSResult":
        return _from_dict(cls, data)


@dataclass
class BulkSMSResult:
    results: List[SMSResult] = field(default_factory=list)
    failed: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def sent_count(self) -> int:
        return len(self.results)

    @property
    def failed_count(self) -> int:
        return len(self.failed)


@dataclass
class CreditBalance:
    account_id: str
    balance: int

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreditBalance":
        return _from_dict(cls, data)


@dataclass
class CreditTransaction:
    id: str
    type: str
    amount: int
    balance_after: int
    description: Optional[str] = None
    created_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreditTransaction":
        return _from_dict(cls, data)


@dataclass
class Payment:
    """A pay-as-you-go credit top-up order. Credits are computed server-side
    from `amount` at the current voucher rate — see `client.payments.rate()`."""

    id: str
    status: str
    amount: Optional[int] = None
    credit_amount: Optional[int] = None
    currency: str = "TZS"
    provider: Optional[str] = None
    source: Optional[str] = None
    created_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Payment":
        return _from_dict(cls, data)


@dataclass
class RateTier:
    """One bracket of the tiered TZS-per-credit voucher pricing schedule.
    `max_amount_tzs == 0` marks the top, unbounded tier."""

    max_amount_tzs: int
    rate_tzs_per_credit: int

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RateTier":
        return _from_dict(cls, data)


@dataclass
class VoucherRate:
    min_amount_tzs: int
    tiers: List[RateTier] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VoucherRate":
        return cls(
            min_amount_tzs=data.get("min_amount_tzs", 0),
            tiers=[RateTier.from_dict(t) for t in data.get("tiers", [])],
        )


@dataclass
class WebhookEvent:
    type: str
    message_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WebhookEvent":
        return cls(
            type=data.get("type", ""),
            message_id=data.get("message_id"),
            data=data,
        )
