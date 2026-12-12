"""Compare one specialist or runtime option on development inputs with local Ollama."""

import argparse
import asyncio
import json
import runpy
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from common import append_record
from profile_phase2 import HostTrace

import main
from agents.assessment import check_evidence
from config import settings
from models.schemas import AgentEvaluation, AgentOpinion, ProcurementCase
from rag.knowledge_base import get_relevant_rules
from samples import SAMPLES
from utils import llm_client


def development_cases():
    return {
        **{key: ProcurementCase.model_validate(case) for key, case in SAMPLES.items()},
        "contradictory": ProcurementCase.model_validate({
            **SAMPLES["compliant"],
            "tender_id": "PG-DEV-ROUTE-CONFLICT",
            "gem_available": False,
            "case_notes": "The platform order shows an online auction. The availability search reports no qualifying "
                          "catalogue entry and the buyer has yet to reconcile the two records.",
        }),
        "route-advisory": ProcurementCase.model_validate({
            **SAMPLES["compliant"],
            "tender_id": "PG-DEV-UNSTATED-ORDER-ROUTE",
            "case_notes": "The platform file shows the declared auction cancelled without an award. A signed purchase "
                          "order instead names a direct email quotation and has no platform transaction number. "
                          "The cover sheet describes the purchase as the GeM auction recorded in the intake. "
                          "The file contains no declared route exception.",
        }),
        "ineligible": ProcurementCase.model_validate({
            **SAMPLES["compliant"],
            "tender_id": "PG-DEV-SELECTIVE-WAIVER",
            "case_notes": "The published criteria required an accredited thermal test. The signed evaluation records "
                          "that the recommended offer failed the mandatory test. The requirement was selectively "
                          "waived after bid opening without an authorised exception.",
            "recorded_evidence": {"selection_eligibility": "fails_without_exception"},
        }),
        "certificate": ProcurementCase.model_validate({
            **SAMPLES["compliant"],
            "tender_id": "PG-DEV-UNCERTAIN-CERTIFICATE",
            "case_notes": "The contract explicitly requires the declared energy rating. The certificate refers to "
                          "a different model suffix and the verification register is unavailable. The buyer paused "
                          "the order pending proof that the rating covers the selected offer.",
            "recorded_evidence": {"mandatory_specification": "unverified"},
        }),
        "other-offer": ProcurementCase.model_validate({
            **SAMPLES["compliant"],
            "tender_id": "PG-DEV-SEPARATE-OFFERS",
            "case_notes": "The item specification requires the published energy rating. The technical committee "
                          "rejected the third bidder because its certificate described a different device. "
                          "The committee verified the selected bidder's own certificate against the distinct offered "
                          "model and signed the report confirming it meets the required rating. Competent approval "
                          "and the public auction record are available.",
            "recorded_evidence": {"mandatory_specification": "verified", "approval": "recorded"},
        }),
    }


async def reset_runner(options, client):
    # Reset model-side prompt cache between probe blocks, then measure with the runner loaded.
    await llm_client.request(client, "POST", "/api/generate", json={
        "model": settings.MODEL_NAME, "keep_alive": 0,
    })
    for _ in range(20):
        residency = await llm_client.request(client, "GET", "/api/ps")
        if all(item["name"] != settings.MODEL_NAME for item in residency["models"]):
            break
        await asyncio.sleep(0.1)
    else:
        raise RuntimeError("Ollama did not unload the model between probe blocks.")
    payload = await llm_client.request(client, "POST", "/api/generate", json={
        "model": settings.MODEL_NAME, "keep_alive": settings.OLLAMA_KEEP_ALIVE, "stream": False,
        "options": {"num_ctx": 4096, **{k: v for k, v in options.items() if k != "num_predict"}},
    })
    return payload.get("load_duration")


async def probe(args, source_prompts, case, label, options, preload_duration):
    role = args.role
    _, source_ids = main.AGENTS[role]
    evidence = check_evidence(case)
    sources = [ref for ref in get_relevant_rules(case) if ref.id in source_ids]
    case_context = case.model_dump_json(exclude_none=True, exclude_defaults=True)
    trace = HostTrace(args.output_dir / "calls.jsonl", uuid4().hex, case.tender_id, "C")

    async def override(client, method, path, **kwargs):
        if path == "/api/chat":
            kwargs["json"]["options"].update(options)
        return await trace.observe(client, method, path, **kwargs)

    await trace.progress({"status": "progress", "agent": role, "state": "analyzing"})
    result = None
    error = None
    with patch.object(llm_client, "request", override):
        try:
            if args.study == "legality" and label == "candidate":
                result = await main.assess_legality(case, case_context, sources, evidence)
            else:
                body = f"Declared case: {case_context}\n\nSources in your remit:\n"
                body += "\n".join(ref.summary for ref in sources)
                if role == "legality":
                    checks = [finding.message for finding in evidence.violations] + evidence.missing
                    body += f"\nAutomated issues (empty means none): {json.dumps(checks, ensure_ascii=False)}"
                role_prompt = source_prompts[f"{role.upper()}_AGENT_PROMPT"]
                if args.study == "role" and label == "candidate":
                    role_prompt = args.candidate_prompt.read_text(encoding="utf-8").strip()
                system = source_prompts["MASTER_SYSTEM_PROMPT"] + "\n\n" + role_prompt
                draft = await llm_client.generate_structured(AgentEvaluation, body, system)
                result = AgentOpinion.from_evaluation(role, draft)
        except llm_client.OllamaError as exc:
            error = {"code": exc.code, "message": str(exc)}
        finally:
            await trace.progress({"status": "progress", "agent": role, "state": "failed" if error else "completed"})
    append_record(args.output_dir / "opinions.jsonl", {
        **trace.identity, "variant": label, "options": options, "preload_duration": preload_duration,
        "opinion": result.model_dump() if result else None, "error": error,
        "calls": len(trace.calls), "agent_seconds": trace.agent_seconds[role],
        "host_profile": trace.events[-1]["host_profile"],
        "mandatory_findings": [item.model_dump() for item in evidence.violations], "record_gaps": evidence.missing,
    })
    print(label, case.tender_id, role, result.stance if result else error, round(trace.agent_seconds[role], 2), flush=True)


async def run(args, source_prompts):
    cases = development_cases()
    async with llm_client.ollama_session() as client:
        if args.study == "runtime":
            trials = [
                ("default", {}), ("threads_6", {"num_thread": 6}), ("batch_128", {"num_batch": 128}),
                ("context_2048", {"num_ctx": 2048}), ("output_192", {"num_predict": 192}), ("default_repeat", {}),
            ]
            for label, options in trials:
                preload_duration = await reset_runner(options, client)
                await probe(args, source_prompts, cases["compliant"], label, options, preload_duration)
            await probe(args, source_prompts, cases["compliant"], "immediate_prompt_repeat", {}, None)
        else:
            for index, key in enumerate(args.cases):
                variants = ("reference", "candidate") if index % 2 == 0 else ("candidate", "reference")
                for label in variants:
                    preload_duration = await reset_runner({}, client)
                    await probe(args, source_prompts, cases[key], label, {}, preload_duration)


def main_cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", choices=("legality", "runtime", "role"), required=True)
    parser.add_argument("--role", choices=tuple(main.AGENTS), default="legality")
    parser.add_argument("--cases", nargs="+", choices=tuple(development_cases()),
                        default=["compliant", "violation", "emergency", "contradictory"])
    parser.add_argument("--reference-source", type=Path, required=True)
    parser.add_argument("--candidate-prompt", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.study == "legality" and args.role != "legality":
        parser.error("The legality study requires the Legality agent.")
    if args.study == "role" and not args.candidate_prompt:
        parser.error("Supply a candidate role prompt for the single-role study.")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    prompts = runpy.run_path(str(args.reference_source / "backend/agents/prompts.py"))
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(run(args, prompts))


if __name__ == "__main__":
    main_cli()
