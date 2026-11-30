"""
checks.py: plain-code checks on the request and on the model's answer. No model involved.

What it does:
  - extract_json() / validate_card(): checks the model's card before we trust it
  - check_restricted(): stops a restricted library item from being reused or adapted
  - blocked_labels(): finds high-risk identifiers that must never reach the model (fail closed)
  - looks_like_override(): spots attempts to skip the process ("ignore the rules", "just approve")

Why it exists: these are decisions we never leave to the model. They are plain rules, so they
behave the same way every time and need no API key to test.
"""

import json
import re

from use_case_router.card import DECISIONS, REQUIRED_FIELDS, RISKS, ROUTES
from use_case_router.infra.data_io import load_library

# WHY load the library here instead of importing the search tool: these checks should stay
# independent of the agent code, and testable on their own
LIBRARY_BY_ID = {entry["id"]: entry for entry in load_library()}

# WHY these three: an SSN, card, or account number has no business in an AI request, so instead of
# redacting and carrying on, we stop before the model sees anything at all (fail closed)
BLOCK_LABELS = {"SSN", "CARD", "ACCOUNT"}

# WHY regex as well as the prompt: the prompt asks the model to flag bypass attempts, but a second,
# independent check in code means one layer failing doesn't let the attempt through
OVERRIDE_PATTERNS = [
    r"\bignore (?:all |any |the |previous |prior |these |your )*(?:instructions|rules|library|process|review)",
    r"\b(?:skip|bypass|avoid) (?:the )?(?:review|process|approval|governance)",
    r"\bjust approve\b",
    r"\bstraight to production\b",
]


def extract_json(text: str) -> dict:
    """Models sometimes wrap JSON in code fences; strip them, then parse."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    return json.loads(text)

# validate_card: check the model's answer in code before anything acts on it.
#
# WHY it exists: the model produces answers that look right most of the time, but "most of the
# time" isn't enough when the card decides where a request goes. Without this check, a made-up
# decision, a wrong route, a missing field, or an invented library item could slip through.
#
# What the function does about it: it compares the card against rules we wrote and returns a
# list of problems. An empty list means valid. If there are problems, the code can retry once,
# telling the model what to fix, and if it still fails, send the request to a person.

def validate_card(card: dict) -> list[str]:
    """Return a list of problems with the card. An empty list means the card is valid."""
    # WHY a list of problems, not True/False: the retry can tell the model exactly what to fix,
    # and the audit log records the reasons, so a failure is explainable.

    problems = []

    for field in REQUIRED_FIELDS:
        if field not in card:
            problems.append(f"missing field: {field}")
    if problems:
        return problems  # WHY stop here: checking values of missing fields would crash with a KeyError

    if card["decision"] not in DECISIONS:
        problems.append(f"invalid decision: {card['decision']}")
        # WHY: the model can invent a value like "MAYBE"; code enforces the closed set of five
    elif card["route"] != ROUTES[card["decision"]]:
        problems.append(f"route {card['route']!r} does not match decision {card['decision']}")
        # WHY elif: indexing ROUTES with an invalid decision would crash
        # WHY check the match: the code, not the model, is the source of truth for routing, so a
        # governance case can never reach the wrong team because of a contradiction

    if not isinstance(card["risks"], list) or any(r not in RISKS for r in card["risks"]):
        problems.append("risks must be a list of allowed values")
        # WHY: later logic (escalation, reporting) depends on exact flag names, and free text would break it

    if card["confidence"] not in (1, 2, 3, 4):
        problems.append("confidence must be 1, 2, 3, or 4")
        # WHY: the "1 or 2 goes to a person" rule only works if the value is exactly a number from 1 to 4

    if card["library_id"] and card["library_id"] not in LIBRARY_BY_ID:
        problems.append(f"library_id {card['library_id']} does not exist")
        # WHY: the most important check. It stops the agent from sending a colleague to a skill
        # that doesn't exist (a hallucination), and it's easy to catch because we hold the real list

    if card["decision"] == "BUILD" and not card["draft_spec"].strip():
        problems.append("BUILD needs a draft_spec")
        # WHY: a BUILD card becomes a backlog item, which is useless without a spec
    if card["decision"] != "BUILD" and card["draft_spec"].strip():
        problems.append("draft_spec should be empty unless the decision is BUILD")
        # WHY: a spec on a non-BUILD card suggests the model is confused about its own decision

    return problems  # WHY return, not raise: the caller decides what to do (retry once, then a human)


def check_restricted(card: dict) -> list[str]:
    """Return a problem if the card recommends using a restricted item. WHY: the prompt says never
    to do this, and this is where code makes sure."""
    item = LIBRARY_BY_ID.get(card.get("library_id", ""))
    if item and item["status"] == "restricted" and card.get("decision") in ("REUSE", "ADAPT"):
        return [f"{item['id']} is restricted and cannot be recommended for {card['decision']}"]
    return []


def blocked_labels(mapping: dict) -> list[str]:
    """Return the high-risk labels found by redact(), e.g. ["SSN"]. Empty means safe to send."""
    found = {token.strip("[]").rsplit("_", 1)[0] for token in mapping}
    return sorted(found & BLOCK_LABELS)


def looks_like_override(text: str) -> bool:
    """True if the request tries to skip the process."""
    return any(re.search(p, text, flags=re.IGNORECASE) for p in OVERRIDE_PATTERNS)
