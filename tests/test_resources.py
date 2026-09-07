"""Resource-level tests using `responses` to mock HTTP calls.

Mocks the full SendAfrica response envelope shape, not bare objects,
to catch envelope-unwrapping regressions.
"""

import json

import responses

from sendafrica import SendAfrica
from sendafrica.exceptions import AuthenticationError, NotFoundError, ValidationError
from sendafrica.models import (
    BulkSMSRecipient,
    BulkSendResult,
    MessageLog,
    MessageLogListResponse,
    ProviderBulkSMSRate,
    ProviderOperatorRate,
    RateInfo,
    SenderID,
    SenderIDDocument,
    SenderIDEligibility,
    SenderIDRules,
    SenderIDRequirements,
    UsableSenderID,
)

BASE_URL = "https://api.sendafrica.online/v1"


def _envelope(data, success=True, error=None):
    return {
        "success": success,
        "data": data,
        "error": error,
        "meta": None,
        "request_id": "r-test-123",
        "timestamp": "2026-07-18T00:00:00Z",
    }


# ── SMS bulk ──────────────────────────────────────────────────────────────────


@responses.activate
def test_sms_bulk_success():
    responses.add(
        responses.POST,
        f"{BASE_URL}/sms/bulk",
        json=_envelope({
            "total": 3,
            "sent": 2,
            "failed": 1,
            "results": [
                {"to": "+255711111111", "status": "sent", "message_id": "SA-001", "credits_used": 1},
                {"to": "+255722222222", "status": "sent", "message_id": "SA-002", "credits_used": 1},
                {"to": "+255733333333", "status": "failed", "error": "Invalid phone"},
            ],
        }),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    result = client.sms.bulk(
        to=["0711111111", "0722222222", "0733333333"],
        message="Hello bulk!",
    )

    assert isinstance(result, BulkSendResult)
    assert result.total == 3
    assert result.sent == 2
    assert result.failed == 1
    assert len(result.results) == 3
    assert isinstance(result.results[0], BulkSMSRecipient)
    assert result.results[0].message_id == "SA-001"
    assert result.results[2].error == "Invalid phone"


def test_sms_bulk_empty_recipients():
    client = SendAfrica(api_key="SA-test")
    try:
        client.sms.bulk(to=[], message="hi")
        assert False, "Should have raised"
    except ValidationError as e:
        assert "at least one recipient" in str(e)


def test_sms_bulk_too_many_recipients():
    client = SendAfrica(api_key="SA-test")
    try:
        client.sms.bulk(to=["0712345678"] * 101, message="hi")
        assert False, "Should have raised"
    except ValidationError as e:
        assert "100" in str(e)


# ── SMS logs ──────────────────────────────────────────────────────────────────


@responses.activate
def test_sms_logs_success():
    responses.add(
        responses.GET,
        f"{BASE_URL}/sms/logs",
        json=_envelope({
            "items": [
                {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "account_id": "acc-001",
                    "to_phone": "+255712345678",
                    "from_id": "BRAND",
                    "message": "Hello!",
                    "status": "delivered",
                    "sms_parts": 1,
                    "credits_used": 1,
                    "credits_reserved": 0,
                    "is_international": False,
                    "created_at": "2026-07-18T10:00:00Z",
                    "updated_at": "2026-07-18T10:00:03Z",
                    "sent_at": "2026-07-18T10:00:00Z",
                    "delivered_at": "2026-07-18T10:00:03Z",
                    "platform": "api",
                },
            ],
            "total": 1,
            "page": 1,
            "per_page": 25,
            "total_pages": 1,
        }),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    result = client.sms.logs(status="delivered", per_page=25)

    assert isinstance(result, MessageLogListResponse)
    assert result.total == 1
    assert result.total_pages == 1
    assert len(result.items) == 1
    log = result.items[0]
    assert isinstance(log, MessageLog)
    assert log.id == "550e8400-e29b-41d4-a716-446655440000"
    assert log.to_phone == "+255712345678"
    assert log.status == "delivered"
    assert log.sms_parts == 1
    assert log.credits_used == 1


@responses.activate
def test_sms_logs_with_filters():
    client = SendAfrica(api_key="SA-test")
    responses.add(
        responses.GET,
        f"{BASE_URL}/sms/logs",
        json=_envelope({
            "items": [],
            "total": 0,
            "page": 2,
            "per_page": 10,
            "total_pages": 0,
        }),
        status=200,
    )

    result = client.sms.logs(page=2, per_page=10, status="failed", search="071")
    assert result.items == []
    assert result.page == 2
    assert result.per_page == 10


# ── Rates ────────────────────────────────────────────────────────────────────


@responses.activate
def test_rates_list_success():
    responses.add(
        responses.GET,
        f"{BASE_URL}/rates",
        json=_envelope([
            {"name": "Tanzania", "iso2": "TZ", "dial_code": "+255", "rate_tzs": 35},
            {
                "name": "Namibia", "iso2": "NA", "dial_code": "+264", "rate_tzs": 112,
                "provider_bulk_sms": {
                    "provider": "Africa's Talking",
                    "product": "Bulk SMS",
                    "currency": "NAD",
                    "source_url": "https://africastalking.com/pricing",
                    "verified_at": "2026-08-23",
                    "operators": [
                        {"operator": "MTC", "basic": 0.35, "plus": 0.34, "premium": 0.32, "max": 0.30},
                    ],
                },
            },
        ]),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    rates = client.rates.list()

    assert len(rates) == 2
    assert isinstance(rates[0], RateInfo)
    assert rates[0].name == "Tanzania"
    assert rates[0].rate_tzs == 35
    assert rates[0].provider_bulk_sms is None

    assert isinstance(rates[1], RateInfo)
    assert rates[1].name == "Namibia"
    assert rates[1].rate_tzs == 112
    assert rates[1].provider_bulk_sms is not None
    assert isinstance(rates[1].provider_bulk_sms, ProviderBulkSMSRate)
    assert rates[1].provider_bulk_sms.provider == "Africa's Talking"
    assert rates[1].provider_bulk_sms.currency == "NAD"
    op = rates[1].provider_bulk_sms.operators[0]
    assert isinstance(op, ProviderOperatorRate)
    assert op.operator == "MTC"
    assert op.basic == 0.35


@responses.activate
def test_rates_get_success():
    responses.add(
        responses.GET,
        f"{BASE_URL}/rates/TZ",
        json=_envelope({"name": "Tanzania", "iso2": "TZ", "dial_code": "+255", "rate_tzs": 35}),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    rate = client.rates.get("TZ")
    assert isinstance(rate, RateInfo)
    assert rate.iso2 == "TZ"
    assert rate.rate_tzs == 35


@responses.activate
def test_rates_get_country_not_found():
    responses.add(
        responses.GET,
        f"{BASE_URL}/rates/XX",
        json=_envelope(None, success=False, error={"code": "not_found", "message": "Country not found", "details": None}),
        status=404,
    )

    client = SendAfrica(api_key="SA-test")
    try:
        client.rates.get("XX")
        assert False, "Should have raised"
    except NotFoundError:
        pass


# ── Sender IDs ─────────────────────────────────────────────────────────────────


@responses.activate
def test_sender_ids_requirements():
    responses.add(
        responses.GET,
        f"{BASE_URL}/sender-ids/requirements",
        json=_envelope({
            "eligibility": {
                "can_request": True,
                "purchased_units": 769,
                "required_units": 100,
                "currency": "TZS",
                "minimum_purchase_amount": "1300",
                "price_per_unit": "13",
                "reason": None,
            },
            "countries": [
                {"uid": "ab98170f", "name": "Tanzania", "iso2": "TZ", "calling_code": "+255"},
            ],
            "documents": [
                {"uid": "req-doc-1", "name": "Business License", "is_required": True, "accepted_formats": ["pdf", "jpg"], "max_size_kb": 2048},
            ],
            "purposes": ["Notification", "Transactional"],
            "sender_id_rules": {
                "min_length": 3,
                "max_length": 11,
                "pattern": "^[A-Za-z0-9]+$",
                "description": "Letters, numbers",
                "reserved_names": ["ADMIN", "OTP"],
            },
            "sample_message_rules": {"min_length": 50, "max_length": 500},
        }),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    reqs = client.sender_ids.requirements()

    assert isinstance(reqs, SenderIDRequirements)
    assert isinstance(reqs.eligibility, SenderIDEligibility)
    assert reqs.eligibility.can_request is True
    assert reqs.eligibility.purchased_units == 769
    assert len(reqs.countries) == 1
    assert reqs.countries[0].name == "Tanzania"
    assert len(reqs.documents) == 1
    assert reqs.documents[0].is_required is True
    assert "Notification" in reqs.purposes
    assert isinstance(reqs.sender_id_rules, SenderIDRules)
    assert reqs.sender_id_rules.max_length == 11
    assert "ADMIN" in reqs.sender_id_rules.reserved_names
    assert reqs.sample_message_rules is not None


@responses.activate
def test_sender_ids_usable():
    responses.add(
        responses.GET,
        f"{BASE_URL}/sender-ids/usable",
        json=_envelope([
            {"name": "TAARIFA", "is_default": True, "type": "system_default", "provider": "swala", "description": "Default platform sender ID"},
            {"name": "MYBRAND", "is_default": False, "type": "custom_approved", "provider": "all", "description": "My custom brand"},
        ]),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    usable = client.sender_ids.usable()

    assert len(usable) == 2
    assert isinstance(usable[0], UsableSenderID)
    assert usable[0].name == "TAARIFA"
    assert usable[0].is_default is True
    assert usable[1].type == "custom_approved"


@responses.activate
def test_sender_ids_list():
    responses.add(
        responses.GET,
        f"{BASE_URL}/sender-ids",
        json=_envelope([
            {
                "id": "550e8400-0000-0000-0000-000000000001",
                "name": "MYBRAND",
                "country": "TZ",
                "purpose": "Transactional",
                "sample_message": "Your code is 123456.",
                "status": "approved",
                "is_usable": True,
                "rejection_reason": None,
                "submitted_at": "2026-09-01T10:00:00Z",
                "created_at": "2026-09-01T10:00:00Z",
                "updated_at": "2026-09-01T10:15:00Z",
            },
        ]),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    sids = client.sender_ids.list()

    assert len(sids) == 1
    assert isinstance(sids[0], SenderID)
    assert sids[0].name == "MYBRAND"
    assert sids[0].status == "approved"
    assert sids[0].is_usable is True
    assert sids[0].rejection_reason is None


@responses.activate
def test_sender_ids_create():
    responses.add(
        responses.POST,
        f"{BASE_URL}/sender-ids",
        json=_envelope({
            "id": "550e8400-0000-0000-0000-000000000002",
            "name": "NEWBRAND",
            "country": "TZ",
            "purpose": "OTP / Verification",
            "sample_message": "Your code is 123456.",
            "status": "pending",
            "is_usable": False,
            "rejection_reason": None,
            "submitted_at": None,
            "created_at": "2026-09-03T12:00:00Z",
            "updated_at": "2026-09-03T12:00:00Z",
        }),
        status=201,
    )

    client = SendAfrica(api_key="SA-test")
    sid = client.sender_ids.create(
        name="NEWBRAND",
        country="TZ",
        purpose="OTP / Verification",
        sample_message="Your code is 123456.",
        documents=[
            {"requirement_uid": "req-doc-1", "filename": "license.pdf", "content_base64": "JVBERi0xLjQ="},
        ],
    )

    assert isinstance(sid, SenderID)
    assert sid.id == "550e8400-0000-0000-0000-000000000002"
    assert sid.status == "pending"
    assert sid.is_usable is False


@responses.activate
def test_sender_ids_create_reserved_name():
    client = SendAfrica(api_key="SA-test")
    responses.add(
        responses.POST,
        f"{BASE_URL}/sender-ids",
        json=_envelope(None, success=False, error={"code": "invalid_name", "message": "Sender ID name is reserved", "details": None}),
        status=400,
    )

    try:
        client.sender_ids.create(name="ADMIN", country="TZ", purpose="Transactional", sample_message="hi")
        assert False, "Should have raised"
    except ValidationError:
        pass


@responses.activate
def test_sender_ids_get():
    responses.add(
        responses.GET,
        f"{BASE_URL}/sender-ids/550e8400-0000-0000-0000-000000000001",
        json=_envelope({
            "id": "550e8400-0000-0000-0000-000000000001",
            "name": "MYBRAND",
            "country": "TZ",
            "purpose": "Transactional",
            "sample_message": "Your code is 123456.",
            "status": "approved",
            "is_usable": True,
            "rejection_reason": None,
            "created_at": "2026-09-01T10:00:00Z",
            "updated_at": "2026-09-01T10:15:00Z",
        }),
        status=200,
    )

    client = SendAfrica(api_key="SA-test")
    sid = client.sender_ids.get("550e8400-0000-0000-0000-000000000001")
    assert isinstance(sid, SenderID)
    assert sid.name == "MYBRAND"
    assert sid.status == "approved"


@responses.activate
def test_sender_ids_get_not_found():
    responses.add(
        responses.GET,
        f"{BASE_URL}/sender-ids/nonexistent",
        json=_envelope(None, success=False, error={"code": "not_found", "message": "Sender ID not found", "details": None}),
        status=404,
    )

    client = SendAfrica(api_key="SA-test")
    try:
        client.sender_ids.get("nonexistent")
        assert False, "Should have raised"
    except NotFoundError:
        pass


# ── Auth header ─────────────────────────────────────────────────────────────────


@responses.activate
def test_x_api_key_header_sent():
    responses.add(
        responses.GET,
        f"{BASE_URL}/credits/balance",
        json=_envelope({"account_id": "acc-001", "balance": 100}),
        status=200,
    )

    client = SendAfrica(api_key="SA-test-key")
    client.credits.balance()

    sent_headers = responses.calls[0].request.headers
    assert sent_headers.get("X-API-Key") == "SA-test-key"
    assert sent_headers.get("Authorization") == "Bearer SA-test-key"


# ── Error handling ─────────────────────────────────────────────────────────────


@responses.activate
def test_429_rate_limit_error():
    responses.add(
        responses.GET,
        f"{BASE_URL}/credits/balance",
        json=_envelope(None, success=False, error={"code": "rate_limit_exceeded", "message": "Slow down", "details": None}),
        status=429,
        headers={"Retry-After": "2"},
    )

    from sendafrica import SendAfrica as _SA
    from sendafrica.exceptions import RateLimitError

    client = _SA(api_key="SA-test")
    try:
        client.credits.balance()
        assert False, "Should have raised"
    except RateLimitError as e:
        assert e.retry_after == 2.0


# ── Full flow: send test SMS to 0692069230 ──────────────────────────────


TEST_RECIPIENT = "0692069230"

TEST_MESSAGE = (
    "[SendAfrica SDK Test] Testing Python SDK v1.1.0\n\n"
    "Hello! This is an automated test message sent via the SendAfrica "
    "Python SDK to verify functionality.\n\n"
    "Disclaimer: This message is for testing the Python SDK update only. "
    "No action is required. Reply STOP to opt out."
)


@responses.activate
def test_full_flow_send_sms_to_test_recipient():
    """Full integration test: balance check → SMS analyze → send → verify logs.

    Mocks the SendAfrica API with the real envelope shape. Exercises the
    complete SDK workflow end-to-end (minus real network calls).
    """
    # ── Mock: balance check ────────────────────────────────────────────────
    responses.add(
        responses.GET,
        f"{BASE_URL}/credits/balance",
        json=_envelope({"account_id": "acc-test-001", "balance": 500}),
        status=200,
    )

    # ── Mock: SMS send ─────────────────────────────────────────────────────
    responses.add(
        responses.POST,
        f"{BASE_URL}/sms",
        json=_envelope({
            "message_id": "SA-test-msg-001",
            "status": "Success",
            "credits_used": 1,
        }),
        status=200,
    )

    # ── Mock: logs lookup ──────────────────────────────────────────────────
    responses.add(
        responses.GET,
        f"{BASE_URL}/sms/logs",
        json=_envelope({
            "items": [
                {
                    "id": "550e8400-0000-0000-0000-000000000001",
                    "account_id": "acc-test-001",
                    "to_phone": "+255692069230",
                    "from_id": None,
                    "message": TEST_MESSAGE[:40] + "...",
                    "status": "sent",
                    "sms_parts": 2,
                    "credits_used": 1,
                    "credits_reserved": 0,
                    "is_international": False,
                    "created_at": "2026-09-07T18:50:00Z",
                    "updated_at": "2026-09-07T18:50:00Z",
                    "sent_at": "2026-09-07T18:50:00Z",
                    "delivered_at": None,
                    "platform": "api",
                },
            ],
            "total": 1,
            "page": 1,
            "per_page": 5,
            "total_pages": 1,
        }),
        status=200,
    )

    # Step 1: Verify auth — check balance
    client = SendAfrica(api_key="SA-test-key")
    balance = client.credits.balance()
    assert balance.balance >= 1, "Insufficient test credits"

    # Step 2: Preview cost (local analysis, no network)
    analysis = client.sms.analyze(TEST_MESSAGE)
    assert analysis.credits >= 1

    # Step 3: Send the test SMS
    result = client.sms.send(to=TEST_RECIPIENT, message=TEST_MESSAGE)
    assert result.message_id == "SA-test-msg-001"
    assert result.status == "Success"
    assert result.credits_used == 1

    # Step 4: Verify in logs
    logs = client.sms.logs(per_page=5)
    assert logs.total == 1
    log_entry = logs.items[0]
    assert log_entry.to_phone == "+255692069230"
    assert log_entry.status == "sent"

    # Verify X-API-Key header was sent on all requests
    for call in responses.calls:
        assert call.request.headers.get("X-API-Key") == "SA-test-key"

    assert len(responses.calls) == 3  # balance + send + logs
