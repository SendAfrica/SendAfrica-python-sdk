"""SendAfrica Python SDK.

    from sendafrica import SendAfrica

    client = SendAfrica(api_key="SA-xxxxx")
    result = client.sms.send(to="0712345678", message="Welcome to SendAfrica")
"""

from .client import AsyncSendAfrica, SendAfrica
from .exceptions import (
    APIConnectionError,
    AuthenticationError,
    InsufficientCreditsError,
    InvalidPhoneError,
    NotFoundError,
    RateLimitError,
    SendAfricaError,
    ServerError,
    ValidationError,
    WebhookSignatureError,
)
from .models import (
    BulkSMSResult,
    CreditBalance,
    CreditTransaction,
    Payment,
    RateTier,
    SMSResult,
    VoucherRate,
    WebhookEvent,
)

__version__ = "1.0.0"

__all__ = [
    "SendAfrica",
    "AsyncSendAfrica",
    "__version__",
    # exceptions
    "SendAfricaError",
    "AuthenticationError",
    "ValidationError",
    "InvalidPhoneError",
    "InsufficientCreditsError",
    "RateLimitError",
    "NotFoundError",
    "ServerError",
    "APIConnectionError",
    "WebhookSignatureError",
    # models
    "SMSResult",
    "BulkSMSResult",
    "CreditBalance",
    "CreditTransaction",
    "Payment",
    "RateTier",
    "VoucherRate",
    "WebhookEvent",
]
