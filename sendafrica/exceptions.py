"""SendAfrica SDK exception hierarchy.

All SDK errors inherit from SendAfricaError so callers can do:

    try:
        client.sms.send(...)
    except SendAfricaError as e:
        ...

or catch a specific subtype for finer-grained handling.
"""

from __future__ import annotations

from typing import Any, Optional


class SendAfricaError(Exception):
    """Base class for all SendAfrica SDK errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        request_id: Optional[str] = None,
        response_body: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.request_id = request_id
        self.response_body = response_body

    def __str__(self) -> str:
        parts = [self.message]
        if self.status_code is not None:
            parts.append(f"(status={self.status_code})")
        if self.request_id:
            parts.append(f"(request_id={self.request_id})")
        return " ".join(parts)


class AuthenticationError(SendAfricaError):
    """Raised for invalid/missing API keys (HTTP 401)."""


class ValidationError(SendAfricaError):
    """Raised when the API rejects the payload as invalid (HTTP 400/422)."""


class InvalidPhoneError(ValidationError):
    """Raised when a phone number fails local or server-side validation."""


class InsufficientCreditsError(SendAfricaError):
    """Raised when the account does not have enough SMS credits (HTTP 402)."""


class RateLimitError(SendAfricaError):
    """Raised when the caller has been rate limited (HTTP 429)."""

    def __init__(self, message: str, *, retry_after: Optional[float] = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class NotFoundError(SendAfricaError):
    """Raised when a resource (payment, package, message) does not exist (HTTP 404)."""


class ServerError(SendAfricaError):
    """Raised for 5xx responses from the SendAfrica API."""


class APIConnectionError(SendAfricaError):
    """Raised for network-level failures (timeouts, DNS, connection refused)."""


class WebhookSignatureError(SendAfricaError):
    """Raised when an incoming webhook payload fails signature verification."""


# HTTP status code -> exception class, used by http.py to translate responses.
STATUS_CODE_MAP = {
    400: ValidationError,
    401: AuthenticationError,
    402: InsufficientCreditsError,
    404: NotFoundError,
    422: ValidationError,
    429: RateLimitError,
}


def error_for_status(status_code: int) -> type:
    """Return the exception class for an HTTP status code, defaulting by range."""
    if status_code in STATUS_CODE_MAP:
        return STATUS_CODE_MAP[status_code]
    if 500 <= status_code < 600:
        return ServerError
    return SendAfricaError
