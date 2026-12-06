"""Live integration checks. Run against the application and the real Ollama model."""

import argparse
import asyncio
import json

import httpx
import websockets

SPECIALISTS = {"transparency", "equity", "legality", "accountability", "social_justice"}


async def review(ws_url, case):
    progress = {}
    async with websockets.connect(ws_url, origin="http://localhost:3000") as websocket:
        await websocket.send(json.dumps(case))
        async for raw in websocket:
            event = json.loads(raw)
            if event["status"] == "progress":
                agent, state = event["agent"], event["state"]
                print(f"  {agent}: {state}", flush=True)
                progress.setdefault(agent, []).append(state)
            if event["status"] in {"complete", "error"}:
                await websocket.wait_closed()
                return event, progress
    raise AssertionError("The WebSocket closed without a terminal event.")


async def verify(url, unavailable):
    ws_url = url.replace("http", "ws", 1) + "/ws/analyze"
    async with httpx.AsyncClient(base_url=url, timeout=180, trust_env=False) as client:
        health = await client.get("/health")
        if unavailable:
            assert health.status_code == 503 and health.json()["llm"] == "ollama_unavailable", health.text
            sample_response = await client.get("/sample-case-compliant")
            sample_response.raise_for_status()
            case = sample_response.json()
            event, _ = await review(ws_url, case)
            assert event["status"] == "error" and event["code"] == "ollama_unavailable", event
            assert event["message"].strip(), event
            response = await client.post("/analyze", json=case)
            assert response.status_code == 503 and response.json()["detail"], response.text
            print("PASS: unavailable Ollama over health, WebSocket and REST", flush=True)
            return

        health.raise_for_status()
        assert health.json()["model"] == "llama3.2:3b", health.text
        print("PASS: real Ollama health", flush=True)
        invalid, _ = await review(ws_url, {"estimated_value": -5})
        assert invalid["status"] == "error" and invalid["code"] == "invalid_case", invalid
        assert invalid["message"].strip(), invalid
        response = await client.post("/validate_case", json={"estimated_value": -5})
        assert response.status_code == 422, response.text
        print("PASS: invalid input over WebSocket and REST", flush=True)

        parsed = await client.post("/parse_tender", json={"text": (
            "Tender ID PG-2026-010. Title: Office chair supply. Department: Ministry of Finance. "
            "Estimated value INR 750000. Procurement method: open tender. "
            "Publication date 2026-01-07. No award or bid information is available yet."
        )})
        parsed.raise_for_status()
        draft = parsed.json()
        assert draft["tender_id"] == "PG-2026-010" and draft["estimated_value"] == 750_000, draft
        assert draft["procurement_method"] == "open_tender" and draft["publication_date"] == "2026-01-07", draft
        assert not draft["bids"] and not draft["selected_vendor"], draft
        print("PASS: tender text extraction with real Ollama", flush=True)

        scenarios = {
            "compliant": "COMPLIANT", "violation": "NON_COMPLIANT", "emergency": "REVIEW_REQUIRED"
        }
        for name, expected in scenarios.items():
            sample_response = await client.get(f"/sample-case-{name}")
            sample_response.raise_for_status()
            case = sample_response.json()
            print(f"Reviewing {name} ({case['tender_id']})", flush=True)
            event, progress = await review(ws_url, case)
            assert event["status"] == "complete", event
            result = event["result"]
            assert result["verdict"]["verdict"] == expected, json.dumps(result, ensure_ascii=True)
            assert result["synthesis"]["summary"] and not result["failed_agents"], result
            assert set(result["agent_opinions"]) == SPECIALISTS, result
            assert set(progress) == SPECIALISTS | {"decision_synthesis"}, progress
            assert all(states == ["analyzing", "completed"] for states in progress.values()), progress
            assert all(ref["url"].startswith("https://") for ref in result["regulatory_references"]), result
            if name == "violation":
                assert {issue["reference_id"] for issue in result["verdict"]["critical_issues"]} >= {
                    "gfr_149", "gfr_162"
                }, result
                response = await client.post("/ask_bench", json={
                    "case_data": case, "verdict_data": result,
                    "question": "Which reported facts made this limited tender non-compliant?",
                })
                response.raise_for_status()
                assert response.json()["answer"].strip()
                print("PASS: Decision Synthesis follow-up with real Ollama", flush=True)
            print(f"PASS: {expected}, all six agents and progress messages", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--ollama-unavailable", action="store_true")
    args = parser.parse_args()

    async def main():
        async with asyncio.timeout(1500):
            await verify(args.url.rstrip("/"), args.ollama_unavailable)

    # A selector loop avoids spurious Windows proactor resets after WebSocket close.
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
