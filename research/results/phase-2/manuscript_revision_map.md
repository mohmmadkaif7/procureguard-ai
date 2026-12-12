# Manuscript revision map

Use the verified Phase 2 report and machine-readable artifacts when revising the manuscript. The repository contains its experimental methodology and related figure and results archives. This map identifies the sections and tables by their purpose. [Experimental methodology](../../methodology.md)

| Manuscript area | Revision after verification |
| --- | --- |
| Abstract and contributions | Report the measured same-day runtime change with the frozen-set verdict metrics and the observed latency against both targets. |
| System architecture and implementation | Describe the separate Legality support and concern fields, the schema recovery path, the advisory-risk handling, and deterministic mandatory precedence. Retain the six sequential agent roles. |
| Evaluation design and reproducibility | Identify the Phase 1 checkpoint, fixed model digest and settings, same-day sequencing, cold-run definition, system resource sampling, and the separate development and provisional evaluation sets. |
| Runtime and resource tables | Add cold and warm latency, mean and median case duration, stage timing, cached and generated tokens, throughput, retries and host resource measurements per agent. |
| Prediction and safety tables | Give accuracy, macro precision, macro recall, macro F1, completion, false-approval counts with denominators, and mandatory finding preservation. Report the frozen and provisional holdouts in separate rows. |
| Error analysis | Explain the competitive GeM finding-label failure, the role of the structured concern, and any remaining verdict and evidence errors shown by live and benchmark tests. |
| Threats to validity | State the small synthetic samples, provisional labels, model output variation, single CPU host, host-level resource counters, and the effect of model residency and cache state. |
| Conclusion | Limit speed, reliability, and accuracy claims to the measured configuration and observed cases. |

The corresponding headings in the repository's experimental methodology are **Production implementation audit**, **Synthetic cases and reference protocol**, **Comparators and inference**, **Metrics and failure accounting**, and **Threats to validity**. Keep the original approaches A, B and C experiment separate from this Phase 1 versus Phase 2 comparison. The interrupted run belongs in failure accounting, alongside the clean restart and its power-management control. [Experimental methodology](../../methodology.md) · [Phase 2 report](performance_report.md)
