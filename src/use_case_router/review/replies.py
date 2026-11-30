"""
replies.py: the plain-language reply the colleague sees.

Built from a stored frame per decision plus the model's one-sentence reason. WHY stored frames:
the wording colleagues see is ours, reviewed once, and only the reason comes from the model.
"""

from use_case_router.infra.data_io import load_library

LIBRARY_BY_ID = {entry["id"]: entry for entry in load_library()}

FRAMES = {
    "REUSE": "Good news: {name} ({id}) already does this. The AI enablement team can get you set up.",
    "ADAPT": "{name} ({id}) is close to what you need. The AI enablement team will adapt it for you.",
    "BUILD": "Nothing in the library does this yet, so it goes on the AI enablement team's backlog with a draft spec.",
    "ESCALATE_DEV": "This needs integrations or a heavier build, so it has been passed to the AI engineering team.",
    "ESCALATE_GOVERNANCE": "This needs an AI Governance review before anything else happens.",
}


def reply_for(card: dict | None, needs_review: bool, mapping: dict | None = None) -> str:
    """The plain-language reply to the colleague."""
    if card is None:
        return "We couldn't classify this automatically, so a person will review it and get back to you."
    item = LIBRARY_BY_ID.get(card["library_id"], {})
    text = FRAMES[card["decision"]].format(name=item.get("name", ""), id=card["library_id"])
    reason = card["reason"]
    for token, value in (mapping or {}).items():
        reason = reason.replace(token, value)  # WHY: the colleague wrote these values, so they may see them
    text += f"\nWhy: {reason}"
    text += "\nA person will review this before it is filed." if needs_review else "\nThis was auto-approved."
    return text
