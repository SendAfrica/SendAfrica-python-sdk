"""Phone number validation and normalization.

Focused on Tanzanian mobile numbers (SendAfrica's primary market) but
accepts any number that can be normalized to E.164.
"""

from __future__ import annotations

import re

from ..exceptions import InvalidPhoneError

# Tanzanian mobile prefixes after the leading 0 is stripped (e.g. "712345678").
# Covers Vodacom, Tigo/Mixx, Airtel, Halotel, TTCL ranges in common use.
_TZ_MOBILE_PREFIX = re.compile(r"^(6|7)\d{8}$")
_COUNTRY_CODE = "255"


def normalize_phone(raw: str, *, default_country_code: str = _COUNTRY_CODE) -> str:
    """Normalize a phone number to E.164 (e.g. '+255712345678').

    Accepts formats like:
        0712345678
        712345678
        255712345678
        +255712345678
        +255 712 345 678

    Raises InvalidPhoneError if the number cannot be confidently normalized.
    """
    if not raw or not isinstance(raw, str):
        raise InvalidPhoneError(f"Phone number must be a non-empty string, got {raw!r}")

    digits = re.sub(r"[^\d+]", "", raw.strip())

    if digits.startswith("+"):
        candidate = digits[1:]
    elif digits.startswith("00"):
        candidate = digits[2:]
    elif digits.startswith("0"):
        candidate = default_country_code + digits[1:]
    elif digits.startswith(default_country_code):
        candidate = digits
    elif _TZ_MOBILE_PREFIX.match(digits):
        candidate = default_country_code + digits
    else:
        candidate = digits

    if not candidate.isdigit() or not (9 <= len(candidate) <= 15):
        raise InvalidPhoneError(f"'{raw}' is not a valid phone number")

    return f"+{candidate}"


def is_valid_tz_mobile(raw: str) -> bool:
    """Return True if raw normalizes to a plausible Tanzanian mobile number."""
    try:
        normalized = normalize_phone(raw)
    except InvalidPhoneError:
        return False
    if not normalized.startswith(f"+{_COUNTRY_CODE}"):
        return False
    local_part = normalized[len(f"+{_COUNTRY_CODE}"):]
    return bool(_TZ_MOBILE_PREFIX.match(local_part))
