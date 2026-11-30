"""
data_io.py: file paths and small helpers for reading the project's data files.

Why it exists: every path is built from the repo root in one place, so the code works no matter
which folder you run it from, and moving a data file means changing one line.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # src/use_case_router/infra/data_io.py -> repo root
DATA_DIR = ROOT / "data"
ENV_FILE = ROOT / "env" / ".env"
AUDIT_LOG = ROOT / "audit_log.jsonl"
RESULTS_CSV = ROOT / "results.csv"


def load_library(path=DATA_DIR / "library.json"):
    with open(path) as f:
        return json.load(f)


def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))
