"""Sender IDs resource: client.sender_ids.*

Wraps the developer-facing Sender ID management endpoints under
``/v1/sender-ids``. Admin-only endpoints (``/v1/admin/sender-ids/*``) are
intentionally not exposed — this SDK is for developers only.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..models import (
    SenderID,
    SenderIDDocument,
    SenderIDRequirements,
    UsableSenderID,
)


class SenderIDsResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def requirements(self) -> SenderIDRequirements:
        """Fetch Sender ID registration requirements from Swala.

        Proxies eligibility, document requirements, regex rules, and supported
        countries. Cached server-side for 1 hour.

        Auth: JWT or API Key
        """
        data = self._transport.request("GET", "/sender-ids/requirements")
        if isinstance(data, list):
            data = {"items": data} if data else {}
        return SenderIDRequirements.from_dict(data) if isinstance(data, dict) else SenderIDRequirements()

    def usable(self, *, provider: Optional[str] = None) -> List[UsableSenderID]:
        """List all sender IDs available to the account for sending.

        Includes system defaults and approved custom IDs.

        Auth: JWT or API Key
        """
        params = {"provider": provider} if provider else None
        data = self._transport.request("GET", "/sender-ids/usable", params=params)
        items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
        return [UsableSenderID.from_dict(item) for item in items]

    def list(self) -> List[SenderID]:
        """List sender IDs registered for the authenticated account.

        Auth: JWT or API Key
        """
        data = self._transport.request("GET", "/sender-ids")
        items = data if isinstance(data, list) else (data.get("items", []) if isinstance(data, dict) else [])
        return [SenderID.from_dict(item) for item in items]

    def create(
        self,
        *,
        name: str,
        country: str,
        purpose: str,
        sample_message: str,
        documents: Optional[List[Dict[str, Any]]] = None,
    ) -> SenderID:
        """Submit a new Sender ID registration request.

        Registration is free. The returned status is ``pending`` until an
        admin reviews and submits to Swala.

        Auth: JWT or API Key

        :param name: Sender ID name (3-11 alphanumeric characters, spaces allowed)
        :param country: ISO 3166-1 alpha-2 country code (e.g. ``"TZ"``)
        :param purpose: One of the purposes returned by :meth:`requirements`
        :param sample_message: A real example of the messages you will send
        :param documents: List of ``{"requirement_uid": ..., "filename": ...,
            "content_base64": ...}`` dicts (required docs from requirements)
        """
        payload: Dict[str, Any] = {
            "name": name,
            "country": country,
            "purpose": purpose,
            "sample_message": sample_message,
        }
        if documents:
            payload["documents"] = [
                d if isinstance(d, dict) else d.__dict__ if hasattr(d, "__dict__") else dict(d)
                for d in documents
            ]
        data = self._transport.request("POST", "/sender-ids", json_body=payload)
        return SenderID.from_dict(data)

    def get(self, sender_id: str) -> SenderID:
        """Fetch a single Sender ID by ID.

        Auth: JWT or API Key
        """
        data = self._transport.request("GET", f"/sender-ids/{sender_id}")
        return SenderID.from_dict(data)

    def set_default(self, sender_id: str) -> SenderID:
        """Set an approved account sender ID as the default.

        Auth: JWT or API Key
        """
        data = self._transport.request(
            "PUT", "/sender-ids/default", json_body={"sender_id": sender_id}
        )
        return SenderID.from_dict(data) if isinstance(data, dict) else SenderID(
            id=sender_id, name="", country="", purpose="", sample_message="",
            status="", is_usable=False, is_default=True,
        )
