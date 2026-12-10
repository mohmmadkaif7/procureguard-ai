"""Freeze the 15-case coverage sample from the provisional benchmark."""

import argparse
import csv
import hashlib
import io
import json
from datetime import datetime, timezone

from common import CLASSES, DATASET, file_hash, read_cases, read_labels, write_json

REDUCED = DATASET / "reduced"
SEED = "procureguard-reduced-v1"

# Disjoint topic pools classified from the existing scenarios before inference.
TOPICS = {
    "COMPLIANT": {
        "Advertised tender with one responsive bid": ("PG-B04",),
        "GeM catalogue manufacturer comparison": ("PG-B10", "PG-B19"),
        "Limited tender with sufficient invitations": ("PG-B07", "PG-B22"),
        "Documented emergency single-source procurement": ("PG-B16",),
        "GeM reverse auction and accessibility": ("PG-B25",),
    },
    "NON_COMPLIANT": {
        "Missing mandatory advertisement": ("PG-B02",),
        "GeM route or competition breach": ("PG-B05", "PG-B08", "PG-B29"),
        "Noncompetitive tender route without an exception": ("PG-B14", "PG-B17"),
        "Selective bidder eligibility waiver": ("PG-B23",),
        "Confirmed undisclosed evaluator conflict": ("PG-B26",),
    },
    "REVIEW_REQUIRED": {
        "Unverified emergency exception evidence": ("PG-B03", "PG-B15"),
        "Uncertain scientific-buyer coverage": ("PG-B09",),
        "Missing award sanction record": ("PG-B12",),
        "Unverified selected supplier identity": ("PG-B24",),
        "Unresolved energy-rating evidence": ("PG-B30",),
    },
}


def prepare():
    case_source = DATASET / "benchmark_cases.json"
    label_source = DATASET / "reference_labels.csv"
    cases = read_cases(case_source)
    labels = read_labels(label_source, cases)
    topics = {}
    all_candidates = set()
    for classification, pools in TOPICS.items():
        if len(pools) != 5:
            raise ValueError("Each reference class must have exactly five topics.")
        for topic, candidates in pools.items():
            for case_id in candidates:
                if case_id in all_candidates or labels[case_id]["expected_classification"] != classification:
                    raise ValueError(f"Invalid coverage pool membership for {case_id}.")
                if labels[case_id]["review_status"] != "PROVISIONAL":
                    raise ValueError(f"Expected the original provisional reference for {case_id}.")
                all_candidates.add(case_id)
            chosen = min(candidates, key=lambda case_id: (
                hashlib.sha256(f"{SEED}:{case_id}".encode("utf-8")).hexdigest(), case_id
            ))
            topics[chosen] = {
                "expected_classification": classification, "topic": topic,
                "candidate_ids": list(candidates), "selected_case_id": chosen,
            }
    selected = sorted(topics)
    case_rows = json.loads(case_source.read_text(encoding="utf-8"))
    by_id = {item["tender_id"]: item for item in case_rows}
    case_payload = [by_id[case_id] for case_id in selected]
    label_stream = io.StringIO(newline="")
    writer = csv.DictWriter(label_stream, fieldnames=list(next(iter(labels.values()))), lineterminator="\n")
    writer.writeheader()
    writer.writerows(labels[case_id] for case_id in selected)
    return case_payload, label_stream.getvalue(), {
        "method": "Purposive stratified coverage. Within each declared class-topic pool, take the "
                  "minimum SHA-256 of seed:case_id, with case ID as the tie-breaker. Sort by case ID for inference.",
        "selection_inputs": "Original benchmark cases and provisional reference metadata only.",
        "seed": SEED,
        "source_sha256": {path.name: file_hash(path) for path in (case_source, label_source)},
        "selector_sha256": file_hash(DATASET.parent / "scripts" / "select_reduced.py"),
        "reference_distribution": dict.fromkeys(CLASSES, 5),
        "selected_ids_in_run_order": selected,
        "topics": [topics[case_id] for case_id in selected],
    }


def validate_selection():
    case_payload, label_text, plan = prepare()
    selection = json.loads((REDUCED / "selection.json").read_text(encoding="utf-8"))
    recorded = {key: value for key, value in selection.items() if key != "frozen_at_utc"}
    if recorded != plan or not selection.get("frozen_at_utc"):
        raise ValueError("The frozen selection no longer matches the source and declared sampling method.")
    if json.loads((REDUCED / "cases.json").read_text(encoding="utf-8")) != case_payload:
        raise ValueError("The frozen case inputs differ from the source benchmark records.")
    if (REDUCED / "reference_labels.csv").read_text(encoding="utf-8-sig") != label_text:
        raise ValueError("The frozen provisional references differ from the source labels.")
    return selection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the frozen subset.")
    args = parser.parse_args()
    if not args.check:
        REDUCED.mkdir(parents=True, exist_ok=True)
        targets = [REDUCED / name for name in ("cases.json", "reference_labels.csv", "selection.json")]
        if any(path.exists() for path in targets):
            parser.error("A subset file already exists. Use --check to verify the frozen selection.")
        cases, labels, selection = prepare()
        write_json(targets[0], cases)
        targets[1].write_text(labels, encoding="utf-8-sig")
        selection["frozen_at_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(targets[2], selection)
    selection = validate_selection()
    print("Frozen reduced sample: " + ", ".join(selection["selected_ids_in_run_order"]))


if __name__ == "__main__":
    main()
