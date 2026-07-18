"""Credits resource: client.credits.*"""

from __future__ import annotations

from typing import List

from ..models import CreditBalance, CreditTransaction


class CreditsResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def balance(self) -> CreditBalance:
        data = self._transport.request("GET", "/credits/balance")
        return CreditBalance.from_dict(data)

    def history(
        self,
        *,
        page: int = 1,
        per_page: int = 25,
    ) -> List[CreditTransaction]:
        """List credit transactions. The API paginates with page/per_page
        (max per_page is 200), not cursor-based pagination."""
        params = {"page": page, "per_page": per_page}
        data = self._transport.request("GET", "/credits/history", params=params)
        items = data.get("items", []) if isinstance(data, dict) else data
        return [CreditTransaction.from_dict(item) for item in items]
