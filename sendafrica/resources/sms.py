"""SMS resource: client.sms.*"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from ..exceptions import ValidationError
from ..models import BulkSendResult, BulkSMSResult, MessageLogListResponse, SMSResult
from ..utils import SMSAnalysis, analyze_sms, normalize_phone, validate_sender_id
from ..utils.validators import require


class SMSResource:
    def __init__(self, transport) -> None:
        self._transport = transport

    def send(
        self,
        to: str,
        message: str,
        *,
        sender: Optional[str] = None,
    ) -> SMSResult:
        """Send a single SMS. Raises InvalidPhoneError/ValidationError locally
        before making a network call, so bad input fails fast."""
        require(message, "message")
        payload: Dict[str, Any] = {
            "to": normalize_phone(to),
            "message": message,
        }
        sender = validate_sender_id(sender)
        if sender:
            payload["from"] = sender

        data = self._transport.request("POST", "/sms", json_body=payload)
        return SMSResult.from_dict(data)

    def send_many(
        self,
        messages: List[Dict[str, Any]],
        *,
        sender: Optional[str] = None,
        rate_limit_per_sec: float = 10.0,
    ) -> BulkSMSResult:
        """Send multiple SMS. Validates and normalizes each recipient locally,
        paces requests to respect rate_limit_per_sec, and collects per-message
        failures instead of aborting the whole batch."""
        result = BulkSMSResult()
        delay = 1.0 / rate_limit_per_sec if rate_limit_per_sec > 0 else 0

        for i, item in enumerate(messages):
            try:
                sent = self.send(
                    to=item["to"],
                    message=item["message"],
                    sender=item.get("sender", sender),
                )
                result.results.append(sent)
            except Exception as exc:  # noqa: BLE001 - collect and continue
                result.failed.append({"index": i, "to": item.get("to"), "error": str(exc)})

            if delay and i < len(messages) - 1:
                time.sleep(delay)

        return result

    def bulk(
        self,
        to: List[str],
        message: str,
        *,
        sender: Optional[str] = None,
    ) -> BulkSendResult:
        """Send a single message to many recipients in one API call.

        Unlike :meth:`send_many`, this hits the server-side ``POST
        /v1/sms/bulk`` endpoint — one round trip instead of N. The API
        caps recipients at 100 per request.

        Partial failures are expected and reported per recipient in
        :class:`BulkSendResult` — failed recipients are refunded
        individually server-side.
        """
        require(message, "message")
        if not to:
            raise ValidationError("'to' must contain at least one recipient")

        if len(to) > 100:
            raise ValidationError(
                f"bulk send is limited to 100 recipients, got {len(to)}"
            )

        payload: Dict[str, Any] = {
            "to": [normalize_phone(t) for t in to],
            "message": message,
        }
        sender_id = validate_sender_id(sender)
        if sender_id:
            payload["from"] = sender_id

        data = self._transport.request("POST", "/sms/bulk", json_body=payload)
        return BulkSendResult.from_dict(data)

    def logs(
        self,
        *,
        page: int = 1,
        per_page: int = 25,
        status: Optional[str] = None,
        search: Optional[str] = None,
        date_from: Optional[str] = None,
    ) -> MessageLogListResponse:
        """List sent-message log entries for the authenticated account.

        :param page: Page number (1-indexed)
        :param per_page: Items per page (max 200)
        :param status: Optional filter — ``pending``, ``sent``, ``delivered``,
            or ``failed``
        :param search: Optional substring search
        :param date_from: Optional ISO 8601 UTC datetime string
            (e.g. ``"2026-09-01T00:00:00Z"``)

        Auth: JWT or API Key
        """
        params: Dict[str, Any] = {"page": page, "per_page": per_page}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        if date_from:
            params["date_from"] = date_from

        data = self._transport.request("GET", "/sms/logs", params=params)
        return MessageLogListResponse.from_dict(data)

    def analyze(self, message: str) -> SMSAnalysis:
        """Local-only helper — no network call. Estimates encoding, part
        count, and credit cost before you send."""
        return analyze_sms(message)
