"""Column profiler. Developer: Abdalmahmoud Adil Alnoor Suliman."""
from __future__ import annotations

import pandas as pd


def profile_frame(df: pd.DataFrame) -> list[dict]:
    rows = []
    for col in df.columns:
        s = df[col]
        row = {
            "column": col,
            "dtype": str(s.dtype),
            "rows": int(len(s)),
            "missing": int(s.isna().sum()),
            "missing_pct": round(100 * float(s.isna().mean()), 2),
            "unique": int(s.nunique(dropna=True)),
            "unique_pct": round(100 * s.nunique(dropna=True) / max(len(s), 1), 2),
        }
        numeric = pd.to_numeric(s, errors="coerce")
        if numeric.notna().sum() > 0 and str(s.dtype) != "object":
            row.update({
                "min": round(float(numeric.min()), 2), "max": round(float(numeric.max()), 2),
                "mean": round(float(numeric.mean()), 2), "median": round(float(numeric.median()), 2),
                "std": round(float(numeric.std()), 2),
            })
        else:
            top = s.dropna().astype(str).value_counts()
            row["top_value"] = str(top.index[0]) if len(top) else ""
            row["top_value_count"] = int(top.iloc[0]) if len(top) else 0
        rows.append(row)
    return rows


def profile_all(data: dict[str, pd.DataFrame]) -> dict[str, list[dict]]:
    return {name: profile_frame(df) for name, df in data.items()}
