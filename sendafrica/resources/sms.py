"""SMS resource: client.sms.*"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from ..models import BulkSMSResult, SMSResult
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
            payload["sender"] = sender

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

    def analyze(self, message: str) -> SMSAnalysis:
        """Local-only helper — no network call. Estimates encoding, part
        count, and credit cost before you send."""
        return analyze_sms(message)
