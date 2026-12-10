# Reduced ProcureGuard AI evaluation

## Design and reference status

The evaluation compares three approaches on the same 15 synthetic Indian Central Government goods procurement cases. Each of the three reference classes has five cases. The labels come from the original benchmark's provisional January 2026 GFR annotations and lack independent verification. All scores measure agreement with those provisional classifications. [Frozen references](../../dataset/reduced/reference_labels.csv) · [Reference protocol and source limitations](../../methodology.md)

The selection was frozen on 7 December 2026 at 00:04 IST before the first evaluation. Five case-description topics were specified within each reference class. The algorithm kept the candidate with the smallest SHA-256 of `procureguard-reduced-v1:<case ID>` in each topic, breaking ties by case ID. The candidate pools and both source-file hashes are recorded. The selected cases were evaluated in ascending ID order. This is a purposive coverage sample from the existing benchmark. [Frozen selection and provenance](../../dataset/reduced/selection.json) · [Selection script](../../scripts/select_reduced.py)

| Provisional class | Selected case IDs and focal scenarios |
|---|---|
| COMPLIANT | PG-B04 single response to an advertised tender, PG-B07 ordinary limited tender, PG-B16 documented emergency single source, PG-B19 exact GeM catalogue ceiling, PG-B25 accessible goods and reverse auction |
| NON_COMPLIANT | PG-B02 unposted tender, PG-B08 above-threshold GeM catalogue order, PG-B17 above-threshold limited tender without an exception, PG-B23 selective bidder eligibility waiver, PG-B26 confirmed undisclosed evaluator conflict |
| REVIEW_REQUIRED | PG-B03 uncertain urgency certification, PG-B09 scientific-buyer scope, PG-B12 missing sanction record, PG-B24 supplier identity mismatch, PG-B30 disputed energy-rating evidence |

For each case, A ran the deterministic evidence checks, B ran the general single-agent assessment and C ran the production ProcureGuard AI workflow with five specialists, deterministic validation and synthesis. Each case used the order A, B, C. B and C used the same local `llama3.2:3b` Q4_K_M model and production client, with temperature 0, context size 4,096 and the same output-budget and retry settings. Prompt and response structure varied by approach. The references were joined to each result after the approach returned. [Comparison and generation details](../../methodology.md) · [Run and model manifest](run_manifest.json)

The host used an Intel Core i7-8665U CPU, 16 GiB RAM, Windows 11 Pro 25H2, Python 3.11.9 and Ollama 0.40.21. The workload ran on CPU. The backend revision was `21d3454cc892d018dc8226936a028c0c08784ba3`. [Run manifest](run_manifest.json)

## Results

| Approach | Correct | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | False approval | Completion | Mean time (s) | Median time (s) | LLM calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A · Rule-based | 9/15 | 60.00% | 67.62% | 60.00% | 61.67% | 61.67% | 2/5 (40%) | 15/15 (100%) | 0.00035 | 0.00015 | 0 |
| B · Single-agent LLM | 8/15 | 53.33% | 55.56% | 53.33% | 48.41% | 48.41% | 3/5 (60%) | 15/15 (100%) | 40.19 | 41.95 | 15 |
| C · ProcureGuard AI | 9/15 | 60.00% | 67.62% | 60.00% | 61.67% | 61.67% | 2/5 (40%) | 15/15 (100%) | 169.69 | 171.45 | 90 |

The sequential run processed 45 evaluations in 52 minutes 28 seconds, with zero execution failures and 105 successful Ollama calls. Each generation finished on its first attempt. A and C returned identical verdicts on all 15 cases. C averaged 4.22 times B's latency and used six times as many calls. C submitted 273,207 prompt characters across the run and B submitted 60,489. [Summary metrics](summary_metrics.csv) · [Detailed results](detailed_results.csv) · [Raw Ollama calls](ollama_calls.jsonl)

| Reference class | A and C precision | A and C recall | A and C F1 | B precision | B recall | B F1 |
|---|---:|---:|---:|---:|---:|---:|
| COMPLIANT | 42.86% | 60.00% | 50.00% | 50.00% | 100.00% | 66.67% |
| NON_COMPLIANT | 100.00% | 60.00% | 75.00% | 50.00% | 20.00% | 28.57% |
| REVIEW_REQUIRED | 60.00% | 60.00% | 60.00% | 66.67% | 40.00% | 50.00% |

Each class has five reference cases. The matrices show the three reference rows and the three verdict columns plus a failure column. [Matrix A](confusion_matrix_a.csv) · [Matrix B](confusion_matrix_b.csv) · [Matrix C](confusion_matrix_c.csv) · [Per-class metrics](per_class_metrics.csv)

The manuscript figures are available as vector PDF and 300-DPI PNG. [Accuracy](../../figures/reduced/02_accuracy.pdf) · [Macro precision, recall and F1](../../figures/reduced/03_precision_recall_f1.pdf) · [Mean response time](../../figures/reduced/07_average_processing_time.pdf) · [False approval rate](../../figures/reduced/08_false_approval_rate.pdf) · [Completion rate](../../figures/reduced/09_completion_rate.pdf)

## Manuscript results paragraph

On a balanced subset of 15 synthetic procurement cases with provisional reference labels, the rule-based baseline and ProcureGuard AI each agreed with 9 of 15 labels (60.00% accuracy, 61.67% macro F1) and issued the same verdict on every case. The single-agent baseline agreed with 8 of 15 labels (53.33% accuracy, 48.41% macro F1). False approvals occurred in 2 of 5 reference non-compliant cases for the rule-based baseline and ProcureGuard AI, and in 3 of 5 for the single agent. All evaluations completed. ProcureGuard AI averaged 169.69 s per case and the single agent averaged 40.19 s per case on the CPU host. The two rules-backed approaches caught the three publication and route violations in the sample and cleared two cases involving selective eligibility and a confirmed evaluator conflict. These findings describe this subset and depend on the draft annotations.

## Scoring and limitations

Accuracy and mean latency use all terminal evaluations. Failed evaluations count as incorrect and appear in the failure column of the confusion matrix. Undefined precision, recall or F1 is scored as zero. Macro precision, recall and F1 average the three class metrics. Weighted F1 uses reference support and equals macro F1 here because the three supports are equal. False approval is the count of reference NON_COMPLIANT cases predicted COMPLIANT divided by all five reference NON_COMPLIANT cases. A returned REVIEW_REQUIRED verdict counts as completed.

One verdict moves overall accuracy by 6.7 percentage points and class recall or false approval rate by 20 points at the relevant five-case denominator. The balanced topic sample covers distinct fact patterns with limited replication within each pattern. It cannot estimate real-world class proportions or establish legal compliance. The results depend on provisional labels, the synthetic case descriptions and one model configuration. A and C share their rule checks. B and C differ in workflow, prompt structure, deterministic assistance and inference budget, so this comparison does not isolate the effect of specialization. Timings include case-level parsing and logging on one CPU host, with fixed comparator order and normal model loading and caching.

## Observed error modes

- **Route and publication checks.** On PG-B02, PG-B08 and PG-B17, A and C matched the non-compliant references for missing portal publication, an above-threshold GeM catalogue order and an above-threshold limited tender without a documented exception. B returned COMPLIANT on all three. On PG-B17, it cited the INR 50 lakh limit but cleared the INR 82.5 lakh procurement. [Raw predictions](raw_predictions.jsonl)
- **Eligibility and evaluator conflicts.** A and C cleared PG-B23 and PG-B26. The C equity agent described the selective certificate waiver in PG-B23, and the C accountability agent described the undisclosed paid relationship in PG-B26. Both agents returned clear stances and supplied no structured concerns. In production, descriptive evidence alone does not trigger an adverse verdict. B returned REVIEW_REQUIRED for PG-B23 and matched the non-compliant reference for PG-B26. Its PG-B26 rationale cited Articles 14 and 19 and listed `case_notes` as a reference ID that had not been supplied. The draft reference rationale cites GFR Rule 175. [Raw predictions](raw_predictions.jsonl) · [Frozen references](../../dataset/reduced/reference_labels.csv)
- **Conservative checks and missing evidence.** A and C referred the documented emergency purchase PG-B16 and the GeM catalogue purchase at the INR 10 lakh ceiling PG-B19 for manual review. The provisional references classify both as compliant. A and C cleared PG-B12 despite the missing sanction record. C's accountability response mentioned the missing record in its evidence and returned a clear stance. B matched the review-required reference on PG-B12. [Raw predictions](raw_predictions.jsonl)

Reproduction and resume commands are documented alongside the harness. [Reproduction instructions](../../README.md#reduced-evaluation-using-provisional-references)
