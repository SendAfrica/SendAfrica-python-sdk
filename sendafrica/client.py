"""SendAfrica(...) — the main entry point of the SDK."""

from __future__ import annotations

from typing import Optional

from .auth import resolve_api_key
from .http import DEFAULT_BASE_URL, DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, AsyncHTTPTransport, HTTPTransport
from .resources import CreditsResource, PaymentsResource, RatesResource, SMSResource, SenderIDsResource, WebhooksResource


class SendAfrica:
    """Synchronous SendAfrica client.

    Example:
        client = SendAfrica(api_key="SA-xxxxx")
        result = client.sms.send(to="0712345678", message="Welcome to SendAfrica")
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        environment: str = "production",
        debug: bool = False,
        webhook_secret: Optional[str] = None,
    ) -> None:
        resolved_key = resolve_api_key(api_key)
        self.environment = environment
        self._transport = HTTPTransport(
            resolved_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            debug=debug,
        )

        self.sms = SMSResource(self._transport)
        self.credits = CreditsResource(self._transport)
        self.payments = PaymentsResource(self._transport)
        self.webhooks = WebhooksResource(self._transport, webhook_secret=webhook_secret)
        self.rates = RatesResource(self._transport)
        self.sender_ids = SenderIDsResource(self._transport)

    def __repr__(self) -> str:
        return f"<SendAfrica environment={self.environment!r}>"


class AsyncSendAfrica:
    """Async SendAfrica client, same resource API as SendAfrica but awaitable.

    Example (FastAPI):
        client = AsyncSendAfrica(api_key="SA-xxxxx")
        result = await client.sms.send(to="0712345678", message="Hello")
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        environment: str = "production",
        debug: bool = False,
        webhook_secret: Optional[str] = None,
    ) -> None:
        resolved_key = resolve_api_key(api_key)
        self.environment = environment
        self._transport = AsyncHTTPTransport(
            resolved_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            debug=debug,
        )

        # Async resources share the same resource classes; SMSResource etc.
        # call `self._transport.request(...)` which is awaitable on
        # AsyncHTTPTransport, so `await client.sms.send(...)` works as long
        # as callers await the resource methods. See resources/*.py — Phase 1
        # resources are written for the sync transport; async resource
        # wrappers are added in Phase 2 (see project notes).
        self.sms = SMSResource(self._transport)
        self.credits = CreditsResource(self._transport)
        self.payments = PaymentsResource(self._transport)
        self.webhooks = WebhooksResource(self._transport, webhook_secret=webhook_secret)
        self.rates = RatesResource(self._transport)
        self.sender_ids = SenderIDsResource(self._transport)

    async def aclose(self) -> None:
        await self._transport.aclose()

    def __repr__(self) -> str:
        return f"<AsyncSendAfrica environment={self.environment!r}>"
