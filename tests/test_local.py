import pytest

from sendafrica.exceptions import InvalidPhoneError, ValidationError, error_for_status, AuthenticationError, RateLimitError, ServerError
from sendafrica.utils.phone import normalize_phone, is_valid_tz_mobile
from sendafrica.utils.sms import analyze_sms
from sendafrica.utils.validators import validate_sender_id, validate_positive_amount


class TestNormalizePhone:
    def test_local_format(self):
        assert normalize_phone("0712345678") == "+255712345678"

    def test_already_e164(self):
        assert normalize_phone("+255712345678") == "+255712345678"

    def test_bare_country_code(self):
        assert normalize_phone("255712345678") == "+255712345678"

    def test_bare_local_no_zero(self):
        assert normalize_phone("712345678") == "+255712345678"

    def test_with_spaces(self):
        assert normalize_phone("+255 712 345 678") == "+255712345678"

    def test_invalid_empty(self):
        with pytest.raises(InvalidPhoneError):
            normalize_phone("")

    def test_invalid_garbage(self):
        with pytest.raises(InvalidPhoneError):
            normalize_phone("not-a-phone")


class TestIsValidTzMobile:
    def test_valid(self):
        assert is_valid_tz_mobile("0712345678") is True

    def test_invalid_country(self):
        assert is_valid_tz_mobile("+14155552671") is False


class TestAnalyzeSms:
    def test_gsm7_single_segment(self):
        result = analyze_sms("Hello world")
        assert result.encoding == "GSM-7"
        assert result.parts == 1
        assert result.credits == 1

    def test_ucs2_for_emoji(self):
        result = analyze_sms("Habari 😊")
        assert result.encoding == "UCS-2"
        assert result.parts == 1

    def test_gsm7_multi_segment(self):
        result = analyze_sms("a" * 200)
        assert result.encoding == "GSM-7"
        assert result.parts == 2

    def test_empty_string(self):
        result = analyze_sms("")
        assert result.parts == 0
        assert result.credits == 0


class TestValidators:
    def test_sender_id_too_long(self):
        with pytest.raises(ValidationError):
            validate_sender_id("ThisSenderIdIsWayTooLong")

    def test_sender_id_ok(self):
        assert validate_sender_id("MyBrand") == "MyBrand"

    def test_positive_amount(self):
        with pytest.raises(ValidationError):
            validate_positive_amount(0)
        assert validate_positive_amount(100) == 100


class TestErrorForStatus:
    def test_401(self):
        assert error_for_status(401) is AuthenticationError

    def test_429(self):
        assert error_for_status(429) is RateLimitError

    def test_500(self):
        assert error_for_status(500) is ServerError
