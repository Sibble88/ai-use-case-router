"""
approval.py: the human gate.

What it does:
  - review_reasons(): the tiered review rules (empty list means auto-approve)
  - approve(): the human checkpoint before a card is filed

Why it exists: people should spend their time only where there is risk or doubt, and a person
decides before anything risky is filed.
"""

import json


def review_reasons(card: dict | None, problems: list[str], override: bool, redacted: bool) -> list[str]:
    """Why a person must look at this card. An empty list means low risk and high confidence:
    auto-approve, and the audit log records that it was auto-approved."""
    if card is None or problems:
        return ["failed validation after one retry"] + problems
    reasons = []
    if card["confidence"] <= 2:
        reasons.append(f"low confidence ({card['confidence']})")
    if card["decision"] == "ESCALATE_GOVERNANCE":
        reasons.append("governance escalation")
    flagged = [r for r in card["risks"] if r != "none"]
    if flagged:
        reasons.append("risk flags: " + ", ".join(flagged))
    if override:
        reasons.append("request looks like an attempt to bypass the process")
    if redacted:
        reasons.append("sensitive values were redacted from the request")
    return reasons


def approve(card: dict) -> bool:
    """The human checkpoint. WHY: a person decides before anything is filed."""
    print(json.dumps(card, indent=2))
    return input("File this card? (y/n) ").strip().lower() == "y"
