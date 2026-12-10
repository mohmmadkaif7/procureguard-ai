import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx

import main
from agents.assessment import AGENT_LABELS, check_evidence
from agents.record_evidence import RecordText
from models.schemas import AgentEvaluation, ProcurementCase, SynthesisDraft
from samples import SAMPLES
from utils import llm_client


CLEAR = AgentEvaluation(
    evidence="The file documents the evaluation.", finding="clear",
    recommendation="Verify the signed record.", score=90,
)


def completed(content):
    return {"done": True, "done_reason": "stop", "message": {"content": content}}


class OllamaIntegrationTest(unittest.IsolatedAsyncioTestCase):
    async def test_session_reuses_client_for_health_preload_and_chat(self):
        requests = []

        def respond(request):
            body = json.loads(request.content) if request.content else None
            requests.append((request.url.path, body))
            if request.url.path == "/api/tags":
                return httpx.Response(200, json={"models": [{"name": llm_client.settings.MODEL_NAME}]})
            if request.url.path == "/api/generate":
                return httpx.Response(200, json={"done": True, "done_reason": "load"})
            return httpx.Response(200, json=completed(CLEAR.model_dump_json()))

        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            with patch.object(llm_client.settings, "OLLAMA_KEEP_ALIVE", "20m"):
                async with llm_client.ollama_session(client):
                    await llm_client.check_ollama()
                    await llm_client.preload_ollama()
                    result = await llm_client.generate_structured(AgentEvaluation, "Case", "Role")
            self.assertFalse(client.is_closed)
        self.assertIsNone(llm_client.active_client.get())
        self.assertEqual(result, CLEAR)
        self.assertEqual([path for path, _ in requests], ["/api/tags", "/api/generate", "/api/chat"])
        for _, body in requests[1:]:
            self.assertEqual(body["keep_alive"], "20m")
            self.assertEqual(body["options"]["num_ctx"], 4096)
            self.assertEqual(body["options"]["temperature"], 0)
        self.assertEqual(requests[-1][1]["format"], AgentEvaluation.model_json_schema())

    async def test_length_and_invalid_json_trigger_bounded_recovery(self):
        outputs = [{"done": True, "done_reason": "length"}, completed("{}"), completed(CLEAR.model_dump_json())]
        with (
            patch.object(llm_client, "request_generation", new=AsyncMock(side_effect=outputs)) as generate,
            patch.object(llm_client.settings, "OLLAMA_STRUCTURED_RETRIES", 2),
        ):
            result = await llm_client.generate_structured(AgentEvaluation, "Case", "Role")
        self.assertEqual(result, CLEAR)
        self.assertEqual(
            [call.args[1]["options"]["num_predict"] for call in generate.await_args_list], [320, 512, 704],
        )
        with (
            patch.object(llm_client, "request_generation", new=AsyncMock(return_value=outputs[0])) as generate,
            patch.object(llm_client.settings, "OLLAMA_STRUCTURED_RETRIES", 0),
        ):
            with self.assertRaisesRegex(llm_client.OllamaError, "valid structured response"):
                await llm_client.generate_structured(AgentEvaluation, "Case", "Role")
            generate.assert_awaited_once()

    async def test_read_timeout_is_not_replayed(self):
        failure = llm_client.OllamaError("ollama_timeout", "Ollama timed out.", 504)
        with patch.object(llm_client, "request_generation", new=AsyncMock(side_effect=failure)) as generate:
            with self.assertRaises(llm_client.OllamaError) as error:
                await llm_client.generate_structured(AgentEvaluation, "Case", "Role")
        self.assertIs(error.exception, failure)
        generate.assert_awaited_once()

    async def test_queue_timeout_never_sends_a_generation(self):
        slot = asyncio.Lock()
        async with slot:
            with (
                patch.object(llm_client, "generation_slot", slot),
                patch.object(llm_client.settings, "OLLAMA_QUEUE_TIMEOUT_SECONDS", 0.01),
                patch.object(llm_client, "request", new=AsyncMock()) as request,
            ):
                with self.assertRaises(llm_client.OllamaError) as error:
                    await llm_client.call_ollama("Case", "Role")
                self.assertEqual(error.exception.code, "ollama_busy")
                request.assert_not_awaited()
                self.assertTrue(slot.locked())

    async def test_cancelled_client_keeps_generation_slot_until_request_settles(self):
        started = asyncio.Event()
        release = asyncio.Event()
        requests = []

        async def request(_client, _method, _path, *, json):
            requests.append(json)
            started.set()
            await release.wait()
            return completed("result")

        async with httpx.AsyncClient() as client, llm_client.ollama_session(client):
            with (
                patch.object(llm_client, "request", side_effect=request),
                patch.object(llm_client, "generation_slot", asyncio.Lock()),
            ):
                first = asyncio.create_task(llm_client.call_ollama("First", "Role"))
                await started.wait()
                first.cancel()
                second = asyncio.create_task(llm_client.call_ollama("Second", "Role"))
                await asyncio.sleep(0)
                self.assertEqual(len(requests), 1)
                release.set()
                with self.assertRaises(asyncio.CancelledError):
                    await first
                self.assertEqual(await second, "result")
                self.assertEqual(len(requests), 2)


class AssessmentPipelineTest(unittest.IsolatedAsyncioTestCase):
    async def test_specialists_share_validated_input_and_synthesis_retains_evidence(self):
        case = ProcurementCase.model_validate(SAMPLES["violation"])
        opinions = (
            CLEAR, CLEAR.model_copy(update={"finding": "risk", "evidence": "Mandatory criterion was waived."}),
            CLEAR, CLEAR.model_copy(update={"finding": "missing_information", "evidence": "Sanction is unavailable."}),
            CLEAR,
        )
        draft = SynthesisDraft(summary="The route failed mandatory checks.", follow_up_index=1)
        progress = AsyncMock()
        with (
            patch.object(main, "check_ollama", new=AsyncMock()),
            patch.object(main, "generate_structured", new=AsyncMock(side_effect=[*opinions, draft])) as generate,
            patch.object(main, "check_evidence", wraps=check_evidence) as evidence_check,
        ):
            result = await main.assess(case, progress)

        self.assertEqual(evidence_check.call_count, 1)
        self.assertEqual(result.verdict.verdict, "NON_COMPLIANT")
        self.assertEqual(result.synthesis.summary, draft.summary)
        self.assertEqual(result.synthesis.recommendation, result.verdict.critical_issues[1].action)
        calls = generate.await_args_list
        self.assertEqual(len(calls), 6)
        case_json = case.model_dump_json(exclude_none=True, exclude_defaults=True)
        for call in calls[:-1]:
            self.assertIn(f"Declared case: {case_json}", call.args[1])
        self.assertEqual(len({call.args[2] for call in calls[:-1]}), 5)
        self.assertIs(calls[-1].args[0], SynthesisDraft)
        prompt = json.loads(calls[-1].args[1])
        self.assertEqual(prompt["screening_status"], result.verdict.verdict)
        self.assertEqual(
            prompt["mandatory_findings"], [item.model_dump(exclude={"action"}) for item in result.verdict.critical_issues],
        )
        self.assertEqual(prompt["follow_ups"], [item.action for item in result.verdict.critical_issues])
        self.assertEqual(prompt["record_gaps"], check_evidence(case).missing)
        for agent, evaluation in zip(main.AGENTS, opinions, strict=True):
            self.assertEqual(prompt["specialist_findings"][agent], evaluation.model_dump(exclude={"score", "recommendation"}))
            self.assertEqual(result.agent_opinions[agent].evidence, evaluation.evidence)
            self.assertEqual(result.agent_opinions[agent].recommendation, evaluation.recommendation)
        self.assertEqual(
            [(event["agent"], event["state"]) for call in progress.await_args_list
             if (event := call.args[0])["status"] == "progress"],
            [(agent, state) for agent in AGENT_LABELS for state in ("analyzing", "completed")],
        )

    async def test_out_of_range_synthesis_index_uses_a_verifiable_follow_up(self):
        case = ProcurementCase.model_validate(SAMPLES["compliant"])
        draft = SynthesisDraft(summary="The documented selection passed the screening checks.", follow_up_index=8)
        with (
            patch.object(main, "check_ollama", new=AsyncMock()),
            patch.object(main, "generate_structured", new=AsyncMock(side_effect=[CLEAR] * 5 + [draft])),
        ):
            result = await main.assess(case)
        self.assertEqual(result.verdict.verdict, "COMPLIANT")
        self.assertEqual(result.synthesis.recommendation, result.verdict.mandatory_actions[-1])
        self.assertFalse(result.failed_agents)

    async def test_failed_synthesis_preserves_mandatory_violations_and_blocks_clear_verdict(self):
        failure = llm_client.OllamaError("invalid_model_output", "Invalid synthesis.")
        for sample, expected in (("violation", "NON_COMPLIANT"), ("compliant", "INCOMPLETE")):
            case = ProcurementCase.model_validate(SAMPLES[sample])
            with (
                patch.object(main, "check_ollama", new=AsyncMock()),
                patch.object(main, "generate_structured", new=AsyncMock(side_effect=[CLEAR] * 5 + [failure])),
            ):
                result = await main.assess(case)
            self.assertEqual(result.verdict.verdict, expected)
            self.assertEqual(result.verdict.critical_issues, check_evidence(case).violations)
            self.assertIsNone(result.synthesis)
            self.assertEqual(result.failed_agents, {"decision_synthesis": str(failure)})

    def test_repeated_rule_checks_reuse_clauses_within_the_same_record(self):
        first = RecordText("Authority approval is unverified.", "Evaluation records are signed.")
        second = RecordText("Authority approval is signed.", "Evaluation records are signed.")
        self.assertIs(first.clauses, first.clauses)
        self.assertTrue(first.uncertain("approval"))
        self.assertFalse(second.uncertain("approval"))


class AppClientTest(unittest.IsolatedAsyncioTestCase):
    async def test_rest_analysis_preserves_public_synthesis_schema(self):
        draft = SynthesisDraft(summary="The route failed mandatory checks.", follow_up_index=0)
        with (
            patch.object(main, "check_ollama", new=AsyncMock()),
            patch.object(main, "generate_structured", new=AsyncMock(side_effect=[CLEAR] * 5 + [draft])),
        ):
            transport = httpx.ASGITransport(app=main.app)
            async with main.lifespan(main.app), httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await api.post("/analyze", json=SAMPLES["violation"])
        self.assertEqual(response.status_code, 200)
        report = response.json()
        self.assertEqual(report["verdict"]["verdict"], "NON_COMPLIANT")
        self.assertEqual(report["synthesis"], {
            "summary": draft.summary,
            "recommendation": report["verdict"]["critical_issues"][0]["action"],
        })

    async def test_lifespan_reuses_and_closes_client_and_handles_optional_preload_failure(self):
        client = httpx.AsyncClient()
        seen = []

        async def check():
            seen.append(llm_client.active_client.get())

        preload = AsyncMock(side_effect=llm_client.OllamaError("model_missing", "Missing model."))
        with (
            patch.object(main, "create_client", return_value=client),
            patch.object(main, "settings", SimpleNamespace(OLLAMA_PRELOAD=True, MODEL_NAME="test-model")),
            patch.object(main, "preload_ollama", preload),
            patch.object(main, "check_ollama", side_effect=check),
        ):
            transport = httpx.ASGITransport(app=main.app)
            async with main.lifespan(main.app), httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                self.assertEqual((await api.get("/health")).status_code, 200)
                self.assertEqual((await api.get("/health")).status_code, 200)
                self.assertFalse(client.is_closed)
        self.assertTrue(client.is_closed)
        self.assertEqual(seen, [client, client])
        preload.assert_awaited_once()
