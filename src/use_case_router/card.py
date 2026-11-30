"""
card.py: the shape of a card, the router's structured recommendation for one idea.

A card has: decision, library match, route, risks, confidence (1 to 4), reason, and a draft spec
when the decision is BUILD. These closed sets are what validate_card() enforces.
"""

DECISIONS = ["REUSE", "ADAPT", "BUILD", "ESCALATE_DEV", "ESCALATE_GOVERNANCE"]
ROUTES = {
    "REUSE": "AI enablement team",
    "ADAPT": "AI enablement team",
    "BUILD": "AI enablement team (backlog)",
    "ESCALATE_DEV": "AI engineering team",
    "ESCALATE_GOVERNANCE": "AI Governance",
}
RISKS = ["sensitive_data", "restricted_item", "needs_integration", "process_bypass", "none"]
REQUIRED_FIELDS = ["decision", "library_id", "route", "risks", "confidence", "reason", "draft_spec"]
