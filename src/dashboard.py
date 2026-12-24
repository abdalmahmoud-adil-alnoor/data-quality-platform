"""Standalone HTML dashboard.

Developer: Abdalmahmoud Adil Alnoor Suliman (عبدالمحمود عادل النور سليمان)
No external requests. Charts are embedded as base64 so the file works offline.
"""
from __future__ import annotations

import base64
import html
from pathlib import Path


def _img(path: Path) -> str:
    if not path.exists():
        return ""
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img alt="{html.escape(path.stem)}" src="data:image/png;base64,{data}">'


def build_dashboard(path: Path, assets: Path, summary: dict) -> Path:
    before, after = summary["before"], summary["after"]
    dim_rows = "".join(
        f"<tr><td>{d}</td><td>{before['dimensions'][d]:.2f}</td>"
        f"<td>{after['dimensions'][d]:.2f}</td>"
        f"<td class='up'>+{after['dimensions'][d] - before['dimensions'][d]:.2f}</td></tr>"
        for d in before["dimensions"])
    check_rows = "".join(
        f"<tr><td>{html.escape(r['name'])}</td><td>{r['dataset']}</td><td>{r['dimension']}</td>"
        f"<td><span class='badge {r['severity']}'>{r['severity']}</span></td>"
        f"<td>{r['failed']:,}</td><td>{r['pass_rate']:.2f}%</td>"
        f"<td>{html.escape(', '.join(r['examples'][:3]))}</td>"
        f"<td>{html.escape(r['advice_en'])}</td></tr>"
        for r in sorted(before["checks"], key=lambda x: x["failed"], reverse=True))
    audit_rows = "".join(
        f"<tr><td>{html.escape(a['action'])}</td><td>{a['dataset']}</td><td>{a['rows']:,}</td>"
        f"<td>{html.escape(a['detail'])}</td></tr>" for a in summary["audit"])
    profile_rows = "".join(
        f"<tr><td>{dataset}</td><td>{r['column']}</td><td>{r['dtype']}</td>"
        f"<td>{r['missing']:,}</td><td>{r['missing_pct']:.2f}%</td><td>{r['unique']:,}</td></tr>"
        for dataset, rows in summary["profiles"].items() for r in rows)

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data Quality Platform by Abdalmahmoud Adil Alnoor Suliman</title>
<style>
:root{{--navy:#12355b;--teal:#0e7c7b;--bg:#f4f7fa;--card:#fff;--ink:#17242f;--muted:#5b6b78}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--ink)}}
header{{background:linear-gradient(120deg,var(--navy),var(--teal));color:#fff;padding:34px 5vw}}
header h1{{margin:0 0 8px;font-size:clamp(26px,4vw,42px)}}header p{{margin:4px 0;opacity:.94}}
main{{padding:24px 5vw 48px;max-width:1280px;margin:auto}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px;margin:-34px 0 22px}}
.kpi,.card{{background:var(--card);border-radius:16px;padding:20px;box-shadow:0 8px 28px rgba(18,53,91,.10)}}
.kpi b{{display:block;font-size:34px;color:var(--navy)}}.kpi span{{color:var(--muted)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:18px}}
.card{{margin-bottom:18px;overflow-x:auto}}img{{max-width:100%;height:auto;border-radius:10px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:left;padding:9px;border-bottom:1px solid #e3ebf2;vertical-align:top}}
th{{color:var(--navy)}}.up{{color:var(--teal);font-weight:700}}
.badge{{padding:2px 8px;border-radius:99px;color:#fff;font-size:12px}}
.critical{{background:#c0392b}}.high{{background:#e0a100}}.medium{{background:#0e7c7b}}.low{{background:#7a8794}}
.note{{background:#fff7df;border:1px solid #f0d48a;border-radius:12px;padding:14px 18px}}
footer{{text-align:center;color:var(--muted);padding:26px}}
@media(max-width:640px){{main{{padding:16px 12px 36px}}.kpis{{margin-top:0}}}}
</style></head><body>
<header><h1>Data Quality Platform</h1>
<p>منصة جودة البيانات. Rule based checks, scoring, remediation, and audit trail.</p>
<p>Developed by <strong>Abdalmahmoud Adil Alnoor Suliman</strong> · عبدالمحمود عادل النور سليمان · Riyadh, Saudi Arabia</p></header>
<main>
<section class="kpis">
<div class="kpi"><b>{before['score']:.1f}</b><span>Quality score before, grade {before['grade']}</span></div>
<div class="kpi"><b>{after['score']:.1f}</b><span>Quality score after, grade {after['grade']}</span></div>
<div class="kpi"><b>{summary['rows_checked']:,}</b><span>Rows checked across {len(summary['profiles'])} datasets</span></div>
<div class="kpi"><b>{summary['checks_run']}</b><span>Declarative checks run</span></div>
<div class="kpi"><b>{summary['rows_fixed']:,}</b><span>Rows fixed or quarantined with audit</span></div>
</section>
<p class="note"><strong>Honest data note:</strong> every number on this page comes from seeded
synthetic retail data with defects injected on purpose. No real customer data is used.</p>
<section class="grid">
<div class="card"><h2>Dimension scores</h2>{_img(assets / 'dimension-scores.png')}</div>
<div class="card"><h2>Severity mix</h2>{_img(assets / 'severity-donut.png')}</div>
<div class="card"><h2>Top failing checks</h2>{_img(assets / 'top-failing-checks.png')}</div>
<div class="card"><h2>Completeness gaps</h2>{_img(assets / 'missing-by-column.png')}</div>
</section>
<section class="card"><h2>Score by dimension</h2>
<table><tr><th>Dimension</th><th>Before</th><th>After</th><th>Gain</th></tr>{dim_rows}</table></section>
<section class="card"><h2>Checks before remediation, with advice</h2>
<table><tr><th>Check</th><th>Dataset</th><th>Dimension</th><th>Severity</th><th>Failed</th>
<th>Pass rate</th><th>Example ids</th><th>Advice</th></tr>{check_rows}</table></section>
<section class="card"><h2>Remediation audit trail</h2>
<table><tr><th>Action</th><th>Dataset</th><th>Rows</th><th>Detail</th></tr>{audit_rows}</table></section>
<section class="card"><h2>Column profiles before remediation</h2>
<table><tr><th>Dataset</th><th>Column</th><th>Type</th><th>Missing</th><th>Missing %</th>
<th>Unique</th></tr>{profile_rows}</table></section>
</main>
<footer>Data Quality Platform · Developed by Abdalmahmoud Adil Alnoor Suliman ·
عبدالمحمود عادل النور سليمان · Open source, MIT License</footer>
</body></html>"""
    path.write_text(page, encoding="utf-8")
    return path
