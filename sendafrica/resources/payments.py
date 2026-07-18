"""Payments resource: client.payments.*"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..models import Payment
from ..utils import normalize_phone, validate_positive_amount
from ..utils.validators import require


class PaymentsResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def create(
        self,
        *,
        package_id: str,
        provider: str,
        amount: float,
        phone: str,
    ) -> Payment:
        require(package_id, "package_id")
        require(provider, "provider")
        validate_positive_amount(amount)

        payload: Dict[str, Any] = {
            "package_id": package_id,
            "provider": provider,
            "amount": amount,
            "phone": normalize_phone(phone),
        }
        data = self._transport.request("POST", "/payments", json_body=payload)
        return Payment.from_dict(data)

    def get(self, payment_id: str) -> Payment:
        data = self._transport.request("GET", f"/payments/{payment_id}")
        return Payment.from_dict(data)

    def list(self, *, limit: int = 50) -> List[Payment]:
        data = self._transport.request("GET", "/payments", params={"limit": limit})
        items = data.get("data", data) if isinstance(data, dict) else data
        return [Payment.from_dict(item) for item in items]
