# ProcureGuard AI optimization and holdout evaluation

## Diagnosis of the six original errors

The original reduced evaluation reported 9/15 accuracy, 61.67% macro F1 and 2/5 false approvals for the five-specialist workflow. The six disagreements are documented below from that run. [Original prediction journal](../reduced/raw_predictions.jsonl) · [Original reference annotations](../../dataset/reduced/reference_labels.csv)

| Case | Old verdict → provisional reference | Cause and changed behavior |
|---|---|---|
| PG-B12 | COMPLIANT → REVIEW_REQUIRED | Accountability called approval recorded while noting that the sanction could not be retrieved. The engine only tested whether any documents were listed. It now flags explicit sanction gaps and asks Accountability to distinguish a signed evaluation from expenditure sanction. |
| PG-B16 | REVIEW_REQUIRED → COMPLIANT | The Rule 166 check deferred every claimed single-source exception. It now accepts a documented emergency with reasons, particular-source necessity and competent approval. Unsupported or contradictory evidence still goes to review. |
| PG-B19 | REVIEW_REQUIRED → COMPLIANT | The GeM check deferred every order at or below INR 10 lakh. It now distinguishes bidding from catalogue selection and checks qualifying manufacturers, price ranking and rate reasonableness in the comparison band. |
| PG-B23 | COMPLIANT → NON_COMPLIANT | Equity described a post-close certificate waiver for the winner but returned an empty concerns list. The engine now checks explicit selective waivers and declared ineligibility. Equity must classify its finding. The legacy note's indirect wording still leaves this particular case to the specialist unless the supported eligibility fact is supplied structurally. |
| PG-B26 | COMPLIANT → NON_COMPLIANT | Several specialists repeated the signed investigation's evidence of a financial tie and deciding vote, but produced no actionable concern. Rule 175 now governs explicit, documented nondisclosure by a participating evaluator, and unresolved links go to review. |
| PG-B30 | COMPLIANT → REVIEW_REQUIRED | Social Justice described the rating-certificate mismatch but returned an empty concerns list. The engine now flags a selected model's unresolved certificate link, and specialists must route material gaps to review. |

A rules-only diagnostic on these old inputs now identifies two evidence gaps, clears the two blanket route flags, and identifies the documented conflict. The particular indirect waiver wording in PG-B23 still needs specialist interpretation. This diagnostic used the development cases and produced no new Ollama verdicts or benchmark scores. [Deterministic assessment](../../../backend/agents/assessment.py) · [Narrative checks](../../../backend/agents/record_evidence.py) · [Specialist prompts](../../../backend/agents/prompts.py)

## Assessment changes

- The case API accepts optional documented facts about approval, conflicts, eligibility, mandatory specifications, GeM comparisons and single-source grounds. Existing text-only inputs still work. The narrative checks require affirmative documentary evidence before treating a specific conflict or selective waiver as established. Indirect and ambiguous statements can require a specialist or human review.
- In the ordinary GeM catalogue band, the check uses the count of distinct qualifying manufacturers. For Rule 166 it looks for particular-source necessity and approval, plus a complete proprietary certificate or technical advice where applicable.
- All five specialists return a required finding category with its evidence. Risks and missing information flow into the final verdict even if the numeric score is high. Verified rule violations take precedence and remain visible when specialist calls fail. Case status for a different applicable regime remains subject to human review.

The legal basis for the changes is the Department of Expenditure's January 2026 General Financial Rules compilation, including Rules 145, 149, 166, 173 and 175. The assessment applies these checks to the facts declared in the case. [Department of Expenditure GFR compilation](https://doe.gov.in/files/circulars_document/GFRupdatedupto31012026.pdf)

## Holdout protocol

The holdout contains 12 new synthetic cases with four provisional references per class. It includes ten cases using the existing text-and-form inputs and two that also supply optional structured evidence. It covers competitive evaluation, managed and unresolved conflicts, emergency sourcing, GeM manufacturer comparisons, selective eligibility, missing sanction and disputed certificates. Two distinct sets were retained for historical development and new evaluation. The holdout inputs and references were hashed and frozen before inference. Their labels were based on the GFR and still await independent human verification. [Holdout inputs](../../dataset/optimization/cases.json) · [Reference labels and rationales](../../dataset/optimization/reference_labels.csv) · [Freeze record](../../dataset/optimization/freeze.json)

The existing runner called the optimized production workflow once per case and appended terminal results and real Ollama replies. The model was `llama3.2:3b` Q4_K_M on Ollama 0.40.21. The host used an Intel Core i7-8665U CPU, 16 GiB RAM, Windows 11 Pro 25H2 and Python 3.11.9. Each routine assessment used five sequential specialist generations and one synthesis generation. Configuration and fingerprints of the modified source are in the run manifest. [Run manifest](run_manifest.json)

Accuracy includes all attempted cases, including failed cases as errors. False approval counts provisional NON_COMPLIANT cases predicted COMPLIANT and divides by all four NON_COMPLIANT references. The report includes macro averages, weighted F1 and class-specific results. Mean elapsed time includes all terminal case attempts. Each case contributes 8.33 percentage points of overall accuracy, so 10 of 12 agreements are required to reach the nominal 80% target.

## Measured results

| Metric | Optimized production workflow |
|---|---:|
| Holdout accuracy | 91.67% (11/12) |
| Macro precision | 93.33% |
| Macro recall | 91.67% |
| Macro F1 | 91.53% |
| Weighted F1 | 91.53% |
| False approvals | 0/4 (0.00%) |
| Completion rate | 12/12 (100.00%) |
| Mean response time | 168.51 s |
| Median response time | 167.11 s |
| Sequential elapsed time | 33 min 42 s |
| Ollama generations | 72 |

All six roles completed for each case. Every generation finished on the first attempt. The full workflow met the 80% accuracy target on these provisional holdout references. [Summary metrics](summary_metrics.csv) · [Detailed results](detailed_results.csv) · [Raw Ollama trace](ollama_calls.jsonl)

| Reference class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| COMPLIANT | 4 | 100.00% | 75.00% | 85.71% |
| NON_COMPLIANT | 4 | 100.00% | 100.00% | 100.00% |
| REVIEW_REQUIRED | 4 | 80.00% | 100.00% | 88.89% |

Three of four compliant references were cleared, four non-compliant references were rejected and four review-required references were referred. The remaining compliant reference, PG-H10, was referred. [Confusion matrix CSV](confusion_matrix_c.csv) · [Per-class metrics](per_class_metrics.csv)

Figures are available as vector PDF and 300-DPI PNG. [Class distribution](../../figures/optimization/01_dataset_distribution.pdf) · [Aggregate scores](../../figures/optimization/02_aggregate_performance.pdf) · [Per-class performance](../../figures/optimization/03_per_class_performance.pdf) · [Confusion matrix](../../figures/optimization/04_confusion_c.pdf) · [Processing time](../../figures/optimization/05_processing_time.pdf)

## Remaining error and specialist contribution

PG-H10 documented the rejection of a cheaper bidder that failed a published load test. The winning bid passed that same test. Equity correctly treated the evaluation as consistent. Legality classified its own description of the compliant selection as a risk, and Social Justice transferred the losing bidder's failed test to the winning bid. Both specialist findings sent the case to manual review. Their scores did not drive that verdict. [Case record and final verdict](detailed_results.csv)

An offline diagnostic using the updated deterministic checks matched all 12 holdout references. In the live run, specialist findings produced one verdict change relative to those checks, PG-H10 from COMPLIANT to REVIEW_REQUIRED. The specialists also added case-specific material to the reports for confirmed breaches and incomplete cases. This holdout demonstrates agreement for the combined workflow and provides no additional correct classifications attributable to specialist judgment. [Deterministic assessment](../../../backend/agents/assessment.py) · [Raw production reports](raw_predictions.jsonl)

The existing 12 tests and 11 additional regression tests passed. Checksums verified preservation of the original benchmark data, reference labels, pilot results and reduced run artifacts. The holdout was evaluated once with the measured source. [Verdict tests](../../../backend/test_assessment.py) · [Evidence and outage regression tests](../../../backend/test_record_evidence.py) · [Reproduction commands](../../README.md#optimized-workflow-holdout)

## Limitations

The holdout is class-balanced, synthetic, small and targeted to failure modes in the development set. Its references are provisional. The historical 60.00% used different cases and model prompts, so the two runs do not isolate causal gains. The optional structured facts depend on the quality of the submitter's records. The text checks cover explicit English formulations and may miss coreference or paraphrases. Supplier statements and agent findings still require humans to verify document authenticity, authority and applicability. The framework screens the scoped GFR rules and does not encode every procurement exception or preference.

The specialists can send a complete case to review or miss a material issue if their interpretation of the declared case is wrong. A complete assessment establishes that the workflow produced its verdict, while the accuracy figures measure agreement with the provisional reference. Latency describes one CPU host, one installed model build, one pass and sequential inference.
