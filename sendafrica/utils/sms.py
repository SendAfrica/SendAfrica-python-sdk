"""SMS text analysis: encoding detection, character count, part/credit estimation.

Mirrors real telco billing behavior:
- GSM-7 (basic Latin + limited symbols): 160 chars/segment, 153 when concatenated.
- UCS-2 (anything outside GSM-7, e.g. emoji, most Swahili diacritics are fine but
  emoji/accents force this): 70 chars/segment, 67 when concatenated.
"""

from __future__ import annotations

from dataclasses import dataclass

# GSM 03.38 basic character set (simplified — covers the common case).
_GSM7_BASIC = (
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\x1bÆæßÉ"
    " !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§"
    "¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
_GSM7_SET = set(_GSM7_BASIC)

_GSM7_SINGLE_LIMIT = 160
_GSM7_CONCAT_LIMIT = 153
_UCS2_SINGLE_LIMIT = 70
_UCS2_CONCAT_LIMIT = 67


@dataclass
class SMSAnalysis:
    encoding: str  # "GSM-7" or "UCS-2"
    characters: int
    parts: int
    credits: int


def _is_gsm7(text: str) -> bool:
    return all(ch in _GSM7_SET for ch in text)


def analyze_sms(text: str) -> SMSAnalysis:
    """Analyze an SMS body and estimate encoding, segment count, and credit cost.

    Credit cost is assumed to be 1 credit per segment/part, matching
    standard SMS aggregator billing. Adjust if SendAfrica's pricing differs.
    """
    length = len(text)
    if _is_gsm7(text):
        encoding = "GSM-7"
        single_limit, concat_limit = _GSM7_SINGLE_LIMIT, _GSM7_CONCAT_LIMIT
    else:
        encoding = "UCS-2"
        single_limit, concat_limit = _UCS2_SINGLE_LIMIT, _UCS2_CONCAT_LIMIT

    if length == 0:
        parts = 0
    elif length <= single_limit:
        parts = 1
    else:
        parts = -(-length // concat_limit)  # ceil division

    return SMSAnalysis(
        encoding=encoding,
        characters=length,
        parts=max(parts, 1) if length > 0 else 0,
        credits=max(parts, 1) if length > 0 else 0,
    )
