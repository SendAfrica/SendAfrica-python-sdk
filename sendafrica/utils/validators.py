"""Small, dependency-free validators shared across resources."""

from __future__ import annotations

from typing import Optional

from ..exceptions import ValidationError

MAX_SENDER_ID_LENGTH = 11  # GSM alphanumeric sender ID cap used by most aggregators


def require(value, field_name: str):
    """Raise ValidationError if value is None or an empty string."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"'{field_name}' is required")
    return value


def validate_sender_id(sender: Optional[str]) -> Optional[str]:
    if sender is None:
        return None
    sender = sender.strip()
    if not sender:
        return None
    if len(sender) > MAX_SENDER_ID_LENGTH:
        raise ValidationError(
            f"sender id '{sender}' exceeds {MAX_SENDER_ID_LENGTH} characters"
        )
    return sender


def validate_positive_amount(amount, field_name: str = "amount") -> float:
    if amount is None or amount <= 0:
        raise ValidationError(f"'{field_name}' must be a positive number")
    return amount
