"""Charts. Developer: Abdalmahmoud Adil Alnoor Suliman. Synthetic data only."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

NAVY, TEAL, AMBER, RED, GREY = "#12355b", "#0e7c7b", "#e0a100", "#c0392b", "#7a8794"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titlesize": 12, "axes.labelsize": 10})


def _save(fig, path: Path):
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def make_charts(assets: Path, before_scores, after_scores, before_results, profiles) -> list[str]:
    assets.mkdir(parents=True, exist_ok=True)
    made = []
    dims = list(before_scores.keys())
    x = np.arange(len(dims))

    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.bar(x - .2, [before_scores[d] for d in dims], .4, label="Before remediation", color=RED)
    ax.bar(x + .2, [after_scores[d] for d in dims], .4, label="After remediation", color=TEAL)
    ax.set_xticks(x, dims, rotation=18, ha="right")
    ax.set_ylim(80, 100.5); ax.set_ylabel("Score out of 100")
    ax.set_title("Data quality by dimension, before and after\nSynthetic data, Abdalmahmoud Adil Alnoor Suliman")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2); ax.grid(axis="y", alpha=.25)
    for i, d in enumerate(dims):
        ax.text(i - .2, before_scores[d] + .25, f"{before_scores[d]:.1f}", ha="center", fontsize=8)
        ax.text(i + .2, after_scores[d] + .25, f"{after_scores[d]:.1f}", ha="center", fontsize=8)
    _save(fig, assets / "dimension-scores.png"); made.append("dimension-scores.png")

    failed = sorted([r for r in before_results if r.failed], key=lambda r: r.failed, reverse=True)[:12]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh([r.name for r in failed][::-1], [r.failed for r in failed][::-1], color=NAVY)
    ax.set_xlabel("Failed rows")
    ax.set_title("Top failing checks before remediation\nSynthetic data")
    ax.grid(axis="x", alpha=.25)
    for i, r in enumerate(failed[::-1]):
        ax.text(r.failed + 12, i, f"{r.failed:,}", va="center", fontsize=9)
    _save(fig, assets / "top-failing-checks.png"); made.append("top-failing-checks.png")

    sev = {}
    for r in before_results:
        sev[r.severity] = sev.get(r.severity, 0) + r.failed
    order = [s for s in ["critical", "high", "medium", "low"] if sev.get(s)]
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    ax.pie([sev[s] for s in order], labels=[f"{s}\n{sev[s]:,}" for s in order],
           colors=[RED, AMBER, TEAL, GREY][:len(order)], autopct="%1.1f%%", pctdistance=.78,
           wedgeprops={"width": .42, "edgecolor": "white"})
    ax.set_title("Failed rows by severity\nSynthetic data")
    _save(fig, assets / "severity-donut.png"); made.append("severity-donut.png")

    cols, missing = [], []
    for dataset, rows in profiles.items():
        for row in rows:
            if row["missing_pct"] > 0:
                cols.append(f"{dataset}.{row['column']}")
                missing.append(row["missing_pct"])
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.barh(cols[::-1], missing[::-1], color=AMBER)
    ax.set_xlabel("Missing percent")
    ax.set_title("Completeness gaps by column\nSynthetic data")
    ax.grid(axis="x", alpha=.25)
    _save(fig, assets / "missing-by-column.png"); made.append("missing-by-column.png")
    return made
