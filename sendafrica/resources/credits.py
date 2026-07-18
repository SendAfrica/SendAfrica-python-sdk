"""Credits resource: client.credits.*"""

from __future__ import annotations

from typing import List, Optional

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
        limit: int = 50,
        starting_after: Optional[str] = None,
    ) -> List[CreditTransaction]:
        params = {"limit": limit}
        if starting_after:
            params["starting_after"] = starting_after
        data = self._transport.request("GET", "/credits/history", params=params)
        items = data.get("data", data) if isinstance(data, dict) else data
        return [CreditTransaction.from_dict(item) for item in items]
