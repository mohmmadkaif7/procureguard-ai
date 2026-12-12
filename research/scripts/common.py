"""Paths, validated inputs and durable experiment records."""

import csv
import hashlib
import json
import os
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[1]
ROOT = RESEARCH.parent
DATASET = RESEARCH / "dataset"
CLASSES = ("COMPLIANT", "NON_COMPLIANT", "REVIEW_REQUIRED")
FAILURE = "FAILURE"
APPROACHES = {"A": "Rule-based", "B": "Single-agent LLM", "C": "ProcureGuard AI"}
PHASE_CASE_FILES = {
    "pilot": "pilot_cases.json", "benchmark": "benchmark_cases.json", "reduced": "reduced/cases.json",
    "optimization": "optimization/cases.json", "phase2-provisional": "phase-2/cases.json",
}
sys.path.insert(0, str(ROOT / "backend"))

from models.schemas import ProcurementCase


def input_path(phase):
    return DATASET / PHASE_CASE_FILES[phase]


def results_path(phase):
    return RESEARCH / "results" / phase


def phase_approaches(phase):
    return ("C",) if phase in {"optimization", "phase2-provisional"} else tuple(APPROACHES)


def read_cases(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"{path} must contain a nonempty JSON array.")
    allowed = set(ProcurementCase.model_fields)
    for item in raw:
        if not isinstance(item, dict) or set(item) - allowed:
            raise ValueError(f"{path} contains fields outside the production case schema.")
    cases = [ProcurementCase.model_validate(item) for item in raw]
    if len({case.tender_id for case in cases}) != len(cases):
        raise ValueError(f"Duplicate tender IDs in {path}.")
    return cases


def read_labels(path, cases):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    labels = {row["case_id"]: row for row in rows}
    if len(labels) != len(rows) or set(labels) != {case.tender_id for case in cases}:
        raise ValueError("Reference labels must match all case IDs exactly once.")
    if any(row["expected_classification"] not in CLASSES for row in rows):
        raise ValueError("Reference classifications must use the three screening verdicts.")
    return labels


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def append_record(path, value):
    line = (json.dumps(value, ensure_ascii=False) + "\n").encode("utf-8")
    with path.open("ab") as stream:
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())


def read_records(path, *, recover=False):
    if not path.exists():
        return []
    records = []
    with path.open("r+b" if recover else "rb") as stream:
        while True:
            offset = stream.tell()
            line = stream.readline()
            if not line:
                break
            if not line.endswith(b"\n"):
                if not recover:
                    raise ValueError(f"Unterminated record in {path}; resume the evaluation first.")
                stream.seek(offset)
                stream.truncate()
                stream.flush()
                os.fsync(stream.fileno())
                break
            records.append(json.loads(line))
    return records
