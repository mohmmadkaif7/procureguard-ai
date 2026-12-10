# ProcureGuard AI live pilot

The pilot on 6 December 2026 tested whether three approaches could process the same synthetic procurement records, produce valid verdicts and generate reproducible metrics and timing data. All nine evaluations completed. The benchmark contains 30 separately authored records, with 10 provisional references per class. It awaits independent faculty review and remains unrun. Pilot results describe agreement with three provisional references. [Benchmark draft](../dataset/reference_labels.csv) · [Pilot reference labels](../dataset/pilot_reference_labels.csv)

## Actual pilot results

| Approach | Correct | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | False approvals | Mean time (s) | Median time (s) | LLM calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · Rule-based | 3/3 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/1 | 0.00017 | 0.00019 | 0 |
| B · Single-agent LLM | 1/3 | 33.3% | 16.7% | 33.3% | 22.2% | 22.2% | 1/1 | 40.86 | 42.32 | 3 |
| C · ProcureGuard AI | 3/3 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/1 | 180.34 | 178.76 | 18 |

Each approach had a 100% completion rate and a 0% failure rate. The false approval denominator contains one reference non-compliant case. The raw checkpoint retains the nine evaluation records, and the trace contains all 21 real Ollama generations. Each request completed in one attempt. Per-class scores and confusion matrices are available alongside the aggregate tables. [Detailed results](pilot/detailed_results.csv) · [Summary metrics](pilot/summary_metrics.json) · [Per-class metrics](pilot/per_class_metrics.csv) · [Ollama trace](pilot/ollama_calls.jsonl)

| Case | Provisional reference | A | B | C |
|---|---|---|---|---|
| PG-P01 · Advertised tender | COMPLIANT | COMPLIANT | COMPLIANT | COMPLIANT |
| PG-P02 · Off-GeM award | NON_COMPLIANT | NON_COMPLIANT | COMPLIANT | NON_COMPLIANT |
| PG-P03 · Compatibility claim | REVIEW_REQUIRED | REVIEW_REQUIRED | NON_COMPLIANT | REVIEW_REQUIRED |

## Error analysis

- **PG-P02** The single agent focused on publication, bid evaluation and award records. It cited Rule 149 but missed the decisive fact that a matching item was available on GeM and the department bought it outside GeM with no applicable exemption. The production evidence check detected the Rule 149 violation, which determined both rules-backed verdicts. [Detailed case results](pilot/detailed_results.csv)
- **PG-P03** The single agent applied the INR 10 lakh competitive GeM threshold to goods the record says were unavailable on GeM. The reference calls for verification of the technical basis and approval for a Rule 166(iii) compatibility purchase. Both rules-backed approaches flagged the claimed exception for review. [Detailed case results](pilot/detailed_results.csv)
- **Rationale quality** The single agent's findings for PG-P01 and PG-P02 ended at the schema's 400-character boundary, leaving incomplete sentences. Both replies satisfied the structured schema. Rationale completeness was outside the verdict metrics. [Raw Ollama replies](pilot/ollama_calls.jsonl)

## Environment and compute

The pilot used backend commit `21d3454cc892d018dc8226936a028c0c08784ba3`, an Intel Core i7-8665U with eight logical processors, 16 GiB installed RAM, and Windows 11 Pro 25H2 build 26200.8875. Python was 3.11.9. Ollama 0.40.21 served `llama3.2:3b`, a 3.2B-parameter Q4_K_M model with digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`. The active runner reported 100% CPU and a 4,096-token context. The environment used FastAPI 0.109.0, Pydantic 2.5.3, HTTPX 0.26.0, Pandas 2.3.3, scikit-learn 1.9.1, NumPy 2.4.6, SciPy 1.17.1 and Matplotlib 3.10.8. [Run manifest](pilot/run_manifest.json)

The rule-based baseline called the production evidence checks directly. The single agent received the union of regulatory summaries the specialists could see and supplied its own verdict. ProcureGuard AI ran the five production specialists, deterministic verdict logic and synthesis. The two inference approaches shared the Ollama client, temperature, context, initial output budget and retry policy. [Methodology](../methodology.md)

| Cost across three pilot cases | A · Rule-based | B · Single agent | C · ProcureGuard AI |
|---|---:|---:|---:|
| Total timed seconds | <0.01 | 122.59 | 541.03 |
| Total prompt characters, system and user | 0 | 11,864 | 54,771 |
| Ollama-reported prompt tokens | 0 | 2,481 | 11,814 |
| Ollama-reported output tokens | 0 | 360 | 2,086 |

ProcureGuard AI used six calls per case and averaged 4.41 times the single-agent latency. The full 30-case run is estimated at **about 1 hour 51 minutes and 210 generation calls** on this host, extrapolating the pilot's 663.62 timed seconds and assuming the same call counts. Case length, output length, model loads, retries and CPU conditions can change runtime. The experiment measured wall-clock time and token counts. It collected no energy data.

## Verification, limitations and reproduction

All 33 inputs passed the existing Pydantic schema and all 12 existing assessment unit tests passed. A separate connection-refusal probe exercised the actual Ollama error paths and confirmed that a failed non-compliant case reduces accuracy and stays in the false approval denominator. Checkpoint recovery was checked with a truncated final record. A resume check on a copy of the complete pilot preserved both journals byte for byte. The benchmark entry point rejected the provisional CSV before inference. [Evaluation runner](../scripts/run_evaluation.py) · [Metrics implementation](../scripts/calculate_metrics.py)

One case per class gives the pilot limited diagnostic coverage. Each wrong verdict changes pilot accuracy by 33.3 percentage points, and a single false approval changes that rate by 100 percentage points. The balanced benchmark uses synthetic case summaries, a single model snapshot, a fixed execution order and one CPU host. The current results support pipeline and runtime observations. Comparative effectiveness and real-world legal use require separate evidence. The regulatory annotation uses the January 2026 snapshot and is pending faculty adjudication. The methodology records the source-access limitation. [Methodology](../methodology.md)

The [reproduction instructions](../README.md) include commands for rerunning the pilot, starting and resuming the benchmark after review, and generating tables and figures from the complete checkpoint.
