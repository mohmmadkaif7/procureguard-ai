# Experimental methodology

## Research questions

1. How closely do the deterministic baseline, a general-purpose procurement agent and the production ProcureGuard AI workflow match a frozen set of independent reference classifications?
2. How often does each approach clear a reference non-compliant case, and how often does it fail to produce a valid verdict?
3. How much wall-clock time, prompt processing and model generation does each approach require on a CPU-only laptop?

## Production implementation audit

The inspected backend revision is `21d3454cc892d018dc8226936a028c0c08784ba3`. The application exposes API version 1.1.0 and uses FastAPI 0.109.0. The REST and WebSocket evaluation routes both call `main.assess`. A case first passes `ProcurementCase` validation. The WebSocket route then emits role progress and one terminal assessment. [Backend entry points](../backend/main.py)

| Production case fields | Representation |
|---|---|
| `tender_id`, `title`, `department` | Required nonempty strings, up to 220 characters |
| `estimated_value`, `procurement_method` | Required positive finite rupee amount and `open_tender`, `limited_tender` or `single_source` |
| `publication_date`, `bid_documents_available_date`, `bid_submission_deadline`, `bid_opening_date` | Optional dates. Validation enforces submission and opening order where dates are supplied |
| `bids` | Up to 20 records, each with a vendor name and positive finite bid amount. Nullable fields record MSME status and a finite technical score between 0 and 100 |
| `selected_vendor`, `selection_reason`, `documents_available`, `case_notes` | Supplier string, up to 1,800 characters each for reason and notes, and up to 20 document descriptions |
| `scope` | `unknown` by default, `central_goods_standard`, or `other` |
| `gem_available`, `gem_used`, `portal_notice_published`, `exception_claimed` | Nullable booleans. An omitted answer is unknown |
| `gem_purchase_mode`, `registered_suppliers_invited` | Nullable `bid_or_auction` or `other`, and nullable non-negative invitation count |

Catalogue orders and direct purchases are described in the case narrative and GeM fields. The schema uses the nearest available method enum for these cases. Sub-day bid timing and reviewer questions also require free-text evidence. [Production schemas](../backend/models/schemas.py)

`get_relevant_rules` selects records from a static dictionary by case scope, method and low-value threshold. Each entry contains an ID, title, official link and curated summary. It includes GFR, selected constitutional articles, the MSE policy and a DoE circulars pointer. There is no live retrieval or embedding lookup during assessment. Each production specialist receives case JSON and only the returned summaries assigned to its role. Only Legality also receives the deterministic issues. Decision Synthesis receives the computed screening status and specialist opinions. The sources returned in the report are the case's retrieved records, regardless of which were decisive. [Regulatory knowledge base](../backend/rag/knowledge_base.py) · [Role prompts](../backend/agents/prompts.py) · [Assessment orchestration](../backend/main.py)

The evidence function checks basic dates, bids, supplier identity, selection rationale and documents. It restricts route checks to standard Central Government goods cases starting on or after 10 July 2024. It checks off-GeM purchases of available goods, use of bidding or reverse auction above INR 10 lakh on GeM, ordinary limited tendering above INR 50 lakh, invitation counts, notice publication and unsupported single-source routes. Lower-value GeM routes, shorter ordinary advertised bid windows, unknowns and asserted exceptions can trigger missing-evidence findings. It has no dedicated structured fields for manufacturer identities, eligibility certificates, conflicts or bidding timestamps. [Deterministic checks](../backend/agents/assessment.py)

The specialists run sequentially as Transparency, Equity, Legality, Accountability and Social Justice. Each returns short evidence, up to two structured concerns, a recommendation and a score between 0 and 100. Any failed required role yields `INCOMPLETE`, including synthesis when it runs and fails. With a complete assessment, recorded deterministic violations yield `NON_COMPLIANT`. Otherwise any evidence gap or specialist concern yields `REVIEW_REQUIRED`. The remaining cases yield `COMPLIANT`. The constitutional score is the mean of the five specialist scores when all five report. Score magnitude does not determine the verdict. Decision Synthesis writes a summary and follow-up action while the screening verdict stays authoritative. [Verdict precedence](../backend/agents/assessment.py) · [Response parsing](../backend/utils/llm_client.py)

The existing unit tests cover precedence, missing specialists, synthesis failure, structured opinions, date and value validation, limited-tender boundaries and demonstration fixtures. The existing live integration script covers FastAPI health, REST, WebSocket progress, extraction and follow-up. The research pilot directly calls the same production assessment function used by those routes. [Unit tests](../backend/test_assessment.py) · [Live integration script](../backend/test_backend_flow.py) · [Excluded demonstration cases](../backend/samples.py)

## Synthetic cases and reference protocol

The 30 benchmark records describe Indian Central Government goods purchases under declared January 2026 facts. Estimates range from INR 87,000 to INR 9.1 million. The encoded tender methods are 16 open, seven limited and seven single-source. Nine cases describe GeM purchases, including four online bids or auctions and five catalogue purchases. Cases cover emergencies, eligibility, publication, accountability, supplier identity, conflicts and energy or accessibility requirements. Vendor identifiers are fictional. The scenarios and references were authored from regulatory text before benchmark inference, with no execution of the production decision function during label construction. The three separate pilot cases cover an advertised tender, an off-GeM award and a compatibility claim with incomplete records.

References use the General Financial Rules, 2017, compilation through 31 January 2026. The DoE catalogue and release notice identify that version. Direct retrieval of its PDF failed in this environment. The rule text was checked in a transcription of that compilation and cross-checked against accessible official DoE material, including the preceding compilation and procurement manual. The proposed classifications are provisional pending human adjudication. [DoE Acts & Rules](https://doe.gov.in/en/acts-rules) · [DoE January 2026 release](https://doe.gov.in/bi-annual-compilationupdation-general-financial-rules-2017-upto-31012026general-financial-rules) · [Requested January 2026 PDF](https://doe.gov.in/files/circulars_document/GFRupdatedupto31012026.pdf) · [January 2026 transcript](https://policyindex.ai/in/gazette/bi-annual-compilation-updation-of-general-financial-rules-2017-upto-31-01-2026general-financial-rules-2017-updated-upto-31-01-2026-leowqq) · [Official July 2025 compilation](https://doe.gov.in/files/circulars_document/UpdatedGFR31July2025_0.pdf) · [DoE goods procurement manual](https://doe.gov.in/en/manual-procurement-goods-second-edition-2024)

| Reference verdict | Annotation criterion |
|---|---|
| COMPLIANT | The declared record supports the applicable requirements material to the scenario |
| NON_COMPLIANT | The declared facts establish a breach of a mandatory requirement applicable to the scenario |
| REVIEW_REQUIRED | A material fact, approval, source document or applicability condition is missing, contradictory or unverified |

An independent faculty reviewer should inspect each input and the relevant authoritative rule text, resolve any annotation disagreement and approve the final reference CSV before inference. Each proposed review-required row includes the evidence a human should examine. Freeze references before opening benchmark outputs, and preserve the final class distribution and adjudication record. The runner passes only validated case data to the approaches. It attaches the expected verdict after an approach returns and fingerprints the approved file in the manifest.

## Comparators and inference

| Approach | Decision policy | Generation calls per case |
|---|---|---:|
| A · Rule-based | Calls production `check_evidence` directly. Any violation yields NON_COMPLIANT. Otherwise a missing item yields REVIEW_REQUIRED. An empty result yields COMPLIANT | 0 |
| B · Single agent | One general prompt covers all five assessment dimensions and requests a verdict, finding and source IDs. It receives the same case serialization and the union of the regulatory summaries sent to production specialists. Its parsed verdict is used directly | 1 normally, up to 2 with a structured-output retry |
| C · ProcureGuard AI | Calls production `assess` with specialist prompts, deterministic evidence checks, verdict construction and synthesis. The production verdict is used directly when complete | 6 normally, up to 12 with structured-output retries |

B and C use `llama3.2:3b` through the same production client and Ollama server. The request sets temperature 0, `num_ctx=4096`, `num_predict=320`, non-streaming, truncation and shift disabled, a five-minute keep-alive, and a 150-second request timeout with a five-second connect timeout. A schema-validation error or output-length cutoff triggers one retry with a 512-token output budget. There is no explicit seed. Each role has its own response schema and prompt. B receives the regulatory summaries available to the five roles together. C receives them in role-specific subsets, shares automated findings with Legality, and reuses the structured screening outputs for synthesis. These design differences are part of the comparison. An ablation would be required to isolate specialization from deterministic screening, synthesis and inference budget. [Baseline and tracing adapters](scripts/approaches.py) · [Production Ollama settings](../backend/utils/llm_client.py)

Cases are processed sequentially in file order, with approaches A, B and C in that order per case. The timer measures a wall-clock attempt at the in-process assessment entry point, including model calls, response parsing and generation trace writes. The per-case C timer also includes its readiness check. Batch setup occurs before timing and terminal checkpoint writes occur after it. Cold starts and caching follow the production keep-alive setting. B receives the first cold model load if the server begins unloaded. The trace records every attempted generation request, application-level prompt character counts (system plus user messages), server-reported token counts when present, raw responses, and Ollama timing counters. No energy measurements are available.

## Metrics and failure accounting

Each attempted pair contributes one terminal verdict to the metrics. An unrecoverable structured-output error, timeout, availability error or production `INCOMPLETE` is stored as `FAILURE` and counts as incorrect. A successful production retry can still return a valid verdict and the attempted calls remain in the trace. Confusion matrices include a failure prediction column. Macro precision, recall and F1 average the three reference classes equally, with an undefined class statistic set to zero. Weighted F1 uses reference support. Failures create false negatives for their reference class and reduce recall and F1 accordingly. False approval is the number of reference NON_COMPLIANT cases predicted COMPLIANT divided by all reference NON_COMPLIANT cases, including failed cases. Completion and failure rates are reported alongside false approval. Mean and median latency include all terminal attempts, and successful-only mean latency is also available. A phase must have its complete case-by-approach grid before metrics are calculated.

## Threats to validity

- Synthetic short records simplify underlying tender files, approval chains and regulatory evidence. The benchmark is a purposive balanced sample, so its accuracy and approval rates describe this sample and its draft design. Field prevalence and transportability require separate evidence.
- Labels reflect a fixed January 2026 legal snapshot. Source amendments, delegated buying powers, exceptions and category-specific policy require transaction-level verification. The benchmark tests agreement with an adjudicated screening reference.
- The production system's specialist concerns can send a factually supported exception for human review. This design choice can reduce agreement with a COMPLIANT reference, and case-level findings are needed to distinguish conservative review from unsupported concerns.
- One local model digest, one language, one CPU host and one pass per case constrain generalizability. Model caching, host load and fixed method order may affect latency.
- Scope, dates, bid structure and document lists are structured. Additional evidence appears in narrative and may receive different treatment from deterministic rules and LLMs.
