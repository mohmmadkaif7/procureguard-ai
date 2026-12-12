import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.requests import HTTPConnection

from agents.assessment import AGENT_LABELS, EvidenceCheck, build_verdict, check_evidence
from agents.prompts import (
    ACCOUNTABILITY_AGENT_PROMPT, BENCH_CHAT_PROMPT, CHIEF_JUSTICE_PROMPT, EQUITY_AGENT_PROMPT,
    LEGALITY_AGENT_PROMPT, MASTER_SYSTEM_PROMPT, SOCIAL_JUSTICE_AGENT_PROMPT,
    TENDER_PARSER_PROMPT, TRANSPARENCY_AGENT_PROMPT,
)
from config import APP_NAME, PROJECT_TITLE, settings
from models.schemas import (
    FINDING_TEXT_LIMIT, AgentEvaluation, AgentOpinion, AnalysisResult, ChatRequest, ChatResponse,
    CompleteAgentEvaluation, LegalityEvaluation,
    ParseTenderRequest, ProcurementCase, RegulatoryReference, Synthesis, SynthesisDraft, TenderExtraction,
)
from rag.knowledge_base import get_relevant_rules
from samples import SAMPLES
from utils.llm_client import (
    OllamaError, call_ollama, check_ollama, create_client, generate_structured, ollama_session, preload_ollama,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with create_client() as client:
        app.state.ollama_client = client
        try:
            if settings.OLLAMA_PRELOAD:
                try:
                    async with ollama_session(client):
                        await preload_ollama()
                except OllamaError as exc:
                    logger.warning("Optional Ollama preload failed (%s): %s", exc.code, exc)
            yield
        finally:
            del app.state.ollama_client


async def use_app_ollama(connection: HTTPConnection):
    async with ollama_session(getattr(connection.app.state, "ollama_client", None)):
        yield


app = FastAPI(
    title=APP_NAME, description=PROJECT_TITLE, version="1.1.0", lifespan=lifespan,
    dependencies=[Depends(use_app_ollama)],
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.frontend_origins, allow_methods=["*"], allow_headers=["*"]
)

AGENTS = {
    "transparency": (TRANSPARENCY_AGENT_PROMPT, {"gfr_144", "article_19", "gfr_161", "gfr_162"}),
    "equity": (EQUITY_AGENT_PROMPT, {"gfr_173", "gfr_153", "mse_policy"}),
    "legality": (LEGALITY_AGENT_PROMPT, {"gfr_149", "gfr_154_155", "gfr_161", "gfr_162", "gfr_166"}),
    "accountability": (ACCOUNTABILITY_AGENT_PROMPT, {"gfr_145", "gfr_166", "gfr_175"}),
    "social_justice": (SOCIAL_JUSTICE_AGENT_PROMPT, {"gfr_173", "article_48a"}),
}
Progress = Callable[[dict], Awaitable[None]]


@app.exception_handler(RequestValidationError)
async def validation_error(_request, exc: RequestValidationError):
    # Validation errors can contain submitted values that JSON cannot serialize.
    details = [{key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": details})


async def no_progress(event: dict) -> None:
    pass


async def assess_legality(
    case: ProcurementCase, case_context: str, references: list[RegulatoryReference], evidence: EvidenceCheck,
) -> AgentOpinion:
    sources = {ref.id: ref.summary for ref in references}
    violations = [item for item in evidence.violations if item.reference_id in sources]
    screening = {
        "mandatory_route_findings": [item.model_dump(include={"reference_id", "message"}) for item in violations],
        "record_gaps": evidence.missing,
    }
    prompt = (
        f"Declared case: {case_context}\n"
        f"Rules: {json.dumps(sources, ensure_ascii=False, separators=(',', ':'))}\n"
        f"Automated screening: {json.dumps(screening, ensure_ascii=False, separators=(',', ':'))}"
    )
    draft = await generate_structured(LegalityEvaluation, prompt, LEGALITY_AGENT_PROMPT)
    concern = draft.concern
    risks = [f"{item.reference_id}: {item.message}" for item in violations]
    gaps = list(evidence.route_gaps)
    if concern is not None:
        if concern.rule_id not in sources:
            gaps.append(f"Verify the rule basis for the reported route concern ({concern.rule_id}). {concern.issue}")
        elif concern.kind == "risk":
            risks.append(f"{concern.rule_id}: {concern.issue}")
        elif concern.issue not in gaps:
            gaps.append(f"{concern.rule_id}: {concern.issue}")
    risk = " ".join(dict.fromkeys(risks))
    missing = " ".join(dict.fromkeys(gaps))
    method = case.procurement_method.value.replace("_", " ")
    gem_use = {True: "used", False: "not used", None: "unverified"}[case.gem_used]
    availability = {True: "available", False: "unavailable", None: "unverified"}[case.gem_available]
    support = f"The record declares {method} at ₹{case.estimated_value:,.2f}. GeM was {gem_use}, with availability {availability}."
    if case.gem_used and case.gem_purchase_mode == "bid_or_auction":
        support += " The declared GeM mode is online bidding or reverse auction."
    excerpt = draft.evidence_quote
    if excerpt and any(excerpt in text for text in (case.case_notes, case.selection_reason)):
        support += f" Declared record: “{excerpt}”"
    recommendation = "Verify the declared route and approvals against the original procurement record."
    score = draft.score
    if violations:
        recommendation = violations[0].action
        score = min(score, 39)
    elif evidence.route_gaps:
        recommendation = evidence.route_gaps[0]
        score = min(score, 79)
    elif concern is not None:
        recommendation = "Verify the reported route concern against the original records and the applicable rule."
    return AgentOpinion(
        agent="legality", stance="review" if risk or missing else "clear", score=score,
        evidence=support, risk=risk, missing_information=missing, recommendation=recommendation,
    )


async def assess_specialist(name: str, prompt: str, role: str) -> AgentOpinion:
    instructions = MASTER_SYSTEM_PROMPT + "\n\n" + role
    draft = await generate_structured(AgentEvaluation, prompt, instructions)
    # Ollama can stop at the schema character limit with done_reason="stop".
    if max(len(draft.evidence), len(draft.recommendation)) >= FINDING_TEXT_LIMIT - 1:
        logger.warning("Specialist %s reached the finding field limit; requesting complete evidence", name)
        draft = await generate_structured(CompleteAgentEvaluation, prompt, instructions)
    return AgentOpinion.from_evaluation(name, draft)


def synthesis_findings(
    opinions: dict[str, AgentOpinion], screening: EvidenceCheck | None = None,
) -> dict:
    findings = {}
    for name, opinion in opinions.items():
        risk, gap = opinion.risk, opinion.missing_information
        if name == "legality" and screening is not None:
            risk, gap = screening.additional_route_concerns(opinion)
        concern = risk or gap
        finding = "risk" if opinion.risk else "missing_information" if opinion.missing_information else "clear"
        detail = {"finding": finding, "evidence": opinion.evidence}
        if concern and concern != opinion.evidence:
            detail["concern"] = concern
        if risk and gap:
            detail["record_gap"] = gap
        findings[name] = detail
    return findings


@ollama_session()
async def assess(case: ProcurementCase, progress: Progress = no_progress) -> AnalysisResult:
    references = get_relevant_rules(case)
    evidence = check_evidence(case)
    await progress({"status": "info", "message": "Checking local model availability."})
    try:
        await check_ollama()
    except OllamaError as exc:
        if not evidence.violations:
            raise
        failures = dict.fromkeys(AGENT_LABELS, str(exc))
        return AnalysisResult(
            case_id=case.tender_id, agent_opinions={}, failed_agents=failures,
            verdict=build_verdict(evidence, {}, failures), regulatory_references=references,
        )
    case_context = case.model_dump_json(exclude_none=True, exclude_defaults=True)
    opinions = {}
    failures = {}
    for name, (role, source_ids) in AGENTS.items():
        await progress({"status": "progress", "agent": name, "state": "analyzing"})
        try:
            sources = [ref for ref in references if ref.id in source_ids]
            if name == "legality":
                opinions[name] = await assess_legality(case, case_context, sources, evidence)
            else:
                summaries = "\n".join(ref.summary for ref in sources)
                prompt = f"Declared case: {case_context}\n\nSources in your remit:\n{summaries}"
                opinions[name] = await assess_specialist(name, prompt, role)
        except OllamaError as exc:
            logger.warning("Agent %s failed (%s)", name, exc.code)
            failures[name] = str(exc)
            await progress({"status": "progress", "agent": name, "state": "failed", "message": str(exc)})
        else:
            await progress({"status": "progress", "agent": name, "state": "completed"})

    name = "decision_synthesis"
    synthesis = None
    verdict = build_verdict(evidence, opinions, failures)
    if opinions:
        await progress({"status": "progress", "agent": name, "state": "analyzing"})
        record_gaps = evidence.missing
        if evidence.violations:
            follow_ups = [finding.action for finding in evidence.violations]
        elif verdict.verdict == "INCOMPLETE":
            follow_ups = ["Restore the local model and repeat the assessment."]
        elif verdict.verdict == "REVIEW_REQUIRED":
            follow_ups = record_gaps or ["Verify the specialist findings against the original records."]
            record_gaps = []
        else:
            follow_ups = ["Verify the original records and applicable circulars before making an award decision."]
        prompt = {
            "screening_status": verdict.verdict,
            "mandatory_findings": [finding.model_dump(exclude={"action"}) for finding in evidence.violations],
            "record_gaps": record_gaps,
            "unavailable_specialists": list(failures),
            "specialist_findings": synthesis_findings(opinions, evidence),
            "follow_ups": follow_ups,
        }
        try:
            draft = await generate_structured(
                SynthesisDraft, json.dumps(prompt, ensure_ascii=False, separators=(",", ":")), CHIEF_JUSTICE_PROMPT,
            )
        except OllamaError as exc:
            logger.warning("Decision synthesis failed (%s)", exc.code)
            failures[name] = str(exc)
            verdict = build_verdict(evidence, opinions, failures)
            await progress({"status": "progress", "agent": name, "state": "failed", "message": str(exc)})
        else:
            index = draft.follow_up_index
            if index >= len(follow_ups):
                logger.warning("Decision synthesis selected an unavailable follow-up index")
                index = 0
            synthesis = Synthesis(summary=draft.summary, recommendation=follow_ups[index])
            await progress({"status": "progress", "agent": name, "state": "completed"})
    else:
        failures[name] = "Decision synthesis could not start because no specialist evaluation finished."
        await progress({"status": "progress", "agent": name, "state": "failed", "message": failures[name]})

    return AnalysisResult(
        case_id=case.tender_id, agent_opinions=opinions, verdict=verdict, failed_agents=failures,
        regulatory_references=references, synthesis=synthesis,
    )


@app.get("/")
def root():
    return {"name": APP_NAME, "project": PROJECT_TITLE, "status": "running"}


@app.get("/health")
async def health():
    try:
        await check_ollama()
    except OllamaError as exc:
        return JSONResponse(
            status_code=503, content={"status": "unhealthy", "llm": exc.code, "message": str(exc)}
        )
    return {"status": "healthy", "llm": "connected", "model": settings.MODEL_NAME}


@app.post("/validate_case", response_model=ProcurementCase)
def validate_case(case: ProcurementCase):
    return case


@app.post("/analyze", response_model=AnalysisResult)
async def analyze_case(case: ProcurementCase):
    try:
        return await assess(case)
    except OllamaError as exc:
        raise HTTPException(status_code=exc.http_status, detail=str(exc)) from exc


@app.websocket("/ws/analyze")
async def websocket_analyze(websocket: WebSocket):
    origin = websocket.headers.get("origin")
    if origin and origin not in settings.frontend_origins:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        message = await asyncio.wait_for(websocket.receive(), timeout=15)
        if message["type"] == "websocket.disconnect":
            return
        raw = message.get("text")
        if raw is None:
            await websocket_error(websocket, "invalid_case", "Send the procurement case as a JSON text message.")
            return
        case = ProcurementCase.model_validate_json(raw)
        analysis = asyncio.create_task(assess(case, websocket.send_json))
        disconnect = asyncio.create_task(wait_for_disconnect(websocket))
        try:
            done, _ = await asyncio.wait({analysis, disconnect}, return_when=asyncio.FIRST_COMPLETED)
            if disconnect in done:
                return
            result = analysis.result()
        finally:
            for task in (analysis, disconnect):
                if not task.done():
                    task.cancel()
            await asyncio.gather(analysis, disconnect, return_exceptions=True)
        await websocket.send_json({"status": "complete", "result": result.model_dump(mode="json")})
        await websocket.close()
    except (WebSocketDisconnect, OSError):
        logger.info("Procurement review WebSocket disconnected")
    except ValidationError as exc:
        error = exc.errors(include_input=False, include_url=False, include_context=False)[0]
        location = ".".join(map(str, error["loc"]))
        message = f"Invalid case input ({location}). {error['msg']}" if location else error["msg"]
        await websocket_error(websocket, "invalid_case", message)
    except TimeoutError:
        await websocket_error(websocket, "case_timeout", "The server did not receive a case in time.")
    except OllamaError as exc:
        await websocket_error(websocket, exc.code, str(exc))
    except Exception:
        logger.exception("Unexpected procurement WebSocket error")
        await websocket_error(websocket, "analysis_error", "Analysis could not finish. Check the backend log and retry.")


async def wait_for_disconnect(websocket: WebSocket) -> None:
    while (await websocket.receive())["type"] != "websocket.disconnect":
        pass


async def websocket_error(websocket: WebSocket, code: str, message: str) -> None:
    try:
        await websocket.send_json({"status": "error", "code": code, "message": message})
        await websocket.close()
    except (WebSocketDisconnect, OSError):
        logger.info("Client disconnected before the error could be delivered (%s)", code)


@app.get("/sample-case-violation", response_model=ProcurementCase)
def sample_case_violation():
    return SAMPLES["violation"]


@app.get("/sample-case-compliant", response_model=ProcurementCase)
def sample_case_compliant():
    return SAMPLES["compliant"]


@app.get("/sample-case-emergency", response_model=ProcurementCase)
def sample_case_emergency():
    return SAMPLES["emergency"]


@app.post("/parse_tender", response_model=ProcurementCase)
async def parse_tender(request: ParseTenderRequest):
    try:
        await check_ollama()
        # Permit the extractor to return null when the document lacks required facts.
        extracted = await generate_structured(TenderExtraction, request.text, TENDER_PARSER_PROMPT, max_tokens=640)
        return ProcurementCase.model_validate(extracted.model_dump(exclude_none=True))
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, error["loc"])).replace("_", " ") for error in exc.errors())
        detail = f"Check these extracted fields in the manual form: {fields}." if fields else (
            "The extracted dates are inconsistent. Check the tender dates and use the manual form."
        )
        raise HTTPException(status_code=422, detail=detail) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=exc.http_status, detail=str(exc)) from exc


@app.post("/ask_bench", response_model=ChatResponse)
async def ask_bench(request: ChatRequest):
    if request.case_data.tender_id != request.verdict_data.case_id:
        raise HTTPException(status_code=422, detail="The assessment and tender IDs must match.")
    report = request.verdict_data
    context = {
        "case": request.case_data.model_dump(mode="json", exclude_none=True),
        "assessment": report.verdict.model_dump(),
        "agent_findings": {
            name: {"evidence": opinion.evidence, "score": opinion.score}
            for name, opinion in report.agent_opinions.items()
        },
        "sources": {
            ref.id: f"{ref.title}. {ref.summary}" for ref in get_relevant_rules(request.case_data)
        },
        "question": request.question,
    }
    try:
        answer = await call_ollama(json.dumps(context, ensure_ascii=False), BENCH_CHAT_PROMPT)
    except OllamaError as exc:
        raise HTTPException(status_code=exc.http_status, detail=str(exc)) from exc
    return {"answer": answer}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
