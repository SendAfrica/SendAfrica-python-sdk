# `sendafrica/utils/`

Dependency-free helpers used by `resources/*.py` to validate and normalize
input *before* a network call is made. Everything here is pure — no
`self._transport`, no I/O — which is exactly why `tests/test_local.py` can
exercise all of it without mocking HTTP at all.

## `phone.py`

- `normalize_phone(raw, *, default_country_code="255")` — converts any of
  `0712345678` / `712345678` / `255712345678` / `+255712345678` /
  `+255 712 345 678` to E.164 (`+255712345678`). Raises
  `InvalidPhoneError` if the result isn't 9–15 digits after the `+`.
- `is_valid_tz_mobile(raw)` — `normalize_phone()` plus a check that the
  local part matches `^(6|7)\d{8}$` (Tanzanian mobile prefixes: Vodacom,
  Tigo/Mixx, Airtel, Halotel, TTCL ranges).
- Deliberately permissive beyond Tanzania: any digit string of plausible
  length that already has a country code normalizes fine — the SDK
  doesn't hard-reject non-TZ numbers, since the API's own validator
  (`internal/validator` in the Go repo) is the actual source of truth. The
  local check exists to fail fast on typos, not to be a complete phone
  number database.

## `sms.py`

- `analyze_sms(text)` → `SMSAnalysis(encoding, characters, parts, credits)`.
- Mirrors real telco segmentation rules: GSM-7 (basic Latin + a limited
  symbol set, see `_GSM7_BASIC`) is 160 chars for a single segment, 153
  when concatenated across multiple segments; anything outside that set
  (emoji, several accented characters) forces UCS-2, which is 70/67.
- `credits` assumes 1 credit per segment — a reasonable estimate matching
  typical SMS aggregator billing, but treat it as **estimate only** for
  UI display. The authoritative number is `credits_used` on the response
  from `client.sms.send()`, computed server-side.
- If SendAfrica's actual GSM-7 character set or credit pricing ever
  diverges from this table, update `_GSM7_BASIC`/the limits here — this
  is the only place segmentation logic lives.

## `validators.py`

- `require(value, field_name)` — raises `ValidationError` if `value` is
  `None` or a blank string. Used for required-string fields across
  resources (`message`, `provider`, etc.) so errors happen before a
  request is built, with a field name in the message.
- `validate_sender_id(sender)` — enforces the 11-character GSM
  alphanumeric sender ID cap (`MAX_SENDER_ID_LENGTH`). Returns `None` for
  `None`/blank input (sender ID is optional), so callers can do
  `if sender: payload["from"] = sender` without a separate `is None` check.
- `validate_positive_amount(amount, field_name="amount")` — rejects
  `None` or <= 0. Note this does **not** enforce integer-ness; `payments.py`
  is responsible for casting to `int` before it hits the wire (see
  `resources/README.md`).

## Adding a new validator

Keep it dependency-free and side-effect-free (no logging, no network, no
mutation of shared state) — the whole point of this package is that it can
be unit-tested without any mocking, and that resources can call it
speculatively (e.g. to fail fast) without worrying about what it might do
besides raise or return.
