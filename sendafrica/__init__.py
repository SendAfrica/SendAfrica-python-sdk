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
    BulkSMSRecipient,
    BulkSendResult,
    BulkSMSResult,
    CreditBalance,
    CreditTransaction,
    MessageLog,
    MessageLogListResponse,
    Payment,
    ProviderBulkSMSRate,
    ProviderOperatorRate,
    RateInfo,
    RateTier,
    SMSResult,
    SenderID,
    SenderIDDocument,
    SenderIDDocumentRequirement,
    SenderIDEligibility,
    SenderIDRules,
    SenderIDRequirements,
    UsableSenderID,
    VoucherRate,
    WebhookEvent,
)
from .utils.sms import SMSAnalysis

__version__ = "1.1.0"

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
    "SMSAnalysis",
    "CreditBalance",
    "CreditTransaction",
    "Payment",
    "RateTier",
    "VoucherRate",
    "WebhookEvent",
    "SenderID",
    "SenderIDDocument",
    "SenderIDDocumentRequirement",
    "SenderIDEligibility",
    "SenderIDRules",
    "SenderIDRequirements",
    "UsableSenderID",
    "RateInfo",
    "ProviderBulkSMSRate",
    "ProviderOperatorRate",
    "MessageLog",
    "MessageLogListResponse",
    "BulkSMSRecipient",
    "BulkSendResult",
]
