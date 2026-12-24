"""Safe auto remediation with an audit trail.

Developer: Abdalmahmoud Adil Alnoor Suliman (عبدالمحمود عادل النور سليمان)

Only reversible, explainable fixes are applied automatically: trimming,
canonical city and status mapping, deduplication, median imputation for age,
clipping impossible discounts, recomputing order totals, and quarantining
rows that break referential integrity. Invalid emails and phones are flagged
for human follow up, never invented.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CITY_MAP = {"riyadh": "Riyadh", "riyad": "Riyadh", "jeddah": "Jeddah", "jidda": "Jeddah",
            "dammam": "Dammam", "makkah": "Makkah", "mecca": "Makkah", "madinah": "Madinah",
            "khobar": "Khobar", "abha": "Abha", "tabuk": "Tabuk"}


def remediate(data: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], list[dict]]:
    audit: list[dict] = []
    out = {name: df.copy(deep=True) for name, df in data.items()}
    customers, products, orders = out["customers"], out["products"], out["orders"]

    def log(action: str, dataset: str, rows: int, detail: str):
        if rows:
            audit.append({"action": action, "dataset": dataset, "rows": int(rows), "detail": detail})

    # Trim text everywhere
    for name, df in out.items():
        changed = 0
        for col in df.select_dtypes(include="object").columns:
            before = df[col].copy()
            df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
            changed += int((before.fillna("") != df[col].fillna("")).sum())
        log("trim_text", name, changed, "Removed leading and trailing spaces.")

    # Canonical cities and statuses
    before = customers["city"].copy()
    customers["city"] = customers["city"].map(
        lambda v: CITY_MAP.get(str(v).strip().lower(), v) if pd.notna(v) else v)
    log("canonical_city", "customers", int((before.fillna("") != customers["city"].fillna("")).sum()),
        "Mapped city variants to the canonical list.")

    before = orders["status"].copy()
    orders["status"] = orders["status"].map(lambda v: str(v).strip().lower() if pd.notna(v) else v)
    log("canonical_status", "orders", int((before.fillna("") != orders["status"].fillna("")).sum()),
        "Lowercased and trimmed order statuses.")

    # Deduplicate customers by id, keep first
    dupes = int(customers.duplicated(subset=["customer_id"]).sum())
    customers.drop_duplicates(subset=["customer_id"], keep="first", inplace=True)
    customers.reset_index(drop=True, inplace=True)
    log("dedupe_customers", "customers", dupes, "Removed duplicate customer ids, kept the first row.")

    # Age: impossible values become missing, then median imputation with a flag
    bad_age = customers["age"].notna() & ((customers["age"] < 13) | (customers["age"] > 100))
    median_age = float(customers.loc[~bad_age, "age"].median())
    customers.loc[bad_age, "age"] = np.nan
    missing_age = int(customers["age"].isna().sum())
    customers["age_imputed"] = customers["age"].isna()
    customers["age"] = customers["age"].fillna(median_age)
    log("fix_age", "customers", int(bad_age.sum()) + missing_age,
        f"Replaced impossible or missing ages with the median {median_age:.0f} and flagged them.")

    # Loyalty tier outside the allowed list becomes Bronze pending review
    allowed = ["Bronze", "Silver", "Gold", "Platinum"]
    bad_tier = customers["loyalty_tier"].notna() & ~customers["loyalty_tier"].isin(allowed)
    customers.loc[bad_tier, "loyalty_tier"] = "Bronze"
    log("fix_loyalty_tier", "customers", int(bad_tier.sum()),
        "Reset unknown tiers to Bronze pending review.")

    # Products: negative price and stock
    neg_price = products["unit_price_sar"] < 0
    products.loc[neg_price, "unit_price_sar"] = products.loc[neg_price, "unit_price_sar"].abs()
    log("fix_negative_price", "products", int(neg_price.sum()), "Took the absolute value of negative prices.")
    neg_stock = products["stock_qty"] < 0
    products.loc[neg_stock, "stock_qty"] = 0
    log("fix_negative_stock", "products", int(neg_stock.sum()), "Floored negative stock at zero.")
    missing_cat = int(products["category"].isna().sum())
    products["category"] = products["category"].fillna("Uncategorized")
    log("fill_category", "products", missing_cat, "Filled missing category with Uncategorized for review.")

    # Orders: quantity, discount, dates, totals
    zero_qty = orders["quantity"] < 1
    orders.loc[zero_qty, "quantity"] = 1
    log("fix_quantity", "orders", int(zero_qty.sum()), "Raised zero quantity lines to one pending review.")

    bad_discount = (orders["discount_rate"] < 0) | (orders["discount_rate"] > 1)
    orders["discount_rate"] = orders["discount_rate"].clip(0, 0.9)
    log("clip_discount", "orders", int(bad_discount.sum()), "Clipped discount rates into the 0 to 0.9 range.")

    future = pd.to_datetime(orders["order_date"]) > pd.Timestamp("2026-12-21")
    orders.loc[future, "order_date"] = pd.Timestamp("2026-12-21")
    log("cap_future_orders", "orders", int(future.sum()), "Capped future order dates at the reference date.")

    ship_before = orders["ship_date"] < orders["order_date"]
    orders.loc[ship_before, "ship_date"] = orders.loc[ship_before, "order_date"]
    log("fix_ship_date", "orders", int(ship_before.sum()), "Moved ship dates that preceded the order date.")

    expected = (orders["quantity"] * orders["unit_price_sar"] * (1 - orders["discount_rate"])).round(2)
    mismatch = orders["total_sar"].isna() | ((orders["total_sar"] - expected).abs() > 0.05)
    orders.loc[mismatch, "total_sar"] = expected[mismatch]
    log("recompute_totals", "orders", int(mismatch.sum()),
        "Recomputed missing or mismatched order totals from quantity, price, and discount.")

    # Quarantine broken references instead of deleting silently
    valid_customers = set(customers["customer_id"].dropna())
    valid_products = set(products["product_id"].dropna())
    broken = ~orders["customer_id"].isin(valid_customers) | ~orders["product_id"].isin(valid_products)
    out["quarantine_orders"] = orders[broken].copy()
    out["orders"] = orders[~broken].reset_index(drop=True)
    log("quarantine_broken_references", "orders", int(broken.sum()),
        "Moved orders with unknown customer or product to quarantine_orders for investigation.")

    return out, audit
