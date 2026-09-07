# `sendafrica/resources/`

One module per API surface the SDK wraps. Each class takes a transport
(`HTTPTransport` or `AsyncHTTPTransport` from `sendafrica/http.py`) in its
constructor and calls `self._transport.request(method, path, ...)` —
resources never touch `requests`/`httpx` directly, and never see the raw
`{success, data, error, ...}` envelope (the transport unwraps `data` before
a resource ever sees it — see `http.py`'s `_handle_response`).

This is the layer to read if you want to know *exactly* what request a
client method sends, or add a new endpoint wrapper. For usage examples and
the request/response shapes, see the [root README](../../README.md#resources)
— this file covers implementation notes that don't belong in user-facing
docs.

## `sms.py` — `SMSResource`

- `send()` validates `message` is non-empty and `sender` is <= 11 chars
  *locally*, and normalizes `to` to E.164, all before any network call —
  bad input never reaches the wire. The wire field for the sender ID is
  `from`, not `sender` (`sender` is just this SDK's kwarg name — don't
  rename the payload key back if you touch this file, it must match the
  Go API's `SendSMSRequest.From` field).
- `send_many()` is a client-side loop over `send()`, not a call to the
  server's native `POST /v1/sms/bulk`. It exists to give per-message
  success/failure without aborting the whole batch, with a client-side
  `rate_limit_per_sec` throttle. For server-side bulk (single round trip,
  max 100 recipients), use `bulk()` instead.
- `bulk()` calls `POST /v1/sms/bulk` directly. The API caps recipients at
  100 (`MaxBulkRecipients` in `apps/sms/models.go`). Validated locally
  before the network call. Returns `BulkSendResult` with per-recipient
  outcomes.
- `logs()` calls `GET /v1/sms/logs` with `page`/`per_page`/`status`/`search`/
  `date_from` query params. The response is paginated with `items`/`total`/
  `page`/`per_page`/`total_pages`.
- `analyze()` is pure local computation (`utils/sms.py`) — no transport
  involved at all. It estimates GSM-7 septet counts (with 2-septet extended
  chars and smart-punctuation normalization) or UCS-2 UTF-16 code units.

## `rates.py` — `RatesResource`

- Wraps the public rate card endpoints `GET /v1/rates` and
  `GET /v1/rates/{country}`. No authentication is required, but the transport
  attaches credentials anyway — the API safely ignores them for public routes.
- `list()` returns `List[RateInfo]`. `get(country)` accepts an ISO2 code or
  country name (case-insensitive).
- The `provider_bulk_sms` field on `RateInfo` is additive reference data
  from Africa's Talking's public pricing — it does not replace the customer
  `rate_tzs` price.

## `senderids.py` — `SenderIDsResource`

- Wraps the developer-facing Sender ID endpoints under `/v1/sender-ids`:
  `GET /requirements`, `GET /usable`, `GET /` (list), `POST /` (create),
  `GET /{id}`.
- **Admin endpoints are intentionally NOT wrapped.** All routes under
  `/v1/admin/sender-ids/*` require `AdminJWTAuth` and are excluded from this
  developer SDK. See `apps/senderid/routes.go` `RegisterAdminRoutes` to
  confirm which are admin-only.
- `requirements()` proxies Swala eligibility and document rules, cached
  server-side for 1 hour. The response shape is proxied verbatim.
- `create()` requires `name`, `country`, `purpose`, `sample_message`, and
  optionally `documents` (list of dicts with `requirement_uid`, `filename`,
  `content_base64`). Registration is free — no credits are charged.
- `documents` items are passed through as-is to the API. The SDK does not
  do base64 encoding — callers must encode file contents themselves to keep
  the resource layer transport-independent.

## `credits.py` — `CreditsResource`

- `history()` paginates with `page`/`per_page` because that's what
  `GET /v1/credits/history` actually accepts — **do not** change this back
  to cursor-based (`limit`/`starting_after`) pagination without checking
  `apps/credits/handler.go` in the API repo; an earlier version of this
  SDK made exactly that mistake.
- Response unwrapping: the transport already strips the outer envelope, so
  `data` here is `{items, total, page, per_page, total_pages}` directly —
  `data.get("items", [])` is intentional defensive coding, not dead code.

## `payments.py` — `PaymentsResource`

- Wraps the **voucher** (pay-as-you-go) endpoints —
  `POST /v1/vouchers/` and `GET /v1/vouchers/rate` — not the fixed-package
  `POST /v1/payments/` endpoint. That endpoint still exists API-side; this
  SDK just doesn't wrap it (see the root README's Roadmap for the
  reasoning).
- `create()` casts `amount` to `int` before sending — the Go field is
  `int64`, and `encoding/json` rejects a JSON number with a decimal point
  (e.g. `20000.0`) when decoding into an `int64` field. If you add a new
  amount-bearing field here, cast it too rather than trusting the caller
  passed an `int`.
- `rate()` fetches the tiered TZS-per-credit pricing schedule from
  `GET /v1/vouchers/rate`. Useful for displaying pricing or validating an
  amount client-side before calling `create()`. Returns a `VoucherRate`
  dataclass with `min_amount_tzs` and a list of `RateTier` objects.
- No `get()`/`list()`: those routes are admin-JWT-only
  (`apps/payments` `RegisterAdminRoutes` in the Go API, gated on
  `is_admin=true`), unreachable with an API key. Don't re-add them without
  first confirming the API actually exposes an API-key-auth equivalent.

## `webhooks.py` — `WebhooksResource`

- **Speculative** — see the module docstring and the root README's
  Webhooks section. There is currently no SendAfrica feature that forwards
  signed events to a customer endpoint; this resource is ready for when
  that ships, not a wrapper around something live today.
- Signature check uses `hmac.compare_digest`, not `==` — keep it that way,
  it's the whole point of the check (constant-time comparison to avoid a
  timing side-channel).

## Adding a new resource

1. Confirm the route actually exists and check its exact auth requirement
   (`JWTAuth`, `APIKeyAuth`, or `JWTOrAPIKeyAuth`) directly in the Go API's
   `apps/*/routes.go` and `cmd/api/main.go` — don't trust `API_REFERENCE.md`
   alone, it has lagged the code more than once (see project memory /
   commit history if you have access to it).
2. Add a dataclass to `sendafrica/models.py` matching the *actual* JSON
   response fields (check the Go handler's response struct, not just the
   docs).
3. Add the resource class here, export it from `resources/__init__.py`,
   and wire it into both `SendAfrica.__init__` and
   `AsyncSendAfrica.__init__` in `sendafrica/client.py` (both — it's easy
   to update one and forget the other).
4. Add a `responses`-mocked test exercising the full envelope shape, not
   just the local pure-Python helpers — see `tests/README.md`.
