"""Run or resume one phase of the real sequential Ollama experiment."""

import argparse
import asyncio
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from uuid import uuid4

from common import (
    CLASSES, DATASET, FAILURE, PHASE_CASE_FILES, append_record, file_hash, input_path, phase_approaches, read_cases,
    read_labels, read_records, results_path, write_json,
)

from filelock import FileLock

from approaches import OllamaTrace, model_a, model_b, model_c
from config import settings
from environment import capture_environment
from select_reduced import REDUCED, validate_selection
from utils import llm_client


def utc_now():
    return datetime.now(timezone.utc).isoformat()


async def evaluate(case, approach, trace_path):
    start = time.perf_counter()
    started_at = utc_now()
    evaluation_id = uuid4().hex
    trace = OllamaTrace(trace_path, evaluation_id, case.tender_id, approach)
    verdict = FAILURE
    result = {}
    try:
        if approach == "A":
            verdict, result = model_a(case)
        else:
            # This replaces the request function only with a tracing delegate to itself.
            with patch.object(llm_client, "request", trace.observe):
                if approach == "B":
                    verdict, result = await model_b(case)
                else:
                    verdict, result = await model_c(case, trace.progress)
    except llm_client.OllamaError as exc:
        result["errors"] = {"evaluation": {"code": exc.code, "message": str(exc)}}
    except OSError:
        raise
    except Exception as exc:
        result["errors"] = {"evaluation": {"code": type(exc).__name__, "message": str(exc)}}

    for key in ("prompt_characters", "prompt_eval_count", "eval_count"):
        # Missing Ollama token counters stay missing when no generation reports them.
        counts = [call[key] for call in trace.calls if isinstance(call.get(key), int)]
        result[key] = sum(counts) if counts else (0 if not trace.calls else None)
    return {
        **result, "case_id": case.tender_id, "approach": approach, "evaluation_id": evaluation_id,
        "started_at_utc": started_at, "elapsed_seconds": time.perf_counter() - start,
        "native_verdict": verdict if verdict != FAILURE else None,
        "predicted_classification": verdict if verdict in CLASSES else FAILURE,
        "status": "completed" if verdict in CLASSES else "failed",
        "llm_calls": len(trace.calls), "progress_events": trace.events,
        "agent_seconds": trace.agent_seconds, "availability_requests": trace.availability,
        "llm_call_errors": [
            {"role": call["role"], "call_number": call["call_number"], **call["error"]}
            for call in trace.calls if "error" in call
        ],
    }


async def run(cases, labels, out, previous, phase):
    async with llm_client.ollama_session():
        for case in cases:
            for approach in phase_approaches(phase):
                if (case.tender_id, approach) in previous:
                    continue
                print(f"{case.tender_id} {approach} started", flush=True)
                record = await evaluate(case, approach, out / "ollama_calls.jsonl")
                expected = labels[case.tender_id]["expected_classification"]
                record.update(phase=phase, expected_classification=expected,
                              correct=record["predicted_classification"] == expected)
                append_record(out / "raw_predictions.jsonl", record)
                print(f"{case.tender_id} {approach} {record['predicted_classification']} "
                      f"{record['elapsed_seconds']:.2f}s calls={record['llm_calls']}", flush=True)


def verify_checkpoint(out, cases, labels, phase):
    rows = read_records(out / "raw_predictions.jsonl", recover=True)
    keys = set()
    expected_keys = {(case.tender_id, approach) for case in cases for approach in phase_approaches(phase)}
    for row in rows:
        key = row["case_id"], row["approach"]
        if (key in keys or key not in expected_keys or row["phase"] != phase
                or row["expected_classification"] != labels[row["case_id"]]["expected_classification"]):
            raise ValueError(f"Invalid checkpoint row for {key}.")
        keys.add(key)
    read_records(out / "ollama_calls.jsonl", recover=True)
    return keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=PHASE_CASE_FILES)
    parser.add_argument("--reviewed-labels", type=Path, help="Independently reviewed benchmark CSV.")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--require-cold", action="store_true", help="Require the model to be unloaded at run start.")
    args = parser.parse_args()

    cases_path = input_path(args.phase)
    cases = read_cases(cases_path)
    if args.phase == "benchmark":
        if not args.reviewed_labels:
            parser.error("The benchmark requires --reviewed-labels after independent review.")
        labels_path = args.reviewed_labels
    else:
        if args.reviewed_labels:
            parser.error("--reviewed-labels is only used for the benchmark.")
        labels_path = DATASET / {
            "pilot": "pilot_reference_labels.csv", "reduced": "reduced/reference_labels.csv",
            "optimization": "optimization/reference_labels.csv",
            "phase2-provisional": "phase-2/reference_labels.csv",
        }[args.phase]
    if args.phase == "reduced":
        validate_selection()
    labels = read_labels(labels_path, cases)
    if args.phase == "benchmark" and any(
        row["review_status"] != "INDEPENDENTLY_REVIEWED" for row in labels.values()
    ):
        parser.error("All benchmark rows require review_status=INDEPENDENTLY_REVIEWED.")
    if len(cases) != {"pilot": 3, "benchmark": 30, "reduced": 15, "optimization": 12,
                      "phase2-provisional": 6}[args.phase]:
        parser.error(f"Unexpected input count for {args.phase}.")
    if args.phase != "benchmark" and Counter(
        row["expected_classification"] for row in labels.values()
    ) != dict.fromkeys(CLASSES, len(cases) // len(CLASSES)):
        parser.error(f"The {args.phase} phase requires balanced reference labels.")
    if settings.MODEL_NAME != "llama3.2:3b" or urlsplit(settings.OLLAMA_URL).hostname not in {
        "localhost", "127.0.0.1", "::1"
    }:
        parser.error("Use the local Ollama endpoint and llama3.2:3b for this experiment.")
    out = args.output_dir or results_path(args.phase)
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "run_manifest.json"
    with FileLock(out / ".evaluation.lock", timeout=0):
        if args.resume != manifest_path.exists():
            parser.error("Use --resume for an existing run or omit it for a new run.")
        if not args.resume and any((out / name).exists() for name in ("raw_predictions.jsonl", "ollama_calls.jsonl")):
            parser.error("The output directory contains records without a manifest.")
        environment = capture_environment()
        if args.require_cold and any(
            item["name"] == settings.MODEL_NAME for item in environment["loaded_models_at_start"]
        ):
            parser.error("The configured model is already loaded.")
        execution_packages = ("fastapi", "starlette", "httpx", "pydantic", "pydantic-settings")
        signature = {
            "phase": args.phase, "case_count": len(cases), "case_sha256": file_hash(cases_path),
            "label_sha256": file_hash(labels_path), "backend_sha256": environment["backend_sha256"],
            "scripts_sha256": {
                name: file_hash(Path(__file__).with_name(name))
                for name in ("run_evaluation.py", "approaches.py", "common.py", "environment.py")
            },
            "ollama_version": environment["ollama_version"], "model_digest": environment["model"]["digest"],
            "ollama_timeout_seconds": environment["ollama_timeout_seconds"],
            "ollama_policy": environment["ollama_policy"],
            "python": environment["python"],
            "packages": {name: environment["packages"][name] for name in execution_packages},
        }
        if args.phase == "reduced":
            signature["selection_sha256"] = file_hash(REDUCED / "selection.json")
            signature["reference_review_status"] = "PROVISIONAL"
        if args.phase in {"optimization", "phase2-provisional"}:
            freeze_path = cases_path.parent / "freeze.json"
            frozen = json.loads(freeze_path.read_text(encoding="utf-8"))
            if frozen["case_sha256"] != signature["case_sha256"] or frozen["label_sha256"] != signature["label_sha256"]:
                parser.error("The evaluation inputs do not match the frozen holdout.")
            if any(row["review_status"] != "PROVISIONAL" for row in labels.values()):
                parser.error("Frozen holdout labels must preserve their provisional status.")
            signature["freeze_sha256"] = file_hash(freeze_path)
            signature["reference_review_status"] = "PROVISIONAL"
        if args.resume:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest["signature"] != signature:
                parser.error("Run inputs or inference configuration changed. Use a new output directory.")
            manifest["resumes"].append({"at_utc": utc_now(), "environment": environment})
        else:
            manifest = {"started_at_utc": utc_now(), "signature": signature,
                        "environment": environment, "resumes": []}
        previous = verify_checkpoint(out, cases, labels, args.phase)
        write_json(manifest_path, manifest)
        expected_rows = len(cases) * len(phase_approaches(args.phase))
        print(f"{args.phase} checkpoint: {len(previous)}/{expected_rows} rows", flush=True)
        if len(previous) < expected_rows:
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(run(cases, labels, out, previous, args.phase))


if __name__ == "__main__":
    main()
