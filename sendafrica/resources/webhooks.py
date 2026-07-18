"""Webhooks resource: client.webhooks.*

NOTE — speculative: as of this writing the SendAfrica API has no mechanism
that forwards signed events (e.g. delivery-status changes) to a customer's
own endpoint. The only webhooks in the API today are inbound to SendAfrica
itself (Africa's Talking delivery callbacks, the Snippe payment webhook) —
neither is verified with this scheme. This resource is provided ahead of
that backend feature shipping; signature verification uses HMAC-SHA256 over
the raw body, matching the common pattern used by Stripe/most SMS
aggregators. Adjust header name/scheme once SendAfrica's outbound webhook
spec is finalized and implemented server-side.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Optional, Union

from ..exceptions import WebhookSignatureError
from ..models import WebhookEvent

SIGNATURE_HEADER = "X-SendAfrica-Signature"


class WebhooksResource:
    def __init__(self, transport, webhook_secret: Optional[str] = None) -> None:
        self._transport = transport
        self._webhook_secret = webhook_secret

    def parse(
        self,
        payload: Union[str, bytes],
        *,
        signature: Optional[str] = None,
        secret: Optional[str] = None,
    ) -> WebhookEvent:
        """Parse (and optionally verify) an incoming webhook payload.

        If a signature is provided (or was configured on the client), the
        payload is verified before parsing. Raises WebhookSignatureError on
        mismatch so callers can return 400 without processing the event.
        """
        secret = secret or self._webhook_secret
        if signature and secret:
            self._verify_signature(payload, signature, secret)

        raw = payload.decode("utf-8") if isinstance(payload, bytes) else payload
        data = json.loads(raw)
        return WebhookEvent.from_dict(data)

    def _verify_signature(self, payload: Union[str, bytes], signature: str, secret: str) -> None:
        raw = payload.encode("utf-8") if isinstance(payload, str) else payload
        expected = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise WebhookSignatureError("Webhook signature verification failed")
