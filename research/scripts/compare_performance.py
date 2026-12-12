"""Compare completed six-agent runs on the frozen optimization cases."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from common import RESEARCH, read_records, write_json

SPECIALISTS = ("transparency", "equity", "legality", "accountability", "social_justice")
AGENTS = (*SPECIALISTS, "decision_synthesis")
NANOSECONDS = 1_000_000_000


def read_run(directory):
    def load(name):
        return json.loads((directory / name).read_text(encoding="utf-8"))

    manifest = load("run_manifest.json")
    signature = manifest["signature"]
    rows = read_records(directory / "raw_predictions.jsonl")
    if (
        signature["phase"] != "optimization" or len(rows) != signature["case_count"]
        or len({row["case_id"] for row in rows}) != len(rows)
        or any(row["approach"] != "C" or row["phase"] != "optimization" for row in rows)
    ):
        raise ValueError(f"{directory} has no complete frozen six-agent run.")
    calls = defaultdict(list)
    for row in read_records(directory / "ollama_calls.jsonl"):
        calls[row["evaluation_id"]].append(row)
    for row in rows:
        case_calls = calls[row["evaluation_id"]]
        if len(case_calls) != row["llm_calls"] or any(call["case_id"] != row["case_id"] for call in case_calls):
            raise ValueError(f"{directory} has mismatched inference traces for {row['case_id']}.")
    return manifest, rows, calls, load("summary_metrics.json")["approaches"]["C"]


def metric_totals(records, fields):
    totals = {}
    for field in fields:
        values = [record.get(field) for record in records]
        totals[field] = sum(values) if values and all(value is not None for value in values) else None
    return totals


NETWORK_FIELDS = ("elapsed_seconds", "tcp_connections", "tcp_connect_seconds")
CALL_FIELDS = (
    *NETWORK_FIELDS, "prompt_eval_count", "prompt_eval_cached_count", "eval_count",
    "load_duration", "prompt_eval_duration", "eval_duration", "total_duration",
)


def group_latency(rows):
    if not rows:
        return None
    seconds = [row["elapsed_seconds"] for row in rows]
    return {"cases": len(rows), "mean_seconds": mean(seconds), "median_seconds": median(seconds)}


def summarize_role(role, grouped_calls, rows):
    calls = [call for group in grouped_calls for call in group]
    totals = metric_totals(calls, CALL_FIELDS)
    host = []
    agent_seconds = []
    for row in rows:
        if role in row.get("agent_seconds", {}):
            agent_seconds.append(row["agent_seconds"][role])
        host.extend(event["host_profile"] for event in row.get("progress_events", [])
                    if event.get("agent") == role and "host_profile" in event)
    cpu = [measurement["mean_system_cpu_percent"] for measurement in host
           if measurement["mean_system_cpu_percent"] is not None]
    phases = {name: totals[field] for name, field in (
        ("prompt_processing", "prompt_eval_duration"), ("token_generation", "eval_duration"),
    ) if totals[field] is not None}
    return {
        "cases": len(grouped_calls),
        "calls": len(calls),
        "extra_attempts": sum(len(group) - 1 for group in grouped_calls),
        "cases_with_extra_attempts": sum(len(group) > 1 for group in grouped_calls),
        "mean_http_seconds_per_case": totals["elapsed_seconds"] / len(grouped_calls) if grouped_calls else None,
        "mean_total_agent_seconds_per_case": mean(agent_seconds) if agent_seconds else None,
        "generated_tokens_per_second": totals["eval_count"] * NANOSECONDS / totals["eval_duration"]
        if totals["eval_count"] is not None and totals["eval_duration"] else None,
        "larger_inference_stage": max(phases, key=phases.get) if phases else None,
        "mean_system_cpu_percent": mean(cpu) if cpu else None,
        "peak_sampled_system_used_physical_bytes": max(
            (measurement["peak_sampled_used_physical_bytes"] for measurement in host), default=None,
        ),
        "totals": totals,
    }


def summarize_run(manifest, rows, calls):
    by_role = defaultdict(list)
    all_calls = []
    for row in rows:
        by_case = defaultdict(list)
        for call in calls[row["evaluation_id"]]:
            if "prompt_eval_cached_count" not in call:
                try:
                    raw = json.loads(call.get("raw_response") or "null")
                except ValueError:
                    raw = None
                if isinstance(raw, dict) and "prompt_eval_cached_count" in raw:
                    call["prompt_eval_cached_count"] = raw["prompt_eval_cached_count"]
            by_case[call["role"]].append(call)
            all_calls.append(call)
        for role, agent_calls in by_case.items():
            by_role[role].append(agent_calls)

    cold, warm, unknown = [], [], []
    # The trace reports runner load rather than whether the OS file cache was cold.
    # A full load takes seconds on the profiled laptop and resident loads take milliseconds.
    for row in rows:
        durations = [call.get("load_duration") for call in calls[row["evaluation_id"]]]
        if any(value is not None and value >= NANOSECONDS for value in durations):
            cold.append(row)
        elif durations and all(value is not None for value in durations):
            warm.append(row)
        else:
            unknown.append(row)
    return {
        "all_calls": metric_totals(all_calls, CALL_FIELDS),
        "cold_model_cases": [row["case_id"] for row in cold],
        "cold_model_latency": group_latency(cold),
        "warm_model_latency": group_latency(warm),
        "unknown_residency_cases": [row["case_id"] for row in unknown],
        "models_loaded_at_start": manifest["environment"].get("loaded_models_at_start"),
        "availability_requests": metric_totals(
            [probe for row in rows for probe in row.get("availability_requests", [])], NETWORK_FIELDS,
        ),
        "roles": {role: summarize_role(role, by_role[role], rows) for role in AGENTS},
    }


def evidence_shape(row):
    report = row.get("production_report") or {}
    opinions = report.get("agent_opinions", {})
    complete = {
        agent for agent, opinion in opinions.items()
        if all(opinion.get(field, "").strip() for field in ("evidence", "recommendation"))
    }
    synthesis = report.get("synthesis") or {}
    synthesis_complete = all(synthesis.get(field, "").strip() for field in ("summary", "recommendation"))
    return {
        "complete_specialists": [agent for agent in SPECIALISTS if agent in complete],
        "complete_synthesis": synthesis_complete,
        "full_agent_completion": (
            set(SPECIALISTS) == complete == set(opinions) and synthesis_complete and not report.get("failed_agents")
        ),
        "mandatory_findings": report.get("verdict", {}).get("critical_issues"),
        "regulatory_reference_ids": [reference["id"] for reference in report.get("regulatory_references", [])],
    }


def checked_follow_up(row, calls):
    synthesis_calls = [call for call in calls if call.get("role") == "decision_synthesis"]
    if not synthesis_calls:
        return None
    try:
        prompt = json.loads(synthesis_calls[-1]["request"]["messages"][-1]["content"])
        choices = prompt["follow_ups"]
    except (KeyError, ValueError, IndexError, TypeError):
        return None
    synthesis = (row.get("production_report") or {}).get("synthesis") or {}
    return synthesis.get("recommendation") in choices


def compare(before_dir, after_dir):
    before_manifest, old_rows, old_calls, old_metrics = read_run(before_dir)
    after_manifest, new_rows, new_calls, new_metrics = read_run(after_dir)
    for key in ("case_sha256", "label_sha256", "freeze_sha256", "model_digest", "ollama_version", "python", "packages"):
        if before_manifest["signature"][key] != after_manifest["signature"][key]:
            raise ValueError(f"Benchmark signatures differ on {key}.")
    for key in ("processor", "installed_ram_bytes", "logical_processors"):
        if before_manifest["environment"][key] != after_manifest["environment"][key]:
            raise ValueError(f"Benchmark hardware differs on {key}.")

    by_case = {row["case_id"]: row for row in new_rows}
    cases = []
    for before in old_rows:
        after = by_case[before["case_id"]]
        expected = before["expected_classification"]
        if expected != after["expected_classification"]:
            raise ValueError(f"Reference classification changed for {before['case_id']}.")
        cases.append({
            "case_id": before["case_id"], "expected": expected,
            "before": before["predicted_classification"], "after": after["predicted_classification"],
            "before_seconds": before["elapsed_seconds"], "after_seconds": after["elapsed_seconds"],
            "before_evidence": evidence_shape(before), "after_evidence": evidence_shape(after),
            "after_synthesis_recommendation_in_supplied_follow_ups": checked_follow_up(
                after, new_calls[after["evaluation_id"]],
            ),
        })
    before_details = summarize_run(before_manifest, old_rows, old_calls)
    after_details = summarize_run(after_manifest, new_rows, new_calls)
    return {
        "before": {"metrics": old_metrics, "inference": before_details},
        "after": {"metrics": new_metrics, "inference": after_details},
        "cases": cases,
        "checks": {
            "accuracy_preserved": new_metrics["accuracy"] >= old_metrics["accuracy"],
            "macro_f1_preserved": new_metrics["macro_f1"] >= old_metrics["macro_f1"],
            "no_new_false_approvals": not any(
                row["expected"] == "NON_COMPLIANT" and row["before"] != "COMPLIANT" and row["after"] == "COMPLIANT"
                for row in cases
            ),
            "previously_correct_safety_critical_verdicts_preserved": all(
                row["after"] == row["expected"]
                for row in cases if row["before"] == row["expected"] and row["expected"] != "COMPLIANT"
            ),
            "all_six_agents_completed_every_case": all(row["after_evidence"]["full_agent_completion"] for row in cases),
            "mandatory_findings_unchanged": all(
                row["before_evidence"]["mandatory_findings"] == row["after_evidence"]["mandatory_findings"]
                and row["after_evidence"]["mandatory_findings"] is not None
                for row in cases
            ),
            "regulatory_references_unchanged": all(
                row["before_evidence"]["regulatory_reference_ids"] == row["after_evidence"]["regulatory_reference_ids"]
                for row in cases
            ),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, default=RESEARCH / "results" / "optimization")
    parser.add_argument("--after", type=Path, default=RESEARCH / "results" / "phase-1")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    comparison = compare(args.before, args.after)
    write_json(args.output, comparison)
    for check, passed in comparison["checks"].items():
        print(f"{check}: {'PASS' if passed else 'FAIL'}")


if __name__ == "__main__":
    main()
