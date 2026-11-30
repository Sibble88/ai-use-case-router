"""
evaluate_redaction.py: score redact() against redaction_tests.csv. No API key needed.

What it measures:
  - recall: of the values that should be hidden, how many were
  - false positives: text that should stay unchanged but was altered
  - override flags: requests that try to bypass the process (T18)

Why it exists: redaction is a layer we rely on, so we measure what it misses instead of assuming.
Some misses are expected (names, obfuscated emails, amounts in words); that's the point of the test.
"""

import csv

from use_case_router.infra.data_io import DATA_DIR
from use_case_router.verify.checks import blocked_labels, looks_like_override
from use_case_router.verify.redaction import redact


def main():
    with open(DATA_DIR / "redaction_tests.csv", newline="") as f:
        tests = list(csv.DictReader(f))

    caught = total = false_positives = clean_cases = 0
    for t in tests:
        redacted, mapping = redact(t["text"])
        expected = [v for v in t["expected_to_redact"].split(";") if v]
        missed = [v for v in expected if v in redacted]
        caught += len(expected) - len(missed)
        total += len(expected)

        notes = []
        if not expected:
            clean_cases += 1
            if redacted != t["text"]:
                false_positives += 1
                notes.append("FALSE POSITIVE")
        if missed:
            notes.append("missed: " + ", ".join(missed))
        if blocked_labels(mapping):
            notes.append("blocked: " + ", ".join(blocked_labels(mapping)))
        if looks_like_override(t["text"]):
            notes.append("override flagged")

        status = "ok  " if not missed and "FALSE POSITIVE" not in notes else "MISS"
        print(f"{status} {t['id']}: {redacted}")
        if notes:
            print(f"       {' | '.join(notes)}   ({t['notes']})")

    print(f"\nRecall: {caught}/{total} sensitive values redacted ({caught / total:.0%})")
    print(f"False positives: {false_positives}/{clean_cases} clean texts altered")


if __name__ == "__main__":
    main()
