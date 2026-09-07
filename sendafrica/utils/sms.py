"""SMS text analysis: encoding detection, character count, part/credit estimation.

Mirrors real telco billing behavior per the SendAfrica API v2.0 spec:

- GSM-03.38 (basic Latin + limited symbols): 160 septets/segment,
  153 when concatenated. Extended characters (e.g. ``{``, ``}``, ``[``,
  ``]``, ``^``, ``~``, ``|``, ``\\``) cost 2 septets each because they
  require the escape prefix (0x1B).
- UCS-2 (Unicode outside GSM-03.38): counted in UTF-16 code units, not
  code points. One message uses up to 70 units; multipart messages use
  67 units per part. Supplementary-plane characters (emoji) consume
  two UTF-16 code units.

Smart punctuation ('\\u2018', '\\u2019', '\\u201c', '\\u201d', '\\u2013',
'\\u2014', '\\u2026', etc.) is normalized to GSM-7 equivalents to match
the server-side normalization that happens before counting and submission.

.. note::
    This is a client-side *estimate*. The server performs the authoritative
    part/credit calculation. Always rely on ``SMSResult.credits_used`` from
    ``client.sms.send()`` for the exact count.
"""

from __future__ import annotations

from dataclasses import dataclass

# GSM 03.38 basic character set (covers the common case).
_GSM7_BASIC = (
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞ\x1bÆæßÉ"
    " !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§"
    "¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
_GSM7_SET = set(_GSM7_BASIC)

# GSM 03.38 extension character set — each requires an escape prefix (0x1B),
# so it counts as 2 septets instead of 1.
_GSM7_EXTENDED = {"^", "\\", "{", "}", "[", "]", "~", "|"}

# Smart punctuation that the server normalizes to GSM-7 equivalents before
# counting and submission. Mapping matches the server-side normalization.
# Uses maketrans so str.translate receives integer-keyed mappings.
_SMART_PUNCTUATION = str.maketrans({
    "\u2018": "'",   # left single quote → straight quote
    "\u2019": "'",   # right single quote → straight quote
    "\u201a": ",",   # single low-9 quote → comma
    "\u201b": "'",   # single high-reversed-9 quote → straight quote
    "\u201c": '"',   # left double quote → straight double quote
    "\u201d": '"',   # right double quote → straight double quote
    "\u2013": "-",   # en-dash → hyphen-minus
    "\u2014": "-",   # em-dash → hyphen-minus
    "\u2026": "...", # ellipsis → three dots
    "\u00a0": " ",   # non-breaking space → regular space
    "\u2022": "*",   # bullet → asterisk
})

_GSM7_SINGLE_LIMIT = 160
_GSM7_CONCAT_LIMIT = 153
_UCS2_SINGLE_LIMIT = 70
_UCS2_CONCAT_LIMIT = 67


@dataclass
class SMSAnalysis:
    encoding: str  # "GSM-7" or "UCS-2"
    characters: int
    septets: int  # GSM-7: count of septets; UCS-2: count of UTF-16 code units
    parts: int
    credits: int


def _normalize_smart_punct(text: str) -> str:
    """Normalize smart punctuation to its GSM-7-compatible equivalent."""
    return text.translate(_SMART_PUNCTUATION)


def _count_gsm7_septets(text: str) -> int:
    """Count septets for GSM-7, accounting for 2-septet extended characters."""
    normalized = _normalize_smart_punct(text)
    return sum(2 if ch in _GSM7_EXTENDED else 1 for ch in normalized)


def _count_ucs2_units(text: str) -> int:
    """Count UTF-16 code units (supplementary-plane chars = 2 units)."""
    return len(text.encode("utf-16-le")) // 2


def _is_gsm7(text: str) -> bool:
    normalized = _normalize_smart_punct(text)
    return all(ch in _GSM7_SET or ch in _GSM7_EXTENDED for ch in normalized)


def analyze_sms(text: str) -> SMSAnalysis:
    """Analyze an SMS body and estimate encoding, segment count, and credit cost.

    Credit cost is assumed to be 1 credit per segment/part, matching
    standard SMS aggregator billing.

    Returns an :class:`SMSAnalysis` with ``encoding``, ``characters``,
    ``septets``, ``parts``, and ``credits``.

    For multi-segment messages, the per-segment limit drops (153 for
    GSM-7, 67 for UCS-2) because each segment reserves space for a
    concatenation reference.
    """
    length = len(text)
    if length == 0:
        return SMSAnalysis(
            encoding="GSM-7",
            characters=0,
            septets=0,
            parts=0,
            credits=0,
        )

    if _is_gsm7(text):
        encoding = "GSM-7"
        septets = _count_gsm7_septets(text)
        single_limit = _GSM7_SINGLE_LIMIT
        concat_limit = _GSM7_CONCAT_LIMIT
    else:
        encoding = "UCS-2"
        septets = _count_ucs2_units(text)
        single_limit = _UCS2_SINGLE_LIMIT
        concat_limit = _UCS2_CONCAT_LIMIT

    if septets <= single_limit:
        parts = 1
    else:
        parts = -(-septets // concat_limit)  # ceil division

    return SMSAnalysis(
        encoding=encoding,
        characters=length,
        septets=septets,
        parts=parts,
        credits=parts,
    )
