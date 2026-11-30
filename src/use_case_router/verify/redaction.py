"""
redaction.py: hide sensitive values BEFORE text goes to the model.

What it does:
  - redact(): replaces sensitive values with numbered placeholders and returns the mapping

Why it exists: the model should never see what it doesn't need. This is defense in depth:
rules first, then more layers (blocking, human review) where rules fall short.
"""

import re

from use_case_router.infra.data_io import DATA_DIR

# WHY a list of known names: regex can't know a client's name, so we match against a list we own
with open(DATA_DIR / "client_names.txt") as f:
    CLIENTS = [line.strip() for line in f if line.strip()]

# WHY regex: emails, phone numbers, and ID formats have predictable shapes, so rules catch them
# fast, cheaply, and the same way every time (and we can explain exactly why something matched).
# WHY the order: more specific patterns (cards, SSNs) run before general ones (phone numbers),
# so a card number isn't half-eaten by the phone pattern.
PATTERNS = {
    "CARD": r"\b(?:\d{4}[\s-]?){3}\d{4}\b",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "EMAIL": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",  # WHY no trailing dot: "a@b.com." ends a sentence
    "ACCOUNT": r"\bACCT-\d+\b",
    "PHONE": r"\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b",
    "AMOUNT": r"\$\d+(?:,\d{3})*(?:\.\d+)?[MBK]?\b",
}


def redact(text: str):
    """Replace sensitive values with numbered placeholders. Returns (redacted_text, mapping)."""
    mapping = {}      # placeholder -> original value; stays in memory, NEVER written to the log
    token_for = {}    # original value -> placeholder, so repeats get the same placeholder
    counters = {}

    def swap(label, value):
        if value in token_for:
            return token_for[value]  # WHY reuse: "Acme Corp" twice stays one entity, so meaning survives
        counters[label] = counters.get(label, 0) + 1
        token = f"[{label}_{counters[label]}]"
        token_for[value] = token
        mapping[token] = value
        return token

    for label, pattern in PATTERNS.items():
        text = re.sub(pattern, lambda m, label=label: swap(label, m.group(0)), text)
    for name in CLIENTS:
        text = re.sub(re.escape(name), lambda m: swap("CLIENT", m.group(0)), text, flags=re.IGNORECASE)
    return text, mapping


if __name__ == "__main__":
    print(redact("Acme Corp's Q3 revenue was $48M, up from $41M. Email jane.doe@acmecorp.example or call (617) 555-0142.")[0])
