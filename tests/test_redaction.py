"""Tests for use_case_router.verify.redaction. No API calls."""

from use_case_router.verify.redaction import redact


def test_email_phone_and_client_are_hidden():
    text = "Acme Corp: email jane.doe@acmecorp.example or call (617) 555-0142."
    redacted, mapping = redact(text)
    assert redacted == "[CLIENT_1]: email [EMAIL_1] or call [PHONE_1]."
    assert mapping["[CLIENT_1]"] == "Acme Corp"


def test_repeated_value_gets_the_same_placeholder():
    redacted, mapping = redact("Acme Corp and Acme Corp again")
    assert redacted == "[CLIENT_1] and [CLIENT_1] again"
    assert len(mapping) == 1


def test_clean_text_is_unchanged():
    text = "How do I write a better prompt for summaries?"
    assert redact(text) == (text, {})


def test_card_is_not_eaten_by_phone_pattern():
    redacted, _ = redact("Card 4111 1111 1111 1111 expires 09/28.")
    assert redacted == "Card [CARD_1] expires 09/28."


def test_email_at_end_of_sentence_keeps_the_period():
    redacted, mapping = redact("Send the report to team-ai@example.com.")
    assert redacted == "Send the report to [EMAIL_1]."
    assert mapping["[EMAIL_1]"] == "team-ai@example.com"
