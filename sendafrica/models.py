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
    credits: Optional[int] = None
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
    rate_tzs_per_credit: Optional[int] = None
    tiers: List[RateTier] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VoucherRate":
        return cls(
            min_amount_tzs=data.get("min_amount_tzs", 0),
            rate_tzs_per_credit=data.get("rate_tzs_per_credit"),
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


# ── Sender IDs ──────────────────────────────────────────────────────────────


@dataclass
class SenderID:
    """A registered Sender ID and its lifecycle status.

    Fields mirror the API's ``SenderIDResponse`` struct. ``rejection_reason``
    and ``last_error`` are only populated when the sender ID has been
    rejected or experienced a transport error.
    """

    id: str
    name: str
    country: str
    purpose: str
    sample_message: str
    status: str
    is_usable: bool
    is_default: bool = False
    rejection_reason: Optional[str] = None
    last_error: Optional[str] = None
    submitted_at: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderID":
        return _from_dict(cls, data)


@dataclass
class SenderIDDocument:
    """A document attachment supplied when requesting a Sender ID."""

    requirement_uid: str
    filename: str
    content_base64: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderIDDocument":
        return _from_dict(cls, data)


@dataclass
class SenderIDEligibility:
    can_request: bool
    purchased_units: Optional[int] = None
    required_units: Optional[int] = None
    currency: Optional[str] = None
    minimum_purchase_amount: Optional[str] = None
    price_per_unit: Optional[str] = None
    reason: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderIDEligibility":
        return _from_dict(cls, data)


@dataclass
class SenderIDCountry:
    uid: str
    name: str
    iso2: str
    calling_code: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderIDCountry":
        return _from_dict(cls, data)


@dataclass
class SenderIDDocumentRequirement:
    uid: str
    name: str
    is_required: bool
    accepted_formats: List[str] = field(default_factory=list)
    max_size_kb: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderIDDocumentRequirement":
        return _from_dict(cls, data)


@dataclass
class SenderIDRules:
    min_length: int
    max_length: int
    pattern: str
    description: Optional[str] = None
    reserved_names: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderIDRules":
        return _from_dict(cls, data)


@dataclass
class SenderIDRequirements:
    """Response from ``GET /v1/sender-ids/requirements``.

    Discovery payload proxied from SwalaSMS: eligibility check, supported
    countries, required document types, allowed purposes, sender ID naming
    rules, and sample-message constraints.
    """

    eligibility: Optional[SenderIDEligibility] = None
    countries: List[SenderIDCountry] = field(default_factory=list)
    documents: List[SenderIDDocumentRequirement] = field(default_factory=list)
    purposes: List[str] = field(default_factory=list)
    sender_id_rules: Optional[SenderIDRules] = None
    sample_message_rules: Optional[Dict[str, Any]] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SenderIDRequirements":
        elig_raw = data.get("eligibility")
        sids_raw = data.get("sender_id_rules")
        return cls(
            eligibility=SenderIDEligibility.from_dict(elig_raw) if isinstance(elig_raw, dict) else None,
            countries=[SenderIDCountry.from_dict(c) for c in data.get("countries", [])],
            documents=[SenderIDDocumentRequirement.from_dict(d) for d in data.get("documents", [])],
            purposes=list(data.get("purposes", [])),
            sender_id_rules=SenderIDRules.from_dict(sids_raw) if isinstance(sids_raw, dict) else None,
            sample_message_rules=data.get("sample_message_rules"),
        )


@dataclass
class UsableSenderID:
    """A sender ID available for sending, including system defaults."""

    name: str
    is_default: bool = False
    type: str = "system_default"  # "system_default" | "custom_approved"
    provider: Optional[str] = None  # "africastalking" | "swala" | "all"
    description: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UsableSenderID":
        return _from_dict(cls, data)


# ── Rates ────────────────────────────────────────────────────────────────────


@dataclass
class ProviderOperatorRate:
    operator: str
    basic: float
    plus: float
    premium: float
    max: Optional[float] = None
    max_contact_sales: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProviderOperatorRate":
        return _from_dict(cls, data)


@dataclass
class ProviderBulkSMSRate:
    """Additive reference snapshot of Africa's Talking's Bulk SMS pricing."""

    provider: str
    product: str
    currency: str
    source_url: str
    verified_at: str
    operators: List[ProviderOperatorRate] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProviderBulkSMSRate":
        return cls(
            provider=data.get("provider", ""),
            product=data.get("product", ""),
            currency=data.get("currency", ""),
            source_url=data.get("source_url", ""),
            verified_at=data.get("verified_at", ""),
            operators=[ProviderOperatorRate.from_dict(o) for o in data.get("operators", [])],
        )


@dataclass
class RateInfo:
    """One row of the SendAfrica customer rate card (``GET /v1/rates``)."""

    name: str
    iso2: str
    dial_code: str
    rate_tzs: float
    provider_bulk_sms: Optional[ProviderBulkSMSRate] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RateInfo":
        pb_raw = data.get("provider_bulk_sms")
        return cls(
            name=data.get("name", ""),
            iso2=data.get("iso2", ""),
            dial_code=data.get("dial_code", ""),
            rate_tzs=data.get("rate_tzs", 0),
            provider_bulk_sms=ProviderBulkSMSRate.from_dict(pb_raw) if isinstance(pb_raw, dict) else None,
        )


# ── SMS logs ─────────────────────────────────────────────────────────────────


@dataclass
class MessageLog:
    """A single sent-message log entry from ``GET /v1/sms/logs``.

    Only fields present in the customer-facing response are included.
    Admin-only profit/provider-cost fields are never serialized by the
    API for non-admin callers.
    """

    id: str
    account_id: str
    to_phone: str
    message: str
    status: str
    sms_parts: int = 0
    credits_used: int = 0
    credits_reserved: int = 0
    is_international: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    from_id: Optional[str] = None
    api_key_id: Optional[str] = None
    campaign_id: Optional[str] = None
    gateway_code: Optional[str] = None
    error_reason: Optional[str] = None
    sent_at: Optional[str] = None
    delivered_at: Optional[str] = None
    platform: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MessageLog":
        return _from_dict(cls, data)


@dataclass
class MessageLogListResponse:
    """Paginated wrapper returned by ``GET /v1/sms/logs``."""

    items: List[MessageLog] = field(default_factory=list)
    total: int = 0
    page: int = 1
    per_page: int = 25
    total_pages: int = 0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MessageLogListResponse":
        items = data.get("items", [])
        return cls(
            items=[MessageLog.from_dict(i) for i in items] if isinstance(items, list) else [],
            total=data.get("total", 0),
            page=data.get("page", 1),
            per_page=data.get("per_page", 25),
            total_pages=data.get("total_pages", 0),
        )


# ── Server-side bulk SMS ─────────────────────────────────────────────────────


@dataclass
class BulkSMSRecipient:
    """Per-recipient outcome within a server-side bulk send."""

    to: str
    status: str
    message_id: Optional[str] = None
    credits_used: Optional[int] = None
    error: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BulkSMSRecipient":
        return _from_dict(cls, data)


@dataclass
class BulkSendResult:
    """Result of ``POST /v1/sms/bulk`` — server-side bulk send.

    Unlike ``BulkSMSResult`` (the client-side looping result), this maps
    directly to the API's ``BulkSMSResponse`` shape.
    """

    total: int
    sent: int
    failed: int
    results: List[BulkSMSRecipient] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BulkSendResult":
        results = data.get("results", [])
        return cls(
            total=data.get("total", 0),
            sent=data.get("sent", 0),
            failed=data.get("failed", 0),
            results=[BulkSMSRecipient.from_dict(r) for r in results] if isinstance(results, list) else [],
        )
