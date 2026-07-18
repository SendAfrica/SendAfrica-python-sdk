# `tests/`

## What's covered today

`test_local.py` covers the dependency-free local layer only: phone
normalization (`utils/phone.py`), SMS segmentation/credit estimation
(`utils/sms.py`), input validators (`utils/validators.py`), and the
HTTP-status → exception mapping (`exceptions.error_for_status`). None of
it makes a network call or mocks one.

```bash
pip install -e ".[dev,async]"
pytest -q
```

## What's *not* covered (yet)

There is currently no test that exercises `HTTPTransport`/
`AsyncHTTPTransport` or a `resources/*.py` class against a mocked HTTP
response. This is a real gap, not a stylistic choice — it's exactly how a
past version of this SDK shipped with every resource call broken (the
transport wasn't unwrapping the API's response envelope, but nothing
caught it because nothing ever sent a resource class a realistic mocked
response). If you touch `http.py` or any `resources/*.py` file, add a test
here using `responses` (already a `dev` extra) rather than relying on
`test_local.py`'s coverage to save you — it can't, by construction.

### Envelope shape to mock

Every real SendAfrica response looks like this — mock exactly this shape,
not a bare object, or you won't catch envelope-unwrapping regressions:

```python
import responses
from sendafrica import SendAfrica

@responses.activate
def test_sms_send():
    responses.add(
        responses.POST, "https://api.sendafrica.online/v1/sms",
        json={
            "success": True,
            "data": {"message_id": "SA-...", "status": "Success", "credits_used": 1},
            "error": None,
            "request_id": "r1",
            "timestamp": "2026-07-18T00:00:00Z",
        },
        status=200,
    )
    client = SendAfrica(api_key="SA-test")
    result = client.sms.send(to="0712345678", message="hi")
    assert result.message_id == "SA-..."
```

For an error case, mock the error envelope shape instead
(`{"success": false, "error": {"code": "...", "message": "...", "details": null}}`)
— asserting on `str(exc)` catches regressions in the message-extraction
logic in `http.py`'s `_error_message`.

## Adding tests for a new resource

Follow the pattern above: one `responses`-mocked success case and one
error case per new method, plus any pure-local validation the method does
before the network call (add those to `test_local.py` instead, since they
don't need HTTP mocking at all).
