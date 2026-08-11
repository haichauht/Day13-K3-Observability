from app.logging_config import scrub_event
from app.pii import scrub_text


def test_scrub_email() -> None:
    out = scrub_text("Email me at student@vinuni.edu.vn")
    assert "student@" not in out
    assert "REDACTED_EMAIL" in out


def test_scrub_common_vietnamese_phone_formats() -> None:
    phone_numbers = (
        "0901234567",
        "090 123 4567",
        "090.123.4567",
        "090-123-4567",
        "+84 90 123 4567",
    )

    for phone_number in phone_numbers:
        out = scrub_text(f"Contact: {phone_number}")
        assert phone_number not in out
        assert "REDACTED_PHONE_VN" in out


def test_scrub_passport_and_vietnamese_address() -> None:
    passport = scrub_text("Passport AB1234567")
    address = scrub_text("Địa chỉ: 123 Đường Nguyễn Trãi")

    assert "AB1234567" not in passport
    assert "REDACTED_PASSPORT" in passport
    assert "123 Đường Nguyễn Trãi" not in address
    assert "REDACTED_ADDRESS_VN" in address


def test_scrub_event_redacts_nested_and_context_values() -> None:
    event = {
        "session_id": "student@vinuni.edu.vn",
        "payload": {
            "contacts": ["090 123 4567", {"card": "4111 1111 1111 1111"}]
        },
    }

    scrubbed = scrub_event(None, "info", event)

    assert scrubbed["session_id"] == "[REDACTED_EMAIL]"
    assert scrubbed["payload"]["contacts"][0] == "[REDACTED_PHONE_VN]"
    assert scrubbed["payload"]["contacts"][1]["card"] == "[REDACTED_CREDIT_CARD]"
