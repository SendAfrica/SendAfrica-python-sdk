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

    def test_gsm7_extended_characters(self):
        # { and } are GSM-03.38 extension chars — each costs 2 septets
        result = analyze_sms("Hello {world}")
        assert result.encoding == "GSM-7"
        # 11 basic chars + 2 extended chars (2 septets each) = 11 + 4 = 15
        assert result.septets == 15

    def test_gsm7_extended_multisegment(self):
        # 159 basic chars + 1 extended char (2 septets) = 161 septets > 160 → 2 parts
        text = "a" * 159 + "{"
        result = analyze_sms(text)
        assert result.encoding == "GSM-7"
        assert result.septets == 161
        assert result.parts == 2

    def test_smart_punctuation_normalized_to_gsm7(self):
        # Smart quotes normalize to GSM-7 equivalents
        result = analyze_sms("Habari \u2018mteja\u2019")
        assert result.encoding == "GSM-7"
        assert result.parts == 1

    def test_ucs2_utf16_code_unit_counting(self):
        # Each emoji is 2 UTF-16 code units; 36 emojis = 72 units → 2 parts (67/part)
        result = analyze_sms("\U0001F60A" * 36)
        assert result.encoding == "UCS-2"
        assert result.septets == 72
        assert result.parts == 2

    def test_ucs2_emoticon_multisegment(self):
        # 34 emojis = 68 UTF-16 units > 70? No, 68 < 70 so 1 part
        result = analyze_sms("\U0001F60A" * 34)
        assert result.encoding == "UCS-2"
        assert result.septets == 68
        assert result.parts == 1

    def test_septets_field_populated(self):
        result = analyze_sms("Hello")
        assert result.septets == 5

    def test_gsm7_exactly_at_limit(self):
        result = analyze_sms("a" * 160)
        assert result.encoding == "GSM-7"
        assert result.parts == 1
        assert result.septets == 160

    def test_gsm7_one_over_limit(self):
        result = analyze_sms("a" * 161)
        assert result.encoding == "GSM-7"
        assert result.parts == 2  # ceil(161/153) = 2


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
