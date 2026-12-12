# ProcureGuard AI

**Multi-Agent AI Framework for Ethical and Legally Compliant Procurement**

Intelligent. Ethical. Transparent. Compliant.

ProcureGuard AI is my major project for reviewing Indian public procurement cases. It screens submitted cases against selected, verified procurement rules and presents the supporting evidence, risks and missing information. The application runs locally with Ollama.

## Problem statement

Procurement decisions rely on records spread across tender notices, bid evaluations and approvals. Reviewers need a consistent way to spot gaps, explain vendor selection and check whether the selected purchasing route warrants escalation. ProcureGuard AI brings these checks into a single review and links the relevant official sources.

## Features

- Three fictional samples covering a competitive GeM tender, restricted competition and emergency sourcing.
- Manual entry, validated JSON import and AI extraction from pasted tender text.
- Real-time WebSocket progress for all six agents, with each agent's status visible in the dashboard. The benchmark records elapsed wall time per case and per agent.
- A screening report with supporting evidence, confirmed mandatory findings, advisory risks, missing information, source links and follow-up actions.
- A Legality review that separates advisory concerns from declared route facts and accepts a generated excerpt only when it matches the submitted record.
- Follow-up questions about the report and a print layout that can be saved as a PDF from the browser.

## Architecture

```mermaid
flowchart LR
  Browser["Next.js dashboard"] <-->|"REST and WebSocket"| API["FastAPI and Pydantic"]
  API --> Rules["Curated sources and deterministic evidence checks"]
  API --> Specialists["Five sequential specialist evaluations"]
  Specialists --> Decision["Screening decision"]
  Rules --> Decision
  Rules --> Specialists
  Decision --> Synthesis["Decision Synthesis"]
  Specialists <-->|"One model call at a time"| Ollama["Local Ollama llama3.2:3b"]
  Synthesis <-->|"Structured summary"| Ollama
  Synthesis --> Report["Assessment report"]
  Decision --> Report
```

| Agent | Focus |
| --- | --- |
| Transparency | Publication, disclosed criteria and the selection record |
| Equity | Fair evaluation, supplier eligibility and applicable MSE preference |
| Legality | Procurement route, GeM use, scope and claimed exceptions, supported by declared facts and record excerpts |
| Accountability | Approvals, evaluator conflicts and supporting records |
| Social Justice | Evidenced labour, accessibility and environmental considerations |
| Decision Synthesis | Summary of the computed status and selection of a follow-up from screening-backed options |

FastAPI validates the submitted case and retrieves curated rule summaries. The five specialists run sequentially, then the backend computes the screening status from deterministic checks and agent findings. Confirmed mandatory violations take precedence over advisory scores and remain decisive if an agent fails. Otherwise, a failed required evaluation yields `INCOMPLETE`, and a material risk, missing evidence or uncertain applicability yields `REVIEW_REQUIRED`. Decision Synthesis uses the computed status and selects a follow-up from screening-backed options. The backend reuses an HTTP client for local Ollama calls and uses bounded recovery for incomplete structured output.

| Status | Meaning |
| --- | --- |
| `COMPLIANT` | Submitted evidence cleared the screening checks in scope |
| `NON_COMPLIANT` | Submitted facts conflict with a mandatory check |
| `REVIEW_REQUIRED` | Material risk, missing evidence or an applicability question requires human verification |
| `INCOMPLETE` | One or more required AI evaluations could not finish |

**Technology stack.** Next.js 15, React 19, TypeScript, Tailwind CSS and Lucide on the frontend. Python 3.11, FastAPI, Pydantic, HTTPX and WebSockets on the backend. Ollama serves `llama3.2:3b`. The app keeps a small curated legal reference set in Python.

## Windows setup

Install Python 3.11, Node.js with npm, and Ollama for Windows. The tested versions are Python 3.11.9, Node.js 24.19.0, npm 11.17.0 and Ollama 0.40.21. Open PowerShell at the root of your repository checkout. [Ollama for Windows](https://docs.ollama.com/windows)

```powershell
Set-Location backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt

Set-Location ..\frontend
npm.cmd ci
Set-Location ..
```

With Ollama running, download the project model. The default Ollama model store is outside the repository.

```powershell
ollama pull llama3.2:3b
ollama list
```

### Run in separate PowerShell terminals

If the Ollama desktop app is already serving on port 11434, use that instance. Otherwise start Ollama in the first terminal. Start the backend and frontend commands from the repository root in their own terminals.

```powershell
ollama serve
```

```powershell
Set-Location backend
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --ws-max-size 65536
```

```powershell
Set-Location frontend
npm.cmd run dev -- --hostname 127.0.0.1
```

Open the app, choose a sample or enter a case, and select **Run assessment**. Ollama performance governs review time. On a CPU, a full review can take several minutes. [ProcureGuard AI](http://localhost:3000) · [FastAPI health](http://127.0.0.1:8000/health) · [Swagger UI](http://127.0.0.1:8000/docs)

To serve the production build, run `npm.cmd run build` followed by `npm.cmd run start -- --hostname 127.0.0.1` in `frontend`.

### Configuration

Defaults work for the commands above. If needed, copy the respective `.env.example` to `backend/.env` or `frontend/.env.local`. Backend settings include `OLLAMA_URL`, `MODEL_NAME`, `OLLAMA_TIMEOUT_SECONDS`, and a comma-separated list of permitted `FRONTEND_ORIGINS`. The default keep-alive is five minutes via `OLLAMA_KEEP_ALIVE`. Set `OLLAMA_PRELOAD=true` to request model loading at backend startup. Set `NEXT_PUBLIC_API_URL` before starting or building Next.js if the FastAPI URL changes. [Backend configuration example](backend/.env.example)

Next.js generates `next-env.d.ts` and writes development and production artifacts to `.next-dev` and `.next-build`, respectively.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Project identity and API status |
| GET | `/health` | Verify that Ollama responds and the configured model is installed |
| GET | `/sample-case-compliant`, `/sample-case-violation`, `/sample-case-emergency` | Get a fictional case |
| POST | `/validate_case` | Validate and normalize a case without using Ollama |
| POST | `/parse_tender` | Extract a draft case from `{"text":"…"}` |
| POST | `/analyze` | Run the assessment and return its full report |
| WS | `/ws/analyze` | Submit a case as one JSON message and receive progress and a terminal event |
| POST | `/ask_bench` | Answer a question from the submitted case and its report |

A case requires `tender_id`, `title`, `department`, a positive `estimated_value` in INR and `procurement_method`. Additional evidence can be omitted when unknown. Send `case_data`, `verdict_data` and `question` to `/ask_bench`. Swagger UI describes the fields and response models. [API schema](http://127.0.0.1:8000/docs)

WebSocket messages use `status` values of `info`, `progress`, `complete` or `error`. Progress includes the agent ID and state. A complete event includes `result`, whose verdict can be incomplete. An error includes a machine-readable `code` and a human-readable `message`.

## Phase 2 performance and research

### Main evaluation of 12 frozen cases

Phase 2 reduced mean elapsed time by **13.6%** in the same-day comparison, from **152.94 seconds** to **132.11 seconds**. The measured mean stayed above the 90-second primary target and the 60-second stretch target.

| Metric | Same-day Phase 1 | Phase 2 |
| --- | ---: | ---: |
| Mean latency | 152.94 s | **132.11 s** |
| Median latency | 149.91 s | 129.30 s |
| Cold-model case latency | 195.83 s | 174.46 s |
| Warm-model mean latency | 149.04 s | 128.26 s |
| Legality mean latency | 30.19 s | 24.15 s |
| Accuracy | 91.67% | **91.67% (11/12)** |
| Macro F1-score | 91.53% | **91.53%** |
| False approvals | 0/4 | **0/4** |
| Complete six-agent assessments | 12/12 | **12/12** |

The paired runs used the same 12 frozen cases, reference labels and case order on a Windows 11 laptop with an Intel Core i7-8665U and 16 GiB RAM. Each run started with the local `llama3.2:3b` model unloaded and used temperature 0, a 4,096-token context and sequential execution. Elapsed wall time covers the complete backend assessment, including the model availability check, response validation and trace writes. The results report the cold first case and the warm cases separately. [Phase 2 report and results directory](research/results/phase-2/) · [Benchmark comparison](research/results/phase-2/comparison.json) · [Per-agent timing, token and resource statistics](research/results/phase-2/per_agent_comparison.csv) · [Frozen benchmark inputs](research/dataset/optimization/)

### Additional six-case provisional evaluation

Phase 2 matched **6/6 provisional reference labels**, completed all six agents on every case and recorded **0/2 false approvals**. The model was already loaded at the start, and mean latency was **149.01 seconds**. These six cases form a separate evaluation with labels awaiting independent human review. [Provisional dataset](research/dataset/phase-2/) · [Provisional metrics](research/results/phase-2/provisional/summary_metrics.json)

### Research limitations

Both evaluations use small synthetic datasets with provisional reference labels and measurements from one CPU laptop. Host load, model residency and caching affect latency. The main evaluation retained one false review on PG-H10, and the evidence audit found remaining synthesis and attribution errors. Verdict agreement measures performance against the recorded reference labels, while explanation fidelity requires its own review. [Evidence fidelity audit](research/results/phase-2/evidence_fidelity.md) · [Legality root cause and correction](research/results/phase-2/legality_root_cause.md) · [Research methodology](research/methodology.md)

## Regulatory scope and limitations

- The automated rules cover standard domestic goods procurement by covered Central Government buyers. Reviewers must check services, works, state rules, autonomous-body exceptions, scientific research thresholds and global procurement separately. Historical transactions before the July 2024 threshold amendment require a date-specific manual review. [GFR 2017 consolidated through 31 January 2026](https://doe.gov.in/files/circulars_document/GFRupdatedupto31012026.pdf) · [10 July 2024 amendment](https://doe.gov.in/files/whats_new_documents/OM_1_3_2024_PPD_dated_10_07_2024.pdf)
- Rule 149 concerns GeM availability and purchasing routes. Rule 150 covers supplier registration. Rules 161, 162 and 166 govern advertised, limited and single tender enquiries for goods. The rules use ₹50 lakh as the standard advertised threshold and inclusive limit for ordinary limited tender subject to the conditions and exceptions in those rules. [Department of Expenditure Acts & Rules](https://doe.gov.in/en/acts-rules)
- MSE price preference and annual procurement targets come from the Public Procurement Policy for MSEs, as amended on 9 November 2018. The report treats constitutional provisions as context. [Ministry of MSME overview](https://www.msme.gov.in/sites/default/files/MSME-ANNUAL-REPORT-2024-25-ENGLISH.pdf#page=14) · [Constitution of India](https://www.legislative.gov.in/documents)
- The reference set is curated and static. Review later, category-specific and transaction-date circulars, including Global Tender Enquiry relaxations and amendments to procurement manuals, before using a report in a live decision. [Department of Expenditure orders and circulars](https://doe.gov.in/en/orders-circulars)
- The system assesses user-supplied facts. The local model can miss risks or misread evidence. Scores describe the agent assessments and have no authority to approve a contract. The app has no document repository, authentication or persistent case history and is intended for local use.

ProcureGuard AI is an AI-assisted procurement decision-support system. Authorized officials and legal professionals retain responsibility for procurement decisions.

## Verification

The recorded Phase 2 verification passed **40/40 backend unit tests** and the **full live test suite** with the local Ollama model. The live suite covered health, input validation, tender extraction, the three sample verdicts, six-agent WebSocket progress and a follow-up question. The Ollama outage check, frontend type check and production build also passed. [Backend unit results](research/results/phase-2/verification/backend-unit.txt) · [Full live results](research/results/phase-2/verification/live.txt) · [Ollama outage results](research/results/phase-2/verification/ollama-unavailable.txt) · [Frontend results](research/results/phase-2/verification/frontend.txt)

Run these commands from the repository root after installing the dependencies. Start the backend and Ollama before running the integration check.

```powershell
Set-Location backend
.\venv\Scripts\python.exe -m unittest discover -v
.\venv\Scripts\python.exe test_backend_flow.py

Set-Location ..\frontend
npm.cmd run typecheck
npm.cmd run build
```

The integration check uses the installed local model and a running FastAPI server. To exercise the outage path without stopping a working Ollama instance, start another backend instance as shown below. Run the test command in a separate terminal from the `backend` directory.

```powershell
$env:OLLAMA_URL = 'http://127.0.0.1:11435'
.\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

```powershell
.\venv\Scripts\python.exe test_backend_flow.py --url http://127.0.0.1:8001 --ollama-unavailable
```

## Developer and maintainer

**Mohammad Kaif**

B.Tech CSE (Artificial Intelligence & Machine Learning) · [GitHub](https://github.com/mohmmadkaif7)

## License

The existing project notice identifies the MIT License.
