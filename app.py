#!/usr/bin/env python3
"""Data Quality Platform CLI.

Developer: Abdalmahmoud Adil Alnoor Suliman (عبدالمحمود عادل النور سليمان)

Usage:
  python3 app.py run            Generate data, check, remediate, build dashboard
  python3 app.py check          Print check results only
  python3 app.py check-csv FILE --dataset customers
                                Run the customer rules against your own CSV
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.engine import DEFAULT_RULES, run_all  # noqa: E402
from src.generator import generate  # noqa: E402
from src.pipeline import evaluate, run_pipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Data Quality Platform by Abdalmahmoud Adil Alnoor Suliman")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="Full pipeline with dashboard")
    sub.add_parser("check", help="Checks only on synthetic data")
    csv_parser = sub.add_parser("check-csv", help="Check your own CSV file")
    csv_parser.add_argument("file")
    csv_parser.add_argument("--dataset", default="customers",
                            choices=["customers", "products", "orders"])
    args = parser.parse_args()

    if args.command == "run":
        summary = run_pipeline()
        print(f"Score before {summary['before']['score']} ({summary['before']['grade']})")
        print(f"Score after  {summary['after']['score']} ({summary['after']['grade']})")
        print(f"Gain +{summary['score_gain']} points, {summary['rows_fixed']:,} rows fixed or quarantined")
        print("Dashboard: dashboard.html")
        print("Developed by Abdalmahmoud Adil Alnoor Suliman")
        return 0

    if args.command == "check":
        result = evaluate(generate())
        print(json.dumps({k: result[k] for k in ("score", "grade", "dimensions")},
                         ensure_ascii=False, indent=2))
        for check in sorted(result["checks"], key=lambda c: c["failed"], reverse=True):
            print(f"{check['failed']:>6,} failed  {check['pass_rate']:6.2f}%  {check['name']}")
        return 0

    import pandas as pd
    frame = pd.read_csv(args.file)
    data = generate()
    data[args.dataset] = frame
    rules = [r for r in DEFAULT_RULES if r["dataset"] == args.dataset
             and r["type"] != "referential"]
    for result in run_all(rules, data):
        print(f"{result.failed:>6,} failed  {result.pass_rate:6.2f}%  {result.name}")
        if result.examples:
            print(f"         examples: {', '.join(result.examples)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
