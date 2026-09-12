"""Payments resource: client.payments.*

Credit top-ups are pay-as-you-go: you pick any TZS amount (>= the configured
floor) and the API converts it to credits at the current tiered rate — there
is no fixed package to choose from. Wraps `POST /v1/vouchers/` and
`GET /v1/vouchers/rate`, the only payments routes reachable with an API key
(order lookup/listing is an admin-console, JWT-only feature — see
`RegisterAdminRoutes` in the Go API — so this SDK has no `get`/`list`).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from ..models import Payment, VoucherRate
from ..utils import normalize_phone, validate_positive_amount
from ..utils.validators import require


class PaymentsResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def create(
        self,
        *,
        amount: int,
        provider: str = "manual",
        phone: Optional[str] = None,
        card: Optional[Dict[str, Any]] = None,
    ) -> Payment:
        """Initiate a pay-as-you-go top-up for `amount` (TZS). `phone` is
        required for mobile-money providers (e.g. `snippe`) but optional for
        `manual`. Enforcing the minimum top-up amount is left to the API —
        call `rate()` first if you want to validate client-side.
        """
        require(provider, "provider")
        validate_positive_amount(amount)

        payload: Dict[str, Any] = {"provider": provider, "amount": int(amount)}
        if phone:
            payload["phone"] = normalize_phone(phone)
        if card:
            payload["card"] = card

        data = self._transport.request("POST", "/vouchers", json_body=payload)
        return Payment.from_dict(data)

    def rate(self) -> VoucherRate:
        """Fetch the minimum top-up amount and the tiered TZS-per-credit
        schedule, so you can display pricing or validate an amount before
        calling `create()`."""
        data = self._transport.request("GET", "/vouchers/rate")
        return VoucherRate.from_dict(data)

    def send_declared_phone_otp(self, phone: str) -> Dict[str, Any]:
        """Send an OTP to a payer phone different from the account phone."""
        payload = {"phone": normalize_phone(phone)}
        return self._transport.request("POST", "/vouchers/otp/send", json_body=payload)

    def verify_declared_phone_otp(self, phone: str, otp: str) -> Dict[str, Any]:
        """Verify a declared payer phone for a temporary top-up window."""
        payload = {"phone": normalize_phone(phone), "otp": otp}
        return self._transport.request("POST", "/vouchers/otp/verify", json_body=payload)
