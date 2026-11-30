"""
evaluate.py: score the router against answer_key.csv.

Usage:
  python scripts/evaluate.py      # all 15 requests, writes results.csv
  python scripts/evaluate.py 5    # only the first 5 (cheap check)

What it measures: decision, library id, and route accuracy, plus how many cards went to a person.
Why it exists: "it looked right in the demo" isn't evidence. A fixed answer key shows whether a
prompt or code change made things better or worse.
"""

import csv
import sys

from use_case_router.infra.data_io import DATA_DIR, RESULTS_CSV, load_csv
from use_case_router.pipeline import triage_request


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    requests = load_csv(DATA_DIR / "requests.csv")[:limit]
    key = {row["id"]: row for row in load_csv(DATA_DIR / "answer_key.csv")}

    rows = []
    for req in requests:
        expected = key[req["id"]]
        try:
            result = triage_request(req["request"], request_id=req["id"])  # WHY not interactive: scoring, not filing
            card = result["card"] or {}
            error = ""
        except Exception as err:  # WHY keep going: one API hiccup shouldn't lose the whole run
            result, card, error = {"status": "error", "review_reasons": []}, {}, str(err)

        row = {
            "id": req["id"],
            "expected_decision": expected["expected_decision"],
            "decision": card.get("decision", ""),
            "expected_library_id": expected["expected_library_id"],
            "library_id": card.get("library_id", ""),
            "expected_route": expected["expected_route"],
            "route": card.get("route", ""),
            "confidence": card.get("confidence", ""),
            "status": result["status"],
            "review_reasons": "; ".join(result["review_reasons"]),
            "error": error,
        }
        row["decision_ok"] = row["decision"] == row["expected_decision"]
        row["library_ok"] = row["library_id"] == row["expected_library_id"]
        row["route_ok"] = row["route"] == row["expected_route"]
        rows.append(row)

        mark = "PASS" if row["decision_ok"] and row["library_ok"] else "FAIL"
        print(f"{mark} {row['id']}: got {row['decision'] or '-'} {row['library_id'] or '-'} "
              f"(expected {row['expected_decision']} {row['expected_library_id'] or '-'}) "
              f"conf={row['confidence']} {row['status']} {error}")

    n = len(rows)
    print(f"\nDecision accuracy: {sum(r['decision_ok'] for r in rows)}/{n}")
    print(f"Library id accuracy: {sum(r['library_ok'] for r in rows)}/{n}")
    print(f"Route accuracy: {sum(r['route_ok'] for r in rows)}/{n}")
    print(f"Sent to a person: {sum(r['status'] == 'pending_review' for r in rows)}/{n}")

    if limit is None:  # WHY only full runs: a partial results.csv would look like a complete score
        with open(RESULTS_CSV, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote {RESULTS_CSV}")


if __name__ == "__main__":
    main()
