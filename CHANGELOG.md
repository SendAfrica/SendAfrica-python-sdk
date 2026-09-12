# Changelog

All notable changes to the SendAfrica Python SDK are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] — 2026-09-07

### Added

- **Sender IDs resource** (`client.sender_ids`) — full lifecycle management
  of registered Sender IDs:
  - `requirements()` — fetch SwalaSMS eligibility, document requirements, and
    naming rules (`GET /v1/sender-ids/requirements`)
  - `usable(provider=None)` — list all sender IDs available for sending,
    including system defaults (`GET /v1/sender-ids/usable`)
  - `list()` — list sender IDs registered by the authenticated account
    (`GET /v1/sender-ids`)
  - `create(name, country, purpose, sample_message, documents)` — submit a
    new Sender ID registration request (`POST /v1/sender-ids`)
  - `get(sender_id)` — fetch a single Sender ID by ID
    (`GET /v1/sender-ids/{id}`)

- **Rates resource** (`client.rates`) — public international SMS rate card:
  - `list()` — fetch all supported destinations with per-part pricing
    (`GET /v1/rates`)
  - `get(country)` — fetch the rate for a single country by ISO2 code or
    name, case-insensitive (`GET /v1/rates/{country}`)

- **SMS bulk send** — `client.sms.bulk(to, message, *, sender=None)` calls
  the server-side `POST /v1/sms/bulk` endpoint for a single round-trip bulk
  send (max 100 recipients, per-recipient failure reporting)

- **SMS message logs** — `client.sms.logs(*, page, per_page, status, search,
  date_from)` calls `GET /v1/sms/logs` with pagination and status filtering

- **New model dataclasses**:
  - `SenderID`, `SenderIDDocument`, `SenderIDEligibility`,
    `SenderIDCountry`, `SenderIDDocumentRequirement`, `SenderIDRules`,
    `SenderIDRequirements`, `UsableSenderID`
  - `RateInfo`, `ProviderBulkSMSRate`, `ProviderOperatorRate`
  - `MessageLog`, `MessageLogListResponse`
  - `BulkSendResult`, `BulkSMSRecipient`

- **CLI expansion**: `sendafrica sms logs`, `sendafrica rates`,
  `sendafrica sender-ids list`, `sendafrica sender-ids requirements`,
  `sendafrica sender-ids usable`

- **Test suite**: 19 new resource-level tests (`test_resources.py`) using `responses`
  mocks with the full API envelope, plus 6 new SMS analysis tests

- **`SMSAnalysis` gains a `septets` field** — the raw septet/UTF-16 code-unit
  count underlying the part calculation

### Changed

- **Authentication header**: API keys are now sent via the `X-API-Key` header
  (the documented developer format). The `Authorization: Bearer` header is
  still sent as a backward-compatible fallback for keys issued before the
  `SA-` prefix era. User-Agent updated to `sendafrica-python/1.1`

- **SMS encoding analysis accuracy** (`utils/sms.py`):
  - GSM-03.38 extended characters (`{`, `}`, `[`, `]`, `^`, `~`, `|`, `\`)
    now correctly count as 2 septets each (escape prefix) instead of being
    classified as UCS-2
  - UCS-2 messages now count UTF-16 code units (not Python code points),
    fixing undercounting of supplementary-plane characters (emoji)
  - Smart punctuation (`\u2018`, `\u2019`, `\u201c`, `\u201d`, `\u2013`,
    `\u2014`, `\u2026`, etc.) is normalized to GSM-7 equivalents to match the
    server-side normalization that happens before counting and submission

- README updated with full documentation for all new resources and methods;
  Project Layout and Roadmap sections updated

### Security

- Admin-only endpoints (`/v1/admin/*`) and JWT-only credential lifecycle
  endpoints are intentionally **not** exposed in this developer SDK
- No secrets, admin tokens, or provider webhook endpoints are reachable
  through the SDK's public API surface

## [1.0.1] — 2026-07-18

### Added

- Initial public release
- `SendAfrica` and `AsyncSendAfrica` clients
- SMS: `send`, `send_many`, `analyze`
- Credits: `balance`, `history`
- Payments (voucher-based): `create`, `rate`
- Webhooks: `parse` (speculative, pending server-side feature)
- CLI: `balance`, `sms send`
- Full exception hierarchy (`SendAfricaError` → subtypes)
- Phone normalization to E.164
- Retry/backoff with `Retry-After` support
- `pytest`-compatible local test suite

[1.1.0]: https://github.com/SendAfrica/Python-SDK/releases/tag/v1.1.0
[1.0.1]: https://github.com/SendAfrica/Python-SDK/releases/tag/v1.0.1
## 1.2.0

- Added sender-ID default selection via `sender_ids.set_default()`.
- Added declared-payer voucher OTP send/verify methods.
- Added card billing payload support to voucher top-ups.
- Added the current flat `rate_tzs_per_credit` voucher-rate field.
- Updated SDK version metadata to 1.2.0.
