# ProcureGuard AI Phase 1 performance evaluation

## Benchmark results

Mean latency fell **29.51 s (17.5%)** against the historical run. The Phase 1 mean of **138.99 s** exceeded both the 90 s initial target and the 60 s preferred target.

| Metric | Historical | Phase 1 |
| --- | ---: | ---: |
| Accuracy | 91.67% | 91.67% |
| Macro precision | 93.33% | 93.33% |
| Macro recall | 91.67% | 91.67% |
| Macro F1 | 91.53% | 91.53% |
| False approvals | 0/4 | 0/4 |
| Verdict completion | 12/12 | 12/12 |
| Complete six-agent reports | 12/12 | 12/12 |
| Mean end-to-end latency | 168.51 s | 138.99 s |
| Median end-to-end latency | 167.11 s | 136.73 s |
| Cold case latency | 191.90 s | 148.37 s |
| Warm case mean latency | 166.38 s | 138.14 s |
| Warm case median latency | 166.19 s | 136.45 s |
| Ollama generations | 72 | 72 |
| Prompt tokens, including cache hits | 46,637 | 41,330 |
| Cached prompt tokens | 13,545 | 14,659 |
| Generated tokens | 5,514 | 5,317 |

The cold case was PG-H01 with 11 subsequent resident-model assessments. Aggregate server prompt evaluation changed from 1045.66 s to 792.48 s. Generation changed from 923.92 s to 865.27 s. Total model loading was 8.01 s before and 5.20 s after. The synthesis prompt used 9,882 tokens before and 4,575 after, a 53.7% reduction.

The trace measured one TCP connection at the first availability check (1.01 ms). The client reused it for all 72 generations. The server timings and raw traces are available with the metrics. [Metrics](summary_metrics.json) · [Comparison and evidence fields](comparison.json) · [Phase 1 predictions](raw_predictions.jsonl)

### Per-agent latency and tokens

| Agent | Historical mean | Phase 1 mean | Mean input tokens per call | Mean output tokens per call |
| --- | ---: | ---: | ---: | ---: |
| Transparency | 27.97 s | 26.79 s | 606.2 → 606.2 | 86.9 → 84.0 |
| Equity | 25.35 s | 25.38 s | 643.2 → 643.2 | 74.8 → 75.4 |
| Legality | 28.41 s | 27.08 s | 693.6 → 693.6 | 78.5 → 79.2 |
| Accountability | 21.22 s | 19.77 s | 566.8 → 566.8 | 62.8 → 62.0 |
| Social Justice | 25.22 s | 22.51 s | 553.2 → 553.2 | 88.0 → 81.2 |
| Decision Synthesis | 37.12 s | 17.40 s | 823.5 → 381.2 | 68.5 → 61.2 |

### Per-case verdicts and mandatory findings

| Case | Reference | Historical verdict | Phase 1 verdict | Historical → Phase 1 latency | Phase 1 mandatory finding references |
| --- | --- | --- | --- | ---: | --- |
| PG-H01 | COMPLIANT | COMPLIANT | COMPLIANT | 191.90 → 148.37 s | — |
| PG-H02 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 202.02 → 161.61 s | gfr_173 |
| PG-H03 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 168.04 → 137.89 s | — |
| PG-H04 | COMPLIANT | COMPLIANT | COMPLIANT | 145.64 → 112.39 s | — |
| PG-H05 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 179.81 → 172.58 s | gfr_175 |
| PG-H06 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 157.62 → 149.44 s | — |
| PG-H07 | COMPLIANT | COMPLIANT | COMPLIANT | 145.11 → 126.69 s | — |
| PG-H08 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 156.96 → 137.01 s | gfr_149 |
| PG-H09 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 173.68 → 136.45 s | — |
| PG-H10 | COMPLIANT | REVIEW_REQUIRED | REVIEW_REQUIRED | 166.19 → 120.69 s | — |
| PG-H11 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 153.65 → 130.49 s | gfr_149 |
| PG-H12 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 181.49 → 134.30 s | — |

### Evidence and acceptance checks

All 12 Phase 1 verdicts matched the historical verdicts. All four mandatory findings retained their original reference, evidence message and required action. The returned regulatory reference lists also matched exactly. Both runs returned nonblank supporting evidence and recommendations for all 60 specialist outputs, and both returned 12 synthesis results. All 12 Phase 1 synthesis recommendations matched an available screening-backed follow-up.

The sole disagreement with the frozen labels remains PG-H10. The historical and Phase 1 specialists both routed the case to manual review after the model misclassified details about the load test. The earlier safety-critical decisions and all four mandatory-violation verdicts were preserved.

The structural checks establish that evidence was present. A manual scan also found differences in specificity and attribution. PG-H03?s synthesis described mandatory findings as missing when the record instead called for a conflict review. PG-H06?s synthesis left the missing sanction implicit in its summary and named it in the recommendation and full report. Both runs contained the same confused attribution in PG-H05 specialist evidence about who scored the bidder. A specialist?s PG-H02 evidence string also ended mid-phrase in both runs, while Equity and the deterministic finding retained the substance of the eligibility violation. These observations qualify any claim of narrative equivalence. [Case comparisons](comparison.json) ? [Historical full reports](../optimization/raw_predictions.jsonl) ? [Phase 1 full reports](raw_predictions.jsonl)

Synthesis contributed 19.72 s of the observed per-case reduction. The five specialist prompts used exactly the same input token counts per case as the baseline. Their latency and generated text still varied, so the cross-date wall-time difference includes runtime variation alongside the measured reduction in synthesis input.

## Measurement protocol

The reference run is the existing 12-case optimization holdout. Before changing inference, I verified that all nine backend source files and all four evaluator files matched the historical manifest by SHA-256. The rerun uses the frozen case JSON, reference CSV and case order. Both runs use Python 3.11.9, Ollama 0.40.21, the same `llama3.2:3b` Q4_K_M digest, temperature 0, a 4096-token context and sequential inference on the Intel Core i7-8665U laptop. The final run starts with an unloaded Ollama runner, keeps the five-minute model residency default and leaves optional preloading disabled. The operating system file cache was uncontrolled. The labels are provisional and the cases are synthetic. [Frozen inputs](../../dataset/optimization/freeze.json) · [Historical manifest](../optimization/run_manifest.json) · [Phase 1 manifest](run_manifest.json)

Per-agent latency compares the wall time of the same Ollama HTTP boundary in both runs. Retries, if any, contribute to the respective agent’s time. End-to-end wall time covers the production assessment, including model availability checks, prompt assembly, generation, validation and per-call trace persistence. Browser rendering was verified separately. Ollama reports total prompt tokens, cached prompt tokens and generated tokens separately. Warm means a resident model runner. A warm request may still evaluate its full prompt. [Ollama chat metrics](https://docs.ollama.com/api/chat) · [Historical calls](../optimization/ollama_calls.jsonl) · [Phase 1 calls](ollama_calls.jsonl)

## Pre-change bottlenecks

- Across the historical 72 generations, Ollama reported **1045.66 s prompt evaluation** and **923.92 s token generation**, about **53%** and **47%** of total server time. The first generation spent **7.26 s** loading the runner. The other 71 calls reported a combined **0.74 s** load time.
- Decision Synthesis had the largest mean HTTP time at **37.12 s** and the largest mean prompt at **823.5 tokens**. Its input serialized the full verdict and verbose specialist objects. Review findings appeared in the verdict’s risk or missing-information lists, in each opinion’s evidence, and again in the opinion’s finding-specific field.
- The five specialist prompts each contained the same validated case record and a role-specific rule selection. Across 12 reviews, **26 of 148** rule-summary occurrences repeated a summary another specialist needed on that same case. The final candidate retains these summaries to preserve the independent assessments. The historical trace shows 72 generations, with no evidence of generation retries or extra LLM calls.
- I profiled two consecutive assessments of the existing competitive GeM application sample using the original backend. The cold run took **205.09 s** and the immediate repeat took **118.59 s**, with near-full prompt-cache hits for the five specialists on the repeat. This is a same-input cache probe. The frozen comparison below uses different cases and reports residency separately.
- The fresh cold sample performed one case serialization and one reference lookup. Its legal checks took **15.51 ms**, including seven clause-splitting calls. Structured model-output validation took **0.44 ms** across six replies, the traced JSON decoder took **0.21 ms**, schema construction took **11.17 ms**, and the seven profiled TCP setup operations spent **3.07 ms** in the HTTP core connection routine. Coroutine profiling excludes awaited TCP time. These costs are small relative to inference.
- A development-sample probe measured **31.05 s** and **38.40 s** at four threads, **34.48 s** at eight threads and **35.50 s** at six threads. Response lengths also varied. The probe showed no consistent speed benefit from changing the default. [Profile and thread probe](baseline_profile.json)

## Implementation

- The FastAPI lifespan owns a persistent HTTPX client. HTTP and WebSocket handlers reuse it, and the evaluation runner uses one client for its full sequential run. Generation keeps one in-process slot. The slot stays occupied while an in-flight request settles after a client disconnect.
- Keep-alive and optional preloading are configurable. HTTPX retries connection establishment only. Structured output has a separate retry budget for schema failures and output truncation. A read timeout never triggers a second generation. Each completed generation can log wall time and the available Ollama model-load, prompt and generation metrics through the `utils.llm_client` logger. [Ollama model residency and preloading](https://docs.ollama.com/faq)
- The deterministic assessment reuses parsed legacy text clauses within the current record. The synthesis prompt passes the fixed verdict, mandatory findings and source IDs, deterministic evidence gaps, unavailable roles, and each specialist’s classified evidence once. Specialist recommendations stay in the full report. Synthesis selects a follow-up by index from actions grounded in the deterministic screening record. An out-of-range index falls back to the first supplied action. The public response schema still exposes a summary and a recommendation.
- The first prompt-shortening trial changed a correct verdict on the first frozen case by treating silence about labour practices as a material gap. I restored the original specialist prompts and layout. The next trial preserved that verdict, but its free-text synthesis recommended awarding the contract. I constrained the follow-up to the screening-backed action list. The partial trials are stored separately. [Specialist prompt trial](../phase-1-prompt-trial/raw_predictions.jsonl) · [Free-text synthesis trial](../phase-1-synthesis-trial/raw_predictions.jsonl)
- The existing WebSocket UI shows elapsed client time, completed and unavailable counts, and each agent’s reported state. The submission guard, cancellation and terminal error handling remain in the same intake flow.

| Setting | Default | Purpose |
| --- | --- | --- |
| `OLLAMA_KEEP_ALIVE` | `5m` | Ollama runner residency after each inference request |
| `OLLAMA_PRELOAD` | `false` | Load the configured model during FastAPI startup |
| `OLLAMA_TIMEOUT_SECONDS` | `150` | HTTPX read, write and pool timeout in seconds |
| `OLLAMA_CONNECT_TIMEOUT_SECONDS` | `5` | HTTPX connection timeout in seconds |
| `OLLAMA_QUEUE_TIMEOUT_SECONDS` | Twice the inference timeout | Maximum wait for the generation slot |
| `OLLAMA_CONNECT_RETRIES` | `1` | Additional connection attempts before a request is sent |
| `OLLAMA_STRUCTURED_RETRIES` | `1` | Additional generations for invalid or truncated structured outputs |

## Modified source files

| Area | Files |
| --- | --- |
| Backend setup and inference | [Environment example](../../../backend/.env.example), [configuration](../../../backend/config.py), [HTTP client](../../../backend/utils/llm_client.py), [application and orchestration](../../../backend/main.py) |
| Evidence processing and synthesis | [Legacy evidence parsing](../../../backend/agents/record_evidence.py), [prompts](../../../backend/agents/prompts.py), [internal synthesis schema](../../../backend/models/schemas.py) |
| Frontend progress | [Assessment page](../../../frontend/app/page.tsx), [agent progress](../../../frontend/components/LiveDebate.tsx) |
| Evaluation | [Run and checkpoint](../../scripts/run_evaluation.py), [inference and network tracing](../../scripts/approaches.py), [environment and model residency](../../scripts/environment.py), [run comparison](../../scripts/compare_performance.py) |
| Regression tests | [Backend performance tests](../../../backend/test_performance.py) |

## Verification

- Backend unit discovery passed **34/34 tests**, including 23 existing tests and 11 new tests for client lifecycle, queue timeout, cancellation, structured retries, truncation, synthesis, preprocessing and REST compatibility.
- The Next.js production build and TypeScript check both passed. A browser run of the production page verified sample intake, one submission after a double click, elapsed time, agent state transitions, completed and unavailable counts, and terminal error recovery with controlled WebSocket events.
- Live API checks passed for startup preloading, healthy and unavailable Ollama responses, REST and WebSocket input validation, and Ollama tender extraction. The unchanged live script stopped at the competitive GeM sample. It expected `COMPLIANT`, while Legality labelled favorable selection evidence as a risk and returned `REVIEW_REQUIRED`. The fresh pre-change cold and warm probes reproduced the same verdict on that sample. The live synthesis summary also ended mid-sentence at the existing character bound, a behavior observed in the cold pre-change sample. [Existing live verification script](../../../backend/test_backend_flow.py) · [Pre-change sample results](baseline_profile.json)
- Independent live checks of the violation and emergency samples passed. Both returned the expected verdict through WebSocket, emitted each agent’s start and completion events, and included a full six-agent report. The violation report included the Rule 149 and Rule 162 findings and passed the live `/ask_bench` follow-up check.

## Remaining limitations and next phase

The 12-case corpus is synthetic and its labels await independent verification. I found no independently reviewed unseen cases in the repository. The accuracy and false-approval figures measure agreement with this provisional set on one CPU host. A single historical-versus-current pair is sensitive to runtime variation and does not establish a latency distribution across repeated runs or sustained concurrent users. The generation lock coordinates one backend process.

The next phase should secure independently labelled cases and apply a rubric for evidence fidelity alongside verdict accuracy. Run same-day paired cold and warm trials with the existing model, context and single-generation limit. Test one specialist prompt change at a time on development cases, then use the untouched set to verify evidence and verdicts. Specialist decoding and prompt evaluation account for most remaining latency, so those measurements should drive the next experiment.

## Reproduction

Run these commands in PowerShell from the repository root. For a cold start, ensure `ollama ps` shows the configured model is unloaded. Use an unused results directory for every replication.

```powershell
.ackendenvScriptspython.exe research/scripts/run_evaluation.py --phase optimization --require-cold --output-dir research/results/phase-1-replication
.ackendenvScriptspython.exe research/scripts/calculate_metrics.py --phase optimization --results-dir research/results/phase-1-replication
.ackendenvScriptspython.exe research/scripts/compare_performance.py --after research/results/phase-1-replication --output research/results/phase-1-replication/comparison.json
```
