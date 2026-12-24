"""End to end pipeline. Developer: Abdalmahmoud Adil Alnoor Suliman."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .charts import make_charts
from .dashboard import build_dashboard
from .engine import DEFAULT_RULES, dimension_scores, grade, overall_score, run_all
from .generator import generate
from .profiler import profile_all
from .remediation import remediate

ROOT = Path(__file__).resolve().parents[1]


def evaluate(data: dict[str, pd.DataFrame], rules=None) -> dict:
    results = run_all(rules or DEFAULT_RULES, data)
    score = overall_score(results)
    return {
        "score": round(score, 2),
        "grade": grade(score),
        "dimensions": {k: round(v, 2) for k, v in dimension_scores(results).items()},
        "checks": [r.to_dict() for r in results],
        "failed_rows_total": int(sum(r.failed for r in results)),
    }


def run_pipeline(root: Path = ROOT, seed: int = 42) -> dict:
    data = generate(seed=seed)
    profiles = profile_all(data)
    before = evaluate(data)

    cleaned, audit = remediate(data)
    checkable = {k: cleaned[k] for k in ("customers", "products", "orders")}
    after = evaluate(checkable)

    assets = root / "assets"
    before_results = run_all(DEFAULT_RULES, data)
    charts = make_charts(assets, before["dimensions"], after["dimensions"], before_results, profiles)

    summary = {
        "project": "Data Quality Platform",
        "developer": "Abdalmahmoud Adil Alnoor Suliman",
        "developer_ar": "عبدالمحمود عادل النور سليمان",
        "data_note": "Seeded synthetic retail data with defects injected on purpose. No real customer data.",
        "seed": seed,
        "rows_checked": int(sum(len(df) for df in data.values())),
        "checks_run": len(DEFAULT_RULES),
        "rows_fixed": int(sum(a["rows"] for a in audit)),
        "quarantined_orders": int(len(cleaned.get("quarantine_orders", []))),
        "before": before,
        "after": after,
        "score_gain": round(after["score"] - before["score"], 2),
        "audit": audit,
        "profiles": profiles,
        "charts": charts,
    }

    (root / "data").mkdir(exist_ok=True)
    (root / "outputs").mkdir(exist_ok=True)
    for name, df in data.items():
        df.to_csv(root / "data" / f"{name}-raw.csv", index=False)
    for name, df in cleaned.items():
        df.to_csv(root / "outputs" / f"{name}-clean.csv", index=False)
    (root / "outputs" / "run-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    build_dashboard(root / "dashboard.html", assets, summary)
    _preview(assets, summary)
    return summary


def _preview(assets: Path, summary: dict) -> None:
    """Composite preview image for the portfolio card and README."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(14, 7.6))
    fig.patch.set_facecolor("#f4f7fa")
    fig.text(.04, .94, "Data Quality Platform", fontsize=27, fontweight="bold", color="#12355b")
    fig.text(.04, .905, "Rule based checks, scoring, remediation, and audit trail. Synthetic data.",
             fontsize=13, color="#405463")
    fig.text(.04, .865, "Developed by Abdalmahmoud Adil Alnoor Suliman", fontsize=12, color="#0e7c7b")
    kpis = [(f"{summary['before']['score']:.1f}", "score before"),
            (f"{summary['after']['score']:.1f}", "score after"),
            (f"{summary['checks_run']}", "checks run"),
            (f"{summary['rows_checked']:,}", "rows checked")]
    for i, (value, label) in enumerate(kpis):
        x = .04 + i * .16
        fig.text(x, .79, value, fontsize=25, fontweight="bold", color="#12355b")
        fig.text(x, .755, label, fontsize=11, color="#5b6b78")
    ax1 = fig.add_axes([.03, .06, .58, .62]); ax1.axis("off")
    ax1.imshow(mpimg.imread(assets / "dimension-scores.png"))
    ax2 = fig.add_axes([.63, .06, .34, .62]); ax2.axis("off")
    ax2.imshow(mpimg.imread(assets / "severity-donut.png"))
    fig.savefig(assets / "dashboard-preview.png", dpi=160, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
