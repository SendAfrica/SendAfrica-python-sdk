# `tests/`

## What's covered today

`test_local.py` covers the dependency-free local layer: phone
normalization (`utils/phone.py`), SMS segmentation/credit estimation
(`utils/sms.py`), input validators (`utils/validators.py`), and the
HTTP-status → exception mapping (`exceptions.error_for_status`). None of
it makes a network call or mocks one.

`test_resources.py` covers the resource layer using `responses` to mock
HTTP calls against the full SendAfrica response envelope shape:
SMS send/bulk/logs, credits, payments, rates, sender IDs, and auth
header verification.

```bash
pip install -e ".[dev,async]"
pytest -q
```

## What's *not* covered (yet)

No tests for `AsyncSendAfrica` resource calls (async requires `httpx`
and an async mocking strategy). Async transport unit tests are deferred
to Phase 2.
