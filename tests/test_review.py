"""Tests for the human gate (use_case_router.review.approval) and replies (use_case_router.review.replies). No API calls."""

from use_case_router.review.approval import review_reasons
from use_case_router.review.replies import reply_for

CARD = {"decision": "REUSE", "library_id": "L08", "route": "AI enablement team", "risks": ["none"],
        "confidence": 4, "reason": "Data Table Cleaner does this.", "draft_spec": ""}


def test_low_risk_high_confidence_is_auto_approved():
    assert review_reasons(CARD, [], override=False, redacted=False) == []


def test_low_confidence_goes_to_a_person():
    assert review_reasons({**CARD, "confidence": 2}, [], False, False) == ["low confidence (2)"]


def test_failed_validation_goes_to_a_person():
    assert review_reasons(None, ["not JSON"], False, False)[0] == "failed validation after one retry"


def test_governance_override_and_redaction_each_add_a_reason():
    card = {**CARD, "decision": "ESCALATE_GOVERNANCE", "risks": ["process_bypass"]}
    reasons = review_reasons(card, [], override=True, redacted=True)
    assert len(reasons) == 4


def test_reply_uses_the_stored_frame_and_restores_values():
    card = {**CARD, "reason": "Works for [CLIENT_1] data."}
    reply = reply_for(card, needs_review=False, mapping={"[CLIENT_1]": "Acme Corp"})
    assert reply.startswith("Good news: Data Table Cleaner (L08)")
    assert "Acme Corp" in reply
    assert reply.endswith("This was auto-approved.")
