"""
audit.py: the audit trail.

audit_log() appends one JSON line per event. WHY: every action should be traceable.
Only ever pass already-redacted data: the log outlives the request.
"""

import json
import time

from use_case_router.infra import data_io


def audit_log(entry: dict, path=None):
    """Append one JSON line. WHY: a trail of what happened. Only ever pass already-redacted data."""
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **entry}
    with open(path or data_io.AUDIT_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
