# ProcureGuard AI Phase 2 performance and reliability evaluation

## Same-day Phase 1 versus Phase 2

| Metric | Published Phase 1 | Same-day Phase 1 | Phase 2 |
| --- | ---: | ---: | ---: |
| Accuracy | 91.67% | 91.67% | 91.67% |
| Macro precision | 93.33% | 93.33% | 93.33% |
| Macro recall | 91.67% | 91.67% | 91.67% |
| Macro F1 | 91.53% | 91.53% | 91.53% |
| Completion rate | 100.00% | 100.00% | 100.00% |
| Mean latency | 138.99 s | 152.94 s | 132.11 s |
| Median latency | 136.73 s | 149.91 s | 129.30 s |
| Cold case latency | 148.37 s | 195.83 s | 174.46 s |
| Warm mean latency | 138.14 s | 149.04 s | 128.26 s |
| Warm median latency | 136.45 s | 149.13 s | 127.25 s |
| Published verdicts | 12/12 | 12/12 | 12/12 |
| False approvals | 0/4 | 0/4 | 0/4 |
| Ollama calls | 72 | 72 | 72 |
| Reported prompt tokens | 41,330 | 41,330 | 41,959 |
| Generated tokens | 5,317 | 5,317 | 5,049 |

### Per-agent timing and resource profile

Times are means per evaluated agent. Input and output token columns show means per call. Throughput is total generated tokens divided by total time spent generating tokens. Extra attempts include any structured recovery. RAM is the peak sampled whole-host physical memory usage for that role across the run.

| Agent | Total s | Prompt s | Generate s | Load s | Input tokens | Output tokens | Tokens/s | Extra attempts | Host CPU % | Peak RAM GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Transparency | 29.21 → 24.55 | 14.04 → 11.54 | 14.26 → 12.59 | 0.832 → 0.367 | 606.2 → 601.2 | 84.0 → 77.6 | 5.89 → 6.16 | 0 → 0 | 57.2 → 58.7 | 13.57 → 13.20 |
| Equity | 26.72 → 23.70 | 13.77 → 11.57 | 12.83 → 12.05 | 0.019 → 0.006 | 643.2 → 643.2 | 75.4 → 75.4 | 5.88 → 6.26 | 0 → 0 | 58.0 → 58.7 | 13.33 → 13.21 |
| Legality | 30.19 → 24.15 | 16.25 → 14.63 | 13.85 → 9.44 | 0.009 → 0.007 | 693.6 → 706.2 | 79.2 → 59.6 | 5.72 → 6.31 | 0 → 0 | 59.4 → 57.7 | 13.35 → 13.21 |
| Accountability | 21.90 → 19.13 | 11.36 → 9.45 | 10.45 → 9.60 | 0.008 → 0.007 | 566.8 → 566.8 | 62.0 → 62.0 | 5.93 → 6.46 | 0 → 0 | 58.0 → 56.6 | 13.36 → 13.20 |
| Social Justice | 25.62 → 21.98 | 11.60 → 9.18 | 13.93 → 12.72 | 0.014 → 0.007 | 553.2 → 553.2 | 81.2 → 81.2 | 5.83 → 6.39 | 0 → 0 | 60.7 → 57.9 | 13.65 → 13.18 |
| Decision Synthesis | 19.28 → 18.58 | 9.12 → 8.39 | 10.09 → 10.13 | 0.009 → 0.007 | 381.2 → 426.1 | 61.2 → 64.9 | 6.06 → 6.41 | 0 → 0 | 59.8 → 61.0 | 13.78 → 13.24 |

### Per-case verdicts and wall time

| Case | Frozen reference | Same-day Phase 1 | Phase 2 | Latency s | Mandatory rules in Phase 2 |
| --- | --- | --- | --- | ---: | --- |
| PG-H01 | COMPLIANT | COMPLIANT | COMPLIANT | 195.83 → 174.46 | — |
| PG-H02 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 177.16 → 118.25 | gfr_173 |
| PG-H03 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 152.68 → 134.65 | — |
| PG-H04 | COMPLIANT | COMPLIANT | COMPLIANT | 128.32 → 113.10 | — |
| PG-H05 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 154.66 → 127.25 | gfr_175 |
| PG-H06 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 143.75 → 123.99 | — |
| PG-H07 | COMPLIANT | COMPLIANT | COMPLIANT | 149.13 → 109.09 | — |
| PG-H08 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 142.55 → 123.46 | gfr_149 |
| PG-H09 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 150.68 → 131.35 | — |
| PG-H10 | COMPLIANT | REVIEW_REQUIRED | REVIEW_REQUIRED | 144.29 → 134.11 | — |
| PG-H11 | NON_COMPLIANT | NON_COMPLIANT | NON_COMPLIANT | 140.11 → 146.51 | gfr_149 |
| PG-H12 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED | 156.15 → 149.11 | — |

[Comparison JSON](comparison.json) · [Per-agent CSV](per_agent_comparison.csv) · [Paired Phase 1 manifest](paired-phase-1/run_manifest.json) · [Phase 2 manifest](paired-phase-2/run_manifest.json)

The grounded candidate cut the observed same-day mean by **20.83 s (13.6%)**. All 12 verdicts matched the paired Phase 1 run, with complete six-agent reports and identical confirmed mandatory findings. The Phase 2 mean of **132.11 s** exceeded both the 90 s primary target and 60 s stretch target. It was also 6.88 s lower than the published Phase 1 mean of 138.99 s.

Legality used **59.6 output tokens per call** on average, down from **79.2**, and its mean wall time fell from **30.19 s to 24.15 s**. The new model contract removes duplicated recommendation generation. Identical token volumes in the Equity, Accountability and Social Justice agents ran faster on the Phase 2 pass too, so the full 20.83 s difference includes runtime variation. The Phase 2 trace spent 64.76 s per case evaluating prompts, 66.53 s generating tokens and 0.40 s loading the runner. Measured generation time alone exceeded the stretch target. [Per-agent records](per_agent_comparison.csv)

The four mandatory findings preserved their reference, evidence message and action. No earlier correct verdict changed. PG-H10 remained a conservative false review. The grounded report separated the offers and dropped the trial?s unsupported Rule 149 statement, while Social Justice still flagged the rejected bidder?s failed load test. All 12 synthesis recommendations matched a supplied, screening-backed follow-up. The evidence audit records residual attribution and synthesis errors. [Exact verdicts and findings](comparison.json) ? [Evidence fidelity audit](evidence_fidelity.md)

## Protocol

Phase 1 was checkpointed at 4d6f899. The paired reference run uses an isolated checkout copy of its backend and evaluator, verified byte-for-byte against the published Phase 1 source manifest. The December 10 paired runs use the same 12 frozen cases and reference labels in their original order on the Intel Core i7-8665U laptop with 16 GiB RAM, Windows 11 Pro 25H2, Python 3.11.9 and Ollama 0.40.21. Both start with the model unloaded. The same llama3.2:3b Q4_K_M digest, temperature 0, 4096-token context, five-minute keep-alive and sequential six-agent pipeline are used throughout. Cold means an unloaded Ollama runner. The operating system file cache is uncontrolled.

The wall timer includes the complete production assessment, model availability check, output validation, and inference trace persistence. Ollama reports input, cached and generated tokens and load, prompt evaluation and generation durations. The Windows sampler measures whole-host CPU utilization during each agent and the maximum sampled used physical memory with one-second sampling. The reported CPU percentages therefore include background work on the host. Per-agent retry frequency counts additional generation attempts, including recovery for a character-bound field. [Profiler](../../scripts/profile_phase2.py) · [Ollama timing fields](https://docs.ollama.com/api/chat)

Windows logged system idle sleep at 18:00:14 IST and a wake event at 18:32:32 IST during the first Phase 2 attempt. H04 timed out in synthesis after 2067.18 seconds of elapsed time. The interrupted journal is preserved separately. Subsequent runs use a process-scoped Windows execution state request to prevent idle sleep during measurement. [Interrupted predictions](interrupted-phase-2/raw_predictions.jsonl) · [Windows execution state](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate)

The three cases that completed before the sleep event also provide same-code repeat timings. Both structured-concern attempts had the same verdicts on these repeats. The primary metrics use the complete final run with grounded Legality evidence.

| Case | Model residency | Earlier Phase 2 attempt | Replacement run |
| --- | --- | ---: | ---: |
| PG-H01 | Cold | 184.47 s | 189.59 s |
| PG-H02 | Warm | 151.88 s | 157.32 s |
| PG-H03 | Warm | 151.34 s | 156.62 s |

The development probes use the application samples and separate targeted scenarios. The new six-case corpus and a malformed record were frozen before inference. Its labels and evidence annotations are provisional, with independent human review still outstanding. Holdout results are reported separately. [Frozen existing benchmark](../../dataset/optimization/freeze.json) · [Phase 2 corpus](../../dataset/phase-2/README.md)

## Legality and complete evidence

The competitive GeM sample exposed a mismatch between Legality’s risk label and its favorable evidence. Phase 2 separates the route evidence from a structured concern, supplies named rules and typed deterministic results, and preserves an advisory concern as review when its rule basis requires verification. Deterministic mandatory findings retain precedence. Synthesis receives both favorable evidence and material concerns. The original public agent report fields remain available. [Root cause analysis](legality_root_cause.md)

Token-truncation handling retains the bounded structured retry policy. The Legality evidence and synthesis summary now use the generation budget without a separate character ceiling. When a legacy specialist’s finding approaches the previous field boundary, the pipeline requests a full structured response and uses the existing failure path if that recovery fails. [Output handling tests](../../../backend/test_performance.py)

The paired Legality probe reproduced the Phase 1 false risk on the competitive sample. The structured-concern prompt generated a clear route finding on that sample. Replaying the candidate responses through the intermediate route adapter verified the remaining three development outcomes. The recorded route breaches became Legality risks, and the missing emergency approval and contradictory GeM facts remained evidence gaps. The replay verified that the prompts and schema exactly matched the captured requests. [Development opinions](development/legality/opinions.jsonl) · [Adapter replay](development/legality/adapter_replay.json)

The full structured-concern trial averaged 153.49 s and preserved the 12 historical verdicts, but its audit exposed unsupported free-text legal reasoning. The final revision uses the declared route, value, GeM use and availability as evidence and accepts only exact record excerpts from the model. Its route follow-up comes from supported screening actions or verification instructions. Synthesis receives explicit instructions to distinguish advisory concerns from confirmed violations. [Trial comparison](development/structured-concern-full/comparison.json) · [Evidence audit](evidence_fidelity.md)

## Controlled runtime probes

The same-day Phase 1 profile ranked the specialists by mean wall time as Legality (30.19 s), Transparency (29.21 s), Equity (26.72 s), Social Justice (25.62 s), and Accountability (21.90 s). Prompt processing accounted for more server time in Legality, Equity and Accountability. Generation accounted for more in Transparency and Social Justice. The specialists generated about 5.7–5.9 tokens per second. The host averaged about 57–61% CPU during the individual specialist roles and reached 13.65 GiB sampled used memory. [Same-day baseline predictions and host samples](paired-phase-1/raw_predictions.jsonl)

The installed Ollama runner logged a default batch of 512 and four CPU threads. Its diagnostics also confirmed the six-thread, batch-128 and context-2048 settings in their respective trials. Each cold-cache probe used a resident runner after a reload and an identical Transparency prompt on one development input. The replay at the end used an immediately repeated prompt on the same resident runner. The table shows host CPU and sampled peak system RAM during the individual agent call.

| Variant | Agent wall time | Prompt evaluation | Generation | Cached prompt tokens | CPU | Peak RAM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 37.70 s | 25.07 s | 12.60 s | 0 | 58.8% | 12.73 GiB |
| Six threads | 36.55 s | 23.43 s | 13.08 s | 0 | 83.9% | 12.72 GiB |
| Batch 128 | 37.25 s | 25.06 s | 12.15 s | 0 | 57.1% | 12.67 GiB |
| Context 2048 | 37.17 s | 24.94 s | 12.20 s | 0 | 57.1% | 12.52 GiB |
| Output cap 192 | 36.98 s | 24.89 s | 12.04 s | 0 | 56.5% | 12.78 GiB |
| Default repeat after reload | 37.35 s | 25.17 s | 12.14 s | 0 | 55.8% | 12.59 GiB |
| Immediate identical prompt repeat | 12.41 s | 0.24 s | 12.14 s | 768 | 53.4% | 12.60 GiB |

The context and output budget trials exercised a short input. The lower batch and different thread count produced small wall-time changes, and six threads changed the generated evidence and drove higher host CPU. The workload retained the production context, generation budget and runner defaults. The immediate repeat demonstrated the benefit of the existing model-side prefix cache on identical prompts. This condition differs from processing distinct cases or roles. [Runtime calls](development/runtime/calls.jsonl) · [Runtime opinions and host data](development/runtime/opinions.jsonl) · [Ollama model residency and configuration](https://docs.ollama.com/faq)

## Independent specialist trials

Each row compares one role on the same development inputs. The reference and candidate order alternated after resetting the model’s prompt cache. The deterministic checks were identical for both arms. Legality’s adapter replay is explained above. The trial decisions balance factual support and conservative handling alongside wall time.

| Specialist | Development cases | Reference mean | Candidate mean | Decision |
| --- | ---: | ---: | ---: | --- |
| Legality | 4 | 38.46 s | 40.04 s | Retained for the structured correction. The adapter reconciles the verified route findings and unresolved gaps. |
| Transparency | 2 | 34.47 s | 33.60 s | Retained. The candidate kept both findings and dropped an unsupported publication claim on the violation case. The deterministic publication violation remains decisive. |
| Equity | 2 | 39.57 s | 36.61 s | Kept the Phase 1 prompt. The candidate repeated misleading advice on a documented eligibility waiver despite a small timing gain. |
| Accountability | 2 | 31.82 s | 31.90 s | Kept the Phase 1 prompt. The candidate surfaced missing approval on the emergency case but shifted the favorable case’s evidence to bidder ranking. |
| Social Justice | 3 | 35.63 s | 34.87 s | Kept the Phase 1 prompt. Both variants missed the classification of a selected model’s disputed certificate, and the candidate added an unsupported award recommendation on the competitive sample. |

The two- and three-case prompt trials provide evidence checks and selection rationale. Their latency differences are descriptive. Both versions retain correctly triggered deterministic review on the approval and certificate examples. [Transparency](development/transparency/opinions.jsonl) · [Equity](development/equity/opinions.jsonl) · [Accountability](development/accountability/opinions.jsonl) · [Social Justice](development/social_justice/opinions.jsonl)

## Regression verification

- Backend unit discovery passed **40/40 tests**, including the added excerpt-grounding test. The checks cover established mandatory precedence, conflicting route documents, missing route evidence, advisory risk, output recovery and API shape. [Backend test results](verification/backend-unit.txt)
- The unchanged full Ollama live suite passed. The competitive GeM sample returned COMPLIANT, the violation sample returned NON_COMPLIANT with the required findings, and the emergency sample returned REVIEW_REQUIRED. Each emitted start and completion events for all six agents. Health, validation, tender extraction, and the follow-up question also passed. [Full live results](verification/live.txt)
- An unavailable Ollama endpoint returned the expected health, REST and WebSocket errors. The Next.js production build and TypeScript check both passed. [Ollama error test](verification/ollama-unavailable.txt) · [Frontend checks](verification/frontend.txt)

## Provisional six-case evaluation

Phase 2 matched **6/6** provisional labels, with 100.00% accuracy, 100.00% macro F1 and 0/2 false approvals. All six agents completed every assessment. The runner was resident at the start, with 149.01 s mean and 147.45 s median latency, and made 36 generations. The additional cases were run after the frozen benchmark passed and have no independently reviewed reference labels.

| Case | Provisional reference | Observed verdict | Wall time | Mandatory finding |
| --- | --- | --- | ---: | --- |
| PG-P201 | COMPLIANT | COMPLIANT | 173.26 s | ? |
| PG-P202 | COMPLIANT | COMPLIANT | 130.73 s | ? |
| PG-P203 | REVIEW_REQUIRED | REVIEW_REQUIRED | 156.93 s | ? |
| PG-P204 | NON_COMPLIANT | NON_COMPLIANT | 136.22 s | gfr_173 |
| PG-P205 | NON_COMPLIANT | NON_COMPLIANT | 137.98 s | gfr_175 |
| PG-P206 | REVIEW_REQUIRED | REVIEW_REQUIRED | 158.94 s | ? |

[Provisional metrics](provisional/summary_metrics.json) ? [Run manifest](provisional/run_manifest.json) ? [Evidence review](evidence_fidelity.md)

## Modified source files

| Area | Files |
| --- | --- |
| Assessment and model output | [Prompts](../../../backend/agents/prompts.py), [orchestration](../../../backend/main.py), [schemas](../../../backend/models/schemas.py), [route evidence classification](../../../backend/agents/assessment.py), [record evidence](../../../backend/agents/record_evidence.py) |
| Backend regression tests | [Performance and reliability tests](../../../backend/test_performance.py) |
| Evaluation | [Inputs and checkpoints](../../scripts/common.py), [run harness](../../scripts/run_evaluation.py), [comparison](../../scripts/compare_performance.py), [host profiler](../../scripts/profile_phase2.py), [development probes](../../scripts/probe_phase2.py) |
| New holdout | [Cases, labels, freeze, and separate malformed record](../../dataset/phase-2/) |

## Limitations and next optimization phase

These measurements cover one CPU laptop and a small synthetic corpus with provisional labels. The phase runs use the same case order in succession, with three repeated Phase 2 cases available from the earlier trial. Host load and measured token throughput varied. The comparison records system-wide resource use, so it also reflects other work on the laptop. Structured checks cover the implemented procurement scope. Specialist judgement and generated summaries can still misread or misattribute recorded facts. [Evidence audit](evidence_fidelity.md)

The next phase should prioritize a source-linked synthesis that selects verified facts and keeps all other interpretations labelled as advisory. Check quote coverage, actor attribution, and scope with independently reviewed cases. Use repeated, counterbalanced warm runs to assess role-by-role prompt-prefix reuse and shorter structured responses. The existing cache probe shows a measurable opportunity for reused input, while the measured generation time indicates that output throughput and length also matter for the stretch target.

The manuscript changes are mapped separately for review. [Manuscript revision map](manuscript_revision_map.md)

## Reproducing the measured candidate

Use the repository's research dependencies and an unloaded Ollama runner for the cold replication. Keep a distinct output directory for each run. The reference comparison above used the byte-verified Phase 1 checkpoint, with the same host sampling attached to its evaluator.

```powershell
.\backend\venv\Scripts\python.exe research/scripts/profile_phase2.py --phase optimization --require-cold --output-dir research/results/phase-2/replication
.\backend\venv\Scripts\python.exe research/scripts/calculate_metrics.py --phase optimization --results-dir research/results/phase-2/replication
.\backend\venv\Scripts\python.exe research/scripts/compare_performance.py --before research/results/phase-2/paired-phase-1 --after research/results/phase-2/replication --output research/results/phase-2/replication/comparison.json
```
