# ProcureGuard AI

**Multi-Agent AI Framework for Ethical and Legally Compliant Procurement**

Intelligent. Ethical. Transparent. Compliant.

ProcureGuard AI is a B.Tech CSE (AI & ML) major project for reviewing Indian public procurement cases. It screens a submitted record against selected, verified procurement rules, then presents the evidence, risks and missing information for a human reviewer. Processing runs locally through Ollama.

## Problem statement

Procurement decisions rely on records spread across tender notices, bid evaluations and approvals. Reviewers need a consistent way to spot gaps, explain vendor selection and check whether the selected purchasing route warrants escalation. ProcureGuard AI brings these checks into a single review and links the relevant official sources.

## Features

- Three fictional samples covering a competitive GeM tender, restricted competition and emergency sourcing.
- Manual entry, validated JSON import and AI extraction from pasted tender text.
- Live progress for five specialists and the Decision Synthesis agent.
- A screening result with agent evidence, mandatory violations, source references, selected risks, missing information and next actions.
- Follow-up questions about the report and a print layout that can be saved as a PDF from the browser.

## Architecture

```mermaid
flowchart LR
  Browser["Next.js dashboard"] <-->|"REST and WebSocket"| API["FastAPI and Pydantic"]
  API --> Rules["Curated sources and evidence checks"]
  API --> Specialists["Five specialist evaluations"]
  Specialists --> Decision["Screening decision"]
  Rules --> Decision
  Decision --> Synthesis["Decision Synthesis"]
  Specialists <-->|"One model call at a time"| Ollama["Local Ollama llama3.2:3b"]
  Synthesis <-->|"Structured summary"| Ollama
  Synthesis --> Report["Assessment report"]
  Decision --> Report
```

| Agent | Focus |
| --- | --- |
| Transparency | Publication, disclosed criteria and the selection record |
| Equity | Fair evaluation and applicable MSE preference |
| Legality | Procurement route, scope and claimed exceptions |
| Accountability | Approval, responsibility and supporting records |
| Social Justice | Evidenced labour, accessibility and environmental considerations |
| Decision Synthesis | Summary and recommended follow-up based on the computed status |

The backend computes status from structured evidence and agent findings. A mandatory violation takes precedence over the advisory score. Any failed required evaluation yields an incomplete assessment and preserves violations already found. Cases with evidence gaps, unverified exceptions or material risks require review.

| Status | Meaning |
| --- | --- |
| `COMPLIANT` | Submitted evidence cleared the screening checks in scope |
| `NON_COMPLIANT` | Submitted facts conflict with a mandatory check |
| `REVIEW_REQUIRED` | Material risk, missing evidence or an applicability question requires human verification |
| `INCOMPLETE` | One or more required AI evaluations could not finish |

**Technology stack.** Next.js 15, React 19, TypeScript, Tailwind CSS and Lucide on the frontend. Python 3.11, FastAPI, Pydantic, HTTPX and WebSockets on the backend. Ollama serves `llama3.2:3b`. The app keeps a small curated legal reference set in Python.

## Windows setup

Install Python 3.11, Node.js with npm, and Ollama for Windows. The tested versions are Python 3.11.9, Node.js 24.19.0 and npm 11.17.0. Open PowerShell at the root of your repository checkout. [Ollama for Windows](https://docs.ollama.com/windows)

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

Defaults work for the commands above. If needed, copy the respective `.env.example` to `backend/.env` or `frontend/.env.local`. Backend settings include `OLLAMA_URL`, `MODEL_NAME`, the per-call inference timeout `OLLAMA_TIMEOUT_SECONDS`, and a comma-separated list of permitted `FRONTEND_ORIGINS`. Set `NEXT_PUBLIC_API_URL` before starting or building Next.js if the FastAPI URL changes.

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

## Regulatory scope and limitations

- The automated rules cover standard domestic goods procurement by covered Central Government buyers. Reviewers must check services, works, state rules, autonomous-body exceptions, scientific research thresholds and global procurement separately. Historical transactions before the July 2024 threshold amendment require a date-specific manual review. [GFR 2017 consolidated through 31 January 2026](https://doe.gov.in/files/circulars_document/GFRupdatedupto31012026.pdf) · [10 July 2024 amendment](https://doe.gov.in/files/whats_new_documents/OM_1_3_2024_PPD_dated_10_07_2024.pdf)
- Rule 149 concerns GeM availability and purchasing routes. Rule 150 covers supplier registration. Rules 161, 162 and 166 govern advertised, limited and single tender enquiries for goods. The rules use ₹50 lakh as the standard advertised threshold and inclusive limit for ordinary limited tender subject to the conditions and exceptions in those rules. [Department of Expenditure Acts & Rules](https://doe.gov.in/en/acts-rules)
- MSE price preference and annual procurement targets come from the Public Procurement Policy for MSEs, as amended on 9 November 2018. The report treats constitutional provisions as context. [Ministry of MSME overview](https://www.msme.gov.in/sites/default/files/MSME-ANNUAL-REPORT-2024-25-ENGLISH.pdf#page=14) · [Constitution of India](https://www.legislative.gov.in/documents)
- The reference set is curated and static. Review later, category-specific and transaction-date circulars, including Global Tender Enquiry relaxations and amendments to procurement manuals, before using a report in a live decision. [Department of Expenditure orders and circulars](https://doe.gov.in/en/orders-circulars)
- The system assesses user-supplied facts. The local model can miss risks or misread evidence. Scores describe the agent assessments and have no authority to approve a contract. The app has no document repository, authentication or persistent case history and is intended for local use.

ProcureGuard AI is an AI-assisted procurement decision-support system. Authorized officials and legal professionals retain responsibility for procurement decisions.

## Verification

Run these commands from the repository root after installing the dependencies. Start the backend and Ollama before running the integration check.

```powershell
Set-Location backend
.\venv\Scripts\python.exe -m unittest -v test_assessment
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

## Contributors and license

The original project was built for **Google Hackathon 2024**. Git history credits `shivaganesh9515`, `shivaganesh.gajavelli` and `google-labs-jules[bot]`.

The original README identified the project as MIT-licensed. The baseline contains no separate license file.
