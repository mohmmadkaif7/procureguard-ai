# ProcureGuard AI experimental evaluation

This directory supports the paper *Multi-Agent AI Framework for Ethical and Legally Compliant Procurement*. The three-case live pilot uses synthetic inputs. The separate 30-case benchmark is ready for independent faculty review. The draft design contains 10 cases per screening class, and each row has a regulatory basis and justification.

- [Provisional reference labels for faculty review](dataset/reference_labels.csv)
- [Benchmark input records](dataset/benchmark_cases.json)
- [Methodology and production implementation audit](methodology.md)
- [Pilot findings and runtime estimate](results/experimental_summary.md)
- [Pilot scores](results/pilot/summary_metrics.csv) and [raw inference trace](results/pilot/ollama_calls.jsonl)
- [Draft benchmark distribution](figures/benchmark/01_dataset_distribution.pdf) and [pilot figures](figures/pilot/)
- [Reduced evaluation selection](dataset/reduced/selection.json), [results](results/reduced/experimental_summary.md) and [figures](figures/reduced/)
- [Optimization error analysis and holdout report](results/optimization/experimental_summary.md) and [holdout freeze](dataset/optimization/freeze.json)

## Setup and pilot reproduction

Run the following in PowerShell from the repository root. This uses the project's Python 3.11.9 environment and keeps research packages in a workspace-local target. Ollama must be running locally with the recorded model digest. Inspect it with `ollama list` and compare the full digest in `GET /api/tags` with the [pilot manifest](results/pilot/run_manifest.json).

```powershell
.\backend\venv\Scripts\python.exe -m pip install --target .tmp/research-packages -r research/requirements.txt
$env:PYTHONPATH = (Join-Path (Get-Location) '.tmp/research-packages')
$env:MPLCONFIGDIR = (Join-Path (Get-Location) '.tmp/matplotlib')
ollama list
.\backend\venv\Scripts\python.exe research/scripts/generate_dataset.py --check
.\backend\venv\Scripts\python.exe research/scripts/run_evaluation.py --phase pilot --output-dir research/results/pilot_replication
.\backend\venv\Scripts\python.exe research/scripts/calculate_metrics.py --phase pilot --results-dir research/results/pilot_replication
.\backend\venv\Scripts\python.exe research/scripts/generate_graphs.py --phase pilot --results-dir research/results/pilot_replication --output-dir research/figures/pilot_replication
```

To initialise new draft files from the authored scenarios, use `generate_dataset.py --output-dir <new-directory>`. The supplied draft, pilot inputs and pilot labels are stored alongside the scripts.

## Reduced evaluation using provisional references

The reduced evaluation uses 15 original benchmark cases, with five per provisional class. The selection fixes five scenario topics within each class and picks one candidate per topic by a seeded SHA-256 ordering. The selection was recorded before the first evaluation. It is a purposive coverage sample. The manifest includes the exact case and reference hashes and the selection file hash. The classifications have not been independently verified. [Selection plan and case IDs](dataset/reduced/selection.json) · [Frozen provisional references](dataset/reduced/reference_labels.csv)

After the dependency setup above, verify the selection and calculate or regenerate outputs with the following commands.

```powershell
.\backend\venv\Scripts\python.exe research/scripts/select_reduced.py --check
.\backend\venv\Scripts\python.exe research/scripts/calculate_metrics.py --phase reduced
.\backend\venv\Scripts\python.exe research/scripts/generate_graphs.py --phase reduced
```

For a replication, use `run_evaluation.py --phase reduced --output-dir research/results/reduced_replication`. For an interrupted run, add `--resume` to the original command. Set `--results-dir` on the metrics and figure commands when using a replication directory, and set `--output-dir` on the figure command to keep the replication figures separate.

## Optimized workflow holdout

The 12 newly authored cases and provisional labels in `dataset/optimization/` were frozen before inference. This phase calls the production workflow as approach C and writes its own checkpoint, metrics and figures.

```powershell
.\backend\venv\Scripts\python.exe research/scripts/run_evaluation.py --phase optimization
.\backend\venv\Scripts\python.exe research/scripts/calculate_metrics.py --phase optimization
.\backend\venv\Scripts\python.exe research/scripts/generate_graphs.py --phase optimization
```

Use `--resume` on the evaluation command to continue its original checkpoint. For a separate replication, set `--output-dir` on the runner, `--results-dir` on both reporting commands and `--output-dir` on the plotting command.

## Full benchmark after independent faculty review

Prepare `research/dataset/reference_labels.reviewed.csv` from the draft CSV. The reviewer can correct classifications, rationale and rule references while preserving the case IDs. Set `review_status` to `INDEPENDENTLY_REVIEWED` for each row after review, and retain the reviewer sign-off with the research records. If review changes the original class balance, report the approved distribution. Keep the exact approved CSV for the run and future resume commands.

```powershell
.\backend\venv\Scripts\python.exe research/scripts/run_evaluation.py --phase benchmark --reviewed-labels research/dataset/reference_labels.reviewed.csv
```

To resume an interrupted run, repeat the command with `--resume`.

```powershell
.\backend\venv\Scripts\python.exe research/scripts/run_evaluation.py --phase benchmark --reviewed-labels research/dataset/reference_labels.reviewed.csv --resume
```

The runner saves each terminal case and approach pair immediately. Resume skips completed and failed terminal evaluations. A case interrupted before its terminal checkpoint is processed again. The manifest checks the input and reference files, inference source, runtime settings and model digest. Run with the same Python configuration and model. Use a different `--output-dir` for a replication.

When all 90 benchmark evaluations have terminal records, calculate metrics and generate the benchmark figures.

```powershell
.\backend\venv\Scripts\python.exe research/scripts/calculate_metrics.py --phase benchmark
.\backend\venv\Scripts\python.exe research/scripts/generate_graphs.py --phase benchmark
```

## Output files

| Location | Contents |
|---|---|
| `dataset/*_cases.json` | Label-free production case records |
| `dataset/*labels.csv` | Provisional references and supporting rationale |
| `results/<phase>/run_manifest.json` | Hardware, model, Git commit and input fingerprints |
| `results/<phase>/raw_predictions.jsonl` | One terminal verdict or failure per case and approach |
| `results/<phase>/ollama_calls.jsonl` | Request payloads, raw replies, call timing and errors, joined by `evaluation_id` |
| `results/<phase>/detailed_results.csv` | Case-level predictions, timing, correctness, findings and errors |
| `results/<phase>/summary_metrics.csv` and `.json` | Performance and computational cost by approach |
| `results/<phase>/per_class_metrics.csv` | Precision, recall, F1 and support by reference class |
| `results/<phase>/confusion_matrix_*.csv` | Reference classes by predicted class, including failure |
| `figures/<phase>/` | 300-DPI PNG and PDF figures |
