"""Rates resource: client.rates.*

Wraps the public rate card endpoints under ``/v1/rates``. These are public
(no auth) endpoints, but the transport attaches credentials anyway — the
API safely ignores them for public routes.
"""

from __future__ import annotations

from typing import List

from ..models import RateInfo


class RatesResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def list(self) -> List[RateInfo]:
        """Fetch the full published SendAfrica rate card.

        No authentication required.

        Returns a list of :class:`RateInfo` objects, one per supported
        destination country, each with the customer-facing ``rate_tzs``
        price per SMS and optionally a ``provider_bulk_sms`` reference
        snapshot of Africa's Talking's pricing.
        """
        data = self._transport.request("GET", "/rates")
        items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
        return [RateInfo.from_dict(item) for item in items]

    def get(self, country: str) -> RateInfo:
        """Fetch the rate for a single country.

        :param country: ISO 3166-1 alpha-2 code (e.g. ``"TZ"``, ``"NG"``) or
            full country name (e.g. ``"Tanzania"``), matched case-insensitively.

        No authentication required.

        Raises :class:`NotFoundError` if the country is not supported.
        """
        data = self._transport.request("GET", f"/rates/{country}")
        return RateInfo.from_dict(data)
