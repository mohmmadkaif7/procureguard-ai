"""Write the dataset and performance figures as 300-DPI PNG and vector PDF."""

import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

from common import (
    APPROACHES, CLASSES, DATASET, PHASE_CASE_FILES, RESEARCH, input_path, read_cases,
    read_labels, read_records, results_path,
)

CLASS_LABELS = ("Compliant", "Non-\ncompliant", "Review\nrequired")
METHOD_LABELS = ("A  Rule-based", "B  Single agent", "C  ProcureGuard AI")
COLORS = ("#285780", "#2a786e", "#94481f")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 9,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "pdf.fonttype": 42, "figure.dpi": 300,
})


def save(fig, path):
    for suffix in (".png", ".pdf"):
        fig.savefig(path.with_suffix(suffix), dpi=300, facecolor="white")
    plt.close(fig)


def plot_distribution(distribution, out, title):
    fig, ax = plt.subplots(figsize=(3.5, 2.35), layout="constrained")
    counts = [distribution[key] for key in CLASSES]
    bars = ax.bar(CLASS_LABELS, counts, width=0.6, color="#285780")
    ax.bar_label(bars, padding=2)
    ax.set(ylim=(0, max(counts) * 1.23), title=title, ylabel="Cases")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.25)
    save(fig, out / "01_dataset_distribution")


def plot_comparison(metrics, key, path, title, xlabel, *, rate=False):
    fig, ax = plt.subplots(figsize=(3.5, 2.05), layout="constrained")
    values = [metrics[method][key] for method in APPROACHES]
    bars = ax.barh(METHOD_LABELS, [value or 0 for value in values], height=0.53, color=COLORS)
    if rate:
        annotations = [f"{value:.1%}" if value is not None else "N/A" for value in values]
        ax.set_xlim(0, 1.24)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1))
    else:
        annotations = [f"{value:.2f}" if value >= 0.01 else "<0.01" for value in values]
        ax.set_xlim(0, max(values) * 1.26 or 1)
    ax.bar_label(bars, labels=annotations, padding=3)
    ax.invert_yaxis()
    ax.set(title=title, xlabel=xlabel)
    ax.grid(axis="x", alpha=0.25)
    save(fig, path)


def plot_score_comparison(metrics, out, phase):
    fig, ax = plt.subplots(figsize=(3.5, 2.35), layout="constrained")
    groups = range(3)
    for index, (method, color, hatch) in enumerate(zip(APPROACHES, COLORS, ("", "//", ".."), strict=True)):
        heights = [metrics[method][key] for key in ("macro_precision", "macro_recall", "macro_f1")]
        positions = [group + (index - 1) * 0.24 for group in groups]
        ax.bar(positions, heights, width=0.22, color=color, hatch=hatch,
               edgecolor="#303030", linewidth=0.3, label=method)
    ax.set(xticks=list(groups), xticklabels=("Precision", "Recall", "F1"),
           ylabel="Macro score", ylim=(0, 1.06), title=f"{phase} macro-averaged scores")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    fig.legend(loc="outside upper center", ncols=3, frameon=False)
    ax.grid(axis="y", alpha=0.25)
    save(fig, out / "03_precision_recall_f1")


def plot_matrix(item, out, title, maximum):
    fig, ax = plt.subplots(figsize=(3.5, 2.55), layout="constrained")
    matrix = item["confusion_matrix"]
    ax.pcolormesh([-0.5, 0.5, 1.5, 2.5, 3.5], [-0.5, 0.5, 1.5, 2.5],
                  matrix, cmap="Blues", vmin=0, vmax=maximum)
    ax.invert_yaxis()
    for row, cells in enumerate(matrix):
        for col, count in enumerate(cells):
            ax.text(col, row, str(count), ha="center", va="center",
                    color="white" if count > maximum * 0.55 else "#14191f")
    ax.set(xticks=range(4), xticklabels=(*CLASS_LABELS, "Failure"), yticks=range(3),
           yticklabels=CLASS_LABELS, title=title, xlabel="Predicted verdict", ylabel="Reference verdict")
    ax.tick_params(length=0)
    save(fig, out)


def plot_optimization(item, out, results, distribution):
    fig, ax = plt.subplots(figsize=(3.5, 2.5), layout="constrained")
    names = ("Accuracy", "Macro precision", "Macro recall", "Macro / weighted F1", "False approval")
    scores = [item[key] for key in (
        "accuracy", "macro_precision", "macro_recall", "macro_f1", "false_approval_rate",
    )]
    bars = ax.barh(names, scores, height=0.61, color=[COLORS[0]] * 4 + [COLORS[2]])
    ax.bar_label(bars, labels=[f"{value:.1%}" for value in scores], padding=3)
    ax.invert_yaxis()
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set(xlim=(0, 1.32), title="Optimized holdout performance")
    ax.grid(axis="x", alpha=0.25)
    save(fig, out / "02_aggregate_performance")

    fig, ax = plt.subplots(figsize=(3.5, 2.5), layout="constrained")
    groups = range(len(CLASSES))
    for index, (score, color) in enumerate(zip(("precision", "recall", "f1"), COLORS, strict=True)):
        values = [item["per_class"][label][score] for label in CLASSES]
        ax.bar([group + (index - 1) * 0.23 for group in groups], values, width=0.22,
               label=score.upper() if score == "f1" else score.capitalize(), color=color)
    ax.set(xticks=list(groups), xticklabels=CLASS_LABELS, ylim=(0, 1.06),
           ylabel="Score", title="Holdout per-class performance")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    fig.legend(loc="outside upper center", ncols=3, frameon=False)
    ax.grid(axis="y", alpha=0.25)
    save(fig, out / "03_per_class_performance")

    plot_matrix(item, out / "04_confusion_c", "Holdout confusion matrix",
                max(distribution.values()))

    rows = read_records(results / "raw_predictions.jsonl")
    fig, ax = plt.subplots(figsize=(3.5, 3.4), layout="constrained")
    ax.barh([row["case_id"] for row in rows], [row["elapsed_seconds"] for row in rows], color=COLORS[0])
    ax.axvline(item["mean_seconds"], color=COLORS[2], linestyle="--",
               label=f"Mean {item['mean_seconds']:.1f} s")
    ax.invert_yaxis()
    ax.set(title="Holdout processing time", xlabel="Seconds per assessment")
    fig.legend(loc="outside upper center", fontsize=7, frameon=False)
    ax.grid(axis="x", alpha=0.25)
    save(fig, out / "05_processing_time")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=PHASE_CASE_FILES)
    parser.add_argument("--distribution-only", action="store_true")
    parser.add_argument("--results-dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    out = args.output_dir or RESEARCH / "figures" / args.phase
    out.mkdir(parents=True, exist_ok=True)
    phase = args.phase.capitalize()
    if args.distribution_only:
        file_name = {
            "pilot": "pilot_reference_labels.csv", "benchmark": "reference_labels.csv",
            "reduced": "reduced/reference_labels.csv", "optimization": "optimization/reference_labels.csv",
        }[args.phase]
        labels = read_labels(DATASET / file_name, read_cases(input_path(args.phase)))
        distribution = Counter(row["expected_classification"] for row in labels.values())
        plot_distribution(distribution, out, f"{phase} draft reference classes (n={len(labels)})")
        return

    results = args.results_dir or results_path(args.phase)
    data = json.loads((results / "summary_metrics.json").read_text(encoding="utf-8"))
    if data["phase"] != args.phase:
        raise ValueError("Metrics do not belong to the requested phase.")
    metrics = data["approaches"]
    distribution = data["dataset_distribution"]
    count = data["reference_case_count"]
    if args.phase == "optimization":
        plot_distribution(distribution, out, f"Holdout provisional references (n={count})")
        plot_optimization(metrics["C"], out, results, distribution)
        print(f"Wrote optimized holdout figures in PNG and PDF to {out}")
        return
    plot_distribution(distribution, out, f"{phase} reference classes (n={count})")
    plot_comparison(metrics, "accuracy", out / "02_accuracy", f"{phase} accuracy", "Correct verdicts", rate=True)
    plot_score_comparison(metrics, out, phase)
    for index, method in enumerate(APPROACHES, start=4):
        plot_matrix(metrics[method], out / f"0{index}_confusion_{method.lower()}",
                    f"{phase} confusion matrix\n{method} · {APPROACHES[method]}", max(distribution.values()))
    plot_comparison(metrics, "mean_seconds", out / "07_average_processing_time",
                    f"{phase} mean processing time", "Seconds per evaluation")
    plot_comparison(metrics, "false_approval_rate", out / "08_false_approval_rate",
                    f"{phase} false approval rate", "Fraction of non-compliant references", rate=True)
    if args.phase == "reduced":
        plot_comparison(metrics, "completion_rate", out / "09_completion_rate",
                        f"{phase} completion rate", "Evaluations returning a verdict", rate=True)
    print(f"Wrote {args.phase} figures in PNG and PDF to {out}")


if __name__ == "__main__":
    main()
