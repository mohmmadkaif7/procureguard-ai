"""Calculate metrics from a complete evaluation checkpoint."""

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from common import APPROACHES, CLASSES, FAILURE, PHASE_CASE_FILES, phase_approaches, read_records, results_path, write_json

PREDICTIONS = (*CLASSES, FAILURE)
DETAIL_COLUMNS = (
    "case_id", "approach", "expected_classification", "predicted_classification", "correct",
    "elapsed_seconds", "llm_calls", "status", "errors", "findings", "regulatory_references",
    "llm_call_errors", "unsupplied_reference_ids", "native_verdict", "prompt_characters",
    "prompt_eval_count", "eval_count", "evaluation_id", "started_at_utc", "phase",
)


def summarize(group):
    truth = group.expected_classification
    predicted = group.predicted_classification
    successful = group.status.eq("completed")
    precision, recall, f1, support = precision_recall_fscore_support(
        truth, predicted, labels=CLASSES, zero_division=0
    )
    matrix = confusion_matrix(truth, predicted, labels=PREDICTIONS)[:len(CLASSES)]
    noncompliant = CLASSES.index("NON_COMPLIANT")
    false_approvals = int(matrix[noncompliant, CLASSES.index("COMPLIANT")])
    denominator = int(support[noncompliant])
    attempted = len(group)
    completed = int(successful.sum())
    return {
        "attempted": attempted, "completed": completed, "failed": attempted - completed,
        "accuracy": float(accuracy_score(truth, predicted)),
        "macro_precision": float(precision.mean()), "macro_recall": float(recall.mean()),
        "macro_f1": float(f1.mean()), "weighted_f1": float(f1 @ support / support.sum()),
        "completion_rate": completed / attempted, "failure_rate": (attempted - completed) / attempted,
        "false_approvals": false_approvals, "noncompliant_reference_count": denominator,
        "false_approval_rate": false_approvals / denominator if denominator else None,
        "mean_seconds": float(group.elapsed_seconds.mean()),
        "median_seconds": float(group.elapsed_seconds.median()),
        "total_seconds": float(group.elapsed_seconds.sum()),
        "mean_completed_seconds": float(group.loc[successful, "elapsed_seconds"].mean()) if completed else None,
        "total_llm_calls": int(group.llm_calls.sum()), "mean_llm_calls": float(group.llm_calls.mean()),
        "total_prompt_characters": int(group.prompt_characters.sum()),
        "reported_prompt_tokens": int(group.prompt_eval_count.sum()),
        "reported_output_tokens": int(group.eval_count.sum()),
        "per_class": {
            name: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(s)}
            for name, p, r, f, s in zip(CLASSES, precision, recall, f1, support, strict=True)
        },
        "confusion_matrix": matrix.tolist(),
    }


def calculate(out, phase):
    manifest = json.loads((out / "run_manifest.json").read_text(encoding="utf-8"))
    signature = manifest["signature"]
    rows = read_records(out / "raw_predictions.jsonl")
    data = pd.DataFrame(rows)
    case_count = signature["case_count"]
    phases = phase_approaches(phase)
    if len(data) != case_count * len(phases):
        raise ValueError(f"Checkpoint has {len(data)} rows. Expected {case_count * len(phases)}.")
    if signature["phase"] != phase or not data.phase.eq(phase).all():
        raise ValueError("Results do not belong to the requested phase.")
    if data.duplicated(["case_id", "approach"]).any() or set(data.approach) != set(phases):
        raise ValueError("Invalid case and approach grid.")
    if not data.groupby("case_id").size().eq(len(phases)).all():
        raise ValueError("All approaches must evaluate the same cases.")
    if not data.groupby("case_id").expected_classification.nunique().eq(1).all():
        raise ValueError("Reference labels differ between approaches.")
    if not data.expected_classification.isin(CLASSES).all() or not data.predicted_classification.isin(PREDICTIONS).all():
        raise ValueError("Unknown classification in checkpoint.")
    expected_status = data.predicted_classification.map(lambda value: "failed" if value == FAILURE else "completed")
    if not data.status.eq(expected_status).all():
        raise ValueError("Status and prediction disagree.")
    data["correct"] = data.expected_classification.eq(data.predicted_classification)
    by_approach = {name: summarize(data.loc[data.approach.eq(name)]) for name in phases}
    distribution = data.drop_duplicates("case_id").expected_classification.value_counts()
    metrics = {
        "phase": phase, "reference_case_count": case_count,
        "dataset_distribution": {name: int(distribution.get(name, 0)) for name in CLASSES},
        "reference_classes": list(CLASSES), "prediction_classes": list(PREDICTIONS),
        "approaches": by_approach,
    }
    review_status = signature.get("reference_review_status")
    if review_status:
        metrics["reference_review_status"] = review_status
    write_json(out / "summary_metrics.json", metrics)
    data = data.reindex(columns=DETAIL_COLUMNS)
    if review_status:
        data["reference_review_status"] = review_status
    for field in ("errors", "findings", "regulatory_references", "llm_call_errors", "unsupplied_reference_ids"):
        data[field] = data[field].map(
            lambda value: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else ""
        )
    data.to_csv(out / "detailed_results.csv", index=False, encoding="utf-8-sig")
    summary_rows = []
    per_class_rows = []
    for key, item in by_approach.items():
        summary_rows.append({"approach": key, "approach_name": APPROACHES[key], **{
            metric: value for metric, value in item.items() if metric not in {"per_class", "confusion_matrix"}
        }})
        per_class_rows.extend(
            {"approach": key, "class": label, **values} for label, values in item["per_class"].items()
        )
        pd.DataFrame(item["confusion_matrix"], index=CLASSES, columns=PREDICTIONS).to_csv(
            out / f"confusion_matrix_{key.lower()}.csv", index_label="reference_class"
        )
    summary = pd.DataFrame(summary_rows)
    if review_status:
        summary["reference_review_status"] = review_status
    summary.to_csv(out / "summary_metrics.csv", index=False)
    pd.DataFrame(per_class_rows).to_csv(out / "per_class_metrics.csv", index=False)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=PHASE_CASE_FILES)
    parser.add_argument("--results-dir", type=Path)
    args = parser.parse_args()
    out = args.results_dir or results_path(args.phase)
    metrics = calculate(out, args.phase)
    print(f"Wrote {args.phase} metrics for {metrics['reference_case_count']} cases to {out}")


if __name__ == "__main__":
    main()
