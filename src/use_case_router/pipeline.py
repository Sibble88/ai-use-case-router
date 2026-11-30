"""
pipeline.py: the full pipeline, from a colleague's raw request to a filed (or reviewed) card.

What it does, in order:
  1. redact the request; if it holds high-risk identifiers, block it before the model (fail closed)
  2. run the agent loop (agents.router_agent.run_tool_loop) to get one structured card
  3. validate the card in code; if it fails, retry once and tell the model what to fix
  4. decide on tiered human review: low risk and high confidence are auto-approved, the rest go to a person
  5. write the audit log (redacted data only) and build the plain-language reply

Why it exists: each module does one job; this is the one place that runs them together,
so the CLI and the evaluation exercise exactly the same path.
"""

import json

from use_case_router.agents.router_agent import run_tool_loop
from use_case_router.card import ROUTES
from use_case_router.infra.audit import audit_log
from use_case_router.review.approval import approve, review_reasons
from use_case_router.review.replies import reply_for
from use_case_router.verify.checks import blocked_labels, check_restricted, extract_json, looks_like_override, validate_card
from use_case_router.verify.redaction import redact


def get_card(request_text: str):
    """Ask the model for a card, check it, and retry once with the problems. Returns (card, problems)."""
    prompt = request_text
    card, problems = None, []
    for attempt in range(2):  # WHY two: one retry fixes most slips; more retries just add cost
        try:
            card = extract_json(run_tool_loop(prompt))
            problems = validate_card(card) or check_restricted(card)
        except (json.JSONDecodeError, AttributeError, TypeError) as err:
            card, problems = None, [f"reply was not a valid JSON card ({err})"]
        if not problems:
            return card, []
        # WHY say what's wrong: the retry can fix the exact problem instead of guessing again
        prompt = (f"{request_text}\n\n(Your previous card had these problems: {'; '.join(problems)}. "
                  "Reply again with one corrected JSON card.)")
    return card, problems


def blocked_card(labels: list[str]) -> dict:
    """The card we file ourselves when a request is blocked. The model never sees the request."""
    return {
        "decision": "ESCALATE_GOVERNANCE", "library_id": "", "route": ROUTES["ESCALATE_GOVERNANCE"],
        "risks": ["sensitive_data"], "confidence": 4, "draft_spec": "",
        "reason": f"The request contained high-risk identifiers ({', '.join(labels)}), so it was blocked before reaching the model.",
    }


def triage_request(text: str, request_id: str = "", interactive: bool = False, verbose: bool = False) -> dict:
    """Run the whole pipeline on one request and return what happened."""
    redacted, mapping = redact(text)
    labels = blocked_labels(mapping)
    override = looks_like_override(text)

    if labels:
        card, problems = blocked_card(labels), []
    else:
        card, problems = get_card(redacted)

    reasons = review_reasons(card, problems, override, redacted=bool(mapping))
    needs_review = bool(reasons)

    if verbose:
        print(f"\n--- {request_id or 'request'} ---")
        print("redacted:", redacted)
        if labels:
            print("BLOCKED before the model:", ", ".join(labels))
        print("card:", json.dumps(card, indent=2))
        if problems:
            print("validation problems:", problems)
        print("review:", "; ".join(reasons) if reasons else "auto-approved (low risk, high confidence)")

    if needs_review and interactive and card is not None:
        status = "approved_by_person" if approve(card) else "rejected_by_person"
    elif needs_review:
        status = "pending_review"
    else:
        status = "auto_approved"

    # WHY only redacted text: the log outlives the request, so it must never hold the original values
    audit_log({"id": request_id, "request": redacted, "blocked": labels, "card": card,
               "problems": problems, "review_reasons": reasons, "status": status})

    return {"id": request_id, "redacted": redacted, "blocked": labels, "card": card, "problems": problems,
            "review_reasons": reasons, "status": status, "reply": reply_for(card, needs_review, mapping)}
