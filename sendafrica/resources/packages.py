"""Packages resource: client.packages.*"""

from __future__ import annotations

from typing import List

from ..models import Package


class PackagesResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def list(self) -> List[Package]:
        data = self._transport.request("GET", "/packages")
        items = data.get("data", data) if isinstance(data, dict) else data
        return [Package.from_dict(item) for item in items]

    def get(self, package_id: str) -> Package:
        data = self._transport.request("GET", f"/packages/{package_id}")
        return Package.from_dict(data)
