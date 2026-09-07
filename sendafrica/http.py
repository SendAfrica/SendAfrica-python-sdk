"""HTTP transport layer used by SendAfrica and AsyncSendAfrica.

Kept separate from client.py so sync and async clients can share the same
retry/backoff/error-mapping rules without duplicating logic.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, Optional

import requests

from .exceptions import APIConnectionError, RateLimitError, error_for_status

DEFAULT_BASE_URL = "https://api.sendafrica.online/v1"
DEFAULT_TIMEOUT = 10
DEFAULT_MAX_RETRIES = 3
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def _error_message(payload: Any, status_code: int) -> str:
    """Extract a human-readable message from the {success, error: {code,
    message, details}} envelope every SendAfrica error response uses."""
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict) and error.get("message"):
        return error["message"]
    if isinstance(payload, dict) and isinstance(payload.get("message"), str):
        return payload["message"]
    return f"HTTP {status_code}"


class HTTPTransport:
    """Synchronous HTTP transport built on `requests`."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        debug: bool = False,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.debug = debug
        self._session = session or requests.Session()

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
            "User-Agent": "sendafrica-python/1.1",
            "X-Request-Id": str(uuid.uuid4()),
        }

    def _log(self, *parts: Any) -> None:
        if self.debug:
            print("[sendafrica]", *parts)

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = self._headers()
        attempt = 0
        last_exc: Optional[Exception] = None

        while attempt <= self.max_retries:
            attempt += 1
            self._log(f"{method} {path}", f"attempt={attempt}", f"request_id={headers['X-Request-Id']}")
            try:
                response = self._session.request(
                    method,
                    url,
                    headers=headers,
                    json=json_body,
                    params=params,
                    timeout=self.timeout,
                )
            except requests.RequestException as exc:
                last_exc = exc
                if attempt > self.max_retries:
                    raise APIConnectionError(f"Connection to SendAfrica API failed: {exc}") from exc
                self._sleep_backoff(attempt)
                continue

            self._log(f"status={response.status_code}")

            if response.status_code in _RETRYABLE_STATUS and attempt <= self.max_retries:
                retry_after = response.headers.get("Retry-After")
                if response.status_code == 429 and retry_after:
                    time.sleep(float(retry_after))
                else:
                    self._sleep_backoff(attempt)
                continue

            return self._handle_response(response)

        # Should be unreachable, but keeps type checkers happy.
        raise APIConnectionError(f"Request failed after {self.max_retries} retries: {last_exc}")

    def _sleep_backoff(self, attempt: int) -> None:
        time.sleep(min(0.5 * (2 ** (attempt - 1)), 8.0))

    def _handle_response(self, response: "requests.Response") -> Dict[str, Any]:
        request_id = response.headers.get("X-Request-Id")
        try:
            payload = response.json() if response.content else {}
        except json.JSONDecodeError:
            payload = {"message": response.text}

        if response.ok:
            # Every SendAfrica response is wrapped in the standard envelope
            # {success, data, error, meta, request_id, timestamp} — unwrap it
            # here once so resource classes work with the actual payload.
            return payload.get("data") if isinstance(payload, dict) else payload

        message = _error_message(payload, response.status_code)
        error_cls = error_for_status(response.status_code)
        if error_cls is RateLimitError:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                message,
                status_code=response.status_code,
                request_id=request_id,
                response_body=payload,
                retry_after=float(retry_after) if retry_after else None,
            )
        raise error_cls(
            message,
            status_code=response.status_code,
            request_id=request_id,
            response_body=payload,
        )


class AsyncHTTPTransport:
    """Async HTTP transport built on `httpx`, imported lazily.

    httpx is an optional dependency — only needed if you use AsyncSendAfrica.
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        debug: bool = False,
    ) -> None:
        try:
            import httpx  # noqa: F401
        except ImportError as exc:
            raise ImportError(
                "AsyncSendAfrica requires httpx. Install with: pip install sendafrica[async]"
            ) from exc

        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.debug = debug
        self._client: Optional[Any] = None

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
            "User-Agent": "sendafrica-python/1.1",
            "X-Request-Id": str(uuid.uuid4()),
        }

    def _log(self, *parts: Any) -> None:
        if self.debug:
            print("[sendafrica:async]", *parts)

    async def _get_client(self):
        import httpx

        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout)
        return self._client

    async def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        import asyncio

        import httpx

        client = await self._get_client()
        headers = self._headers()
        attempt = 0
        last_exc: Optional[Exception] = None

        while attempt <= self.max_retries:
            attempt += 1
            self._log(f"{method} {path}", f"attempt={attempt}")
            try:
                response = await client.request(
                    method, path, headers=headers, json=json_body, params=params
                )
            except httpx.RequestError as exc:
                last_exc = exc
                if attempt > self.max_retries:
                    raise APIConnectionError(f"Connection to SendAfrica API failed: {exc}") from exc
                await asyncio.sleep(min(0.5 * (2 ** (attempt - 1)), 8.0))
                continue

            if response.status_code in _RETRYABLE_STATUS and attempt <= self.max_retries:
                retry_after = response.headers.get("Retry-After")
                if response.status_code == 429 and retry_after:
                    await asyncio.sleep(float(retry_after))
                else:
                    await asyncio.sleep(min(0.5 * (2 ** (attempt - 1)), 8.0))
                continue

            return self._handle_response(response)

        raise APIConnectionError(f"Request failed after {self.max_retries} retries: {last_exc}")

    def _handle_response(self, response: Any) -> Dict[str, Any]:
        request_id = response.headers.get("X-Request-Id")
        try:
            payload = response.json() if response.content else {}
        except Exception:
            payload = {"message": response.text}

        if response.is_success:
            return payload.get("data") if isinstance(payload, dict) else payload

        message = _error_message(payload, response.status_code)
        error_cls = error_for_status(response.status_code)
        if error_cls is RateLimitError:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                message,
                status_code=response.status_code,
                request_id=request_id,
                response_body=payload,
                retry_after=float(retry_after) if retry_after else None,
            )
        raise error_cls(
            message,
            status_code=response.status_code,
            request_id=request_id,
            response_body=payload,
        )

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
