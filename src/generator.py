"""Synthetic messy retail data generator.

Developer: Abdalmahmoud Adil Alnoor Suliman (عبدالمحمود عادل النور سليمان)

The data is fully synthetic and seeded. Quality problems are injected on
purpose and counted, so the rule engine can be tested against known defects.
No real customer, order, or company data is used.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CITIES = ["Riyadh", "Jeddah", "Dammam", "Makkah", "Madinah", "Khobar", "Abha", "Tabuk"]
CITY_VARIANTS = {"Riyadh": ["riyadh", "RIYADH ", "Riyad"], "Jeddah": ["jeddah", "Jeddah ", "Jidda"],
                 "Dammam": ["dammam", "DAMMAM"], "Makkah": ["makkah", "Mecca"]}
CATEGORIES = ["Electronics", "Grocery", "Fashion", "Home", "Beauty", "Sports"]
CHANNELS = ["Online", "Store", "Mobile App", "Marketplace"]
STATUSES = ["completed", "shipped", "pending", "cancelled", "returned"]
FIRST = ["Ahmed", "Sara", "Mohammed", "Noura", "Khalid", "Fatima", "Omar", "Layla",
         "Youssef", "Huda", "Tariq", "Mona", "Faisal", "Reem", "Hassan", "Dana"]
LAST = ["Alharbi", "Alotaibi", "Alshammari", "Alqahtani", "Aldossari", "Almutairi",
        "Alzahrani", "Alghamdi", "Alsubaie", "Alrashid"]


def generate(seed: int = 42, n_customers: int = 3000, n_products: int = 120,
             n_orders: int = 8000) -> dict[str, pd.DataFrame]:
    """Return customers, products, and orders with injected quality defects."""
    rng = np.random.default_rng(seed)

    customers = pd.DataFrame({
        "customer_id": [f"C{10000 + i}" for i in range(n_customers)],
        "full_name": [f"{rng.choice(FIRST)} {rng.choice(LAST)}" for _ in range(n_customers)],
        "email": [f"user{i}@example.com" for i in range(n_customers)],
        "phone": [f"+9665{rng.integers(10000000, 99999999)}" for _ in range(n_customers)],
        "city": rng.choice(CITIES, n_customers, p=[.34, .22, .12, .09, .07, .07, .05, .04]),
        "age": rng.integers(18, 76, n_customers).astype(float),
        "signup_date": pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 1000, n_customers), unit="D"),
        "loyalty_tier": rng.choice(["Bronze", "Silver", "Gold", "Platinum"], n_customers, p=[.5, .3, .15, .05]),
    })

    products = pd.DataFrame({
        "product_id": [f"P{1000 + i}" for i in range(n_products)],
        "product_name": [f"{rng.choice(CATEGORIES)} Item {i + 1}" for i in range(n_products)],
        "category": rng.choice(CATEGORIES, n_products),
        "unit_price_sar": np.round(rng.lognormal(5.2, 0.9, n_products), 2),
        "stock_qty": rng.integers(0, 900, n_products).astype(float),
    })

    order_dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 350, n_orders), unit="D")
    qty = rng.integers(1, 7, n_orders)
    price = rng.choice(products["unit_price_sar"].to_numpy(), n_orders)
    discount = np.round(rng.choice([0, 0, 0, .05, .1, .15, .25], n_orders), 2)
    orders = pd.DataFrame({
        "order_id": [f"O{500000 + i}" for i in range(n_orders)],
        "customer_id": rng.choice(customers["customer_id"], n_orders),
        "product_id": rng.choice(products["product_id"], n_orders),
        "order_date": order_dates,
        "ship_date": order_dates + pd.to_timedelta(rng.integers(0, 7, n_orders), unit="D"),
        "channel": rng.choice(CHANNELS, n_orders, p=[.42, .28, .2, .1]),
        "status": rng.choice(STATUSES, n_orders, p=[.62, .18, .1, .06, .04]),
        "quantity": qty.astype(float),
        "unit_price_sar": np.round(price, 2),
        "discount_rate": discount,
    })
    orders["total_sar"] = np.round(orders["quantity"] * orders["unit_price_sar"] * (1 - orders["discount_rate"]), 2)

    customers = _inject_defects(customers, products, orders, rng)
    return {"customers": customers, "products": products, "orders": orders}


def _pick(rng, n, frac):
    return rng.choice(n, size=max(1, int(n * frac)), replace=False)


def _inject_defects(customers, products, orders, rng):
    """Inject counted, realistic defects in place."""
    n, p, o = len(customers), len(products), len(orders)

    # Missing values
    customers.loc[_pick(rng, n, .03), "email"] = None
    customers.loc[_pick(rng, n, .02), "phone"] = None
    customers.loc[_pick(rng, n, .015), "city"] = None
    orders.loc[_pick(rng, o, .01), "total_sar"] = np.nan

    # Invalid formats and values
    idx = _pick(rng, n, .02)
    customers.loc[idx, "email"] = [f"not-an-email-{i}" for i in idx]
    idx = _pick(rng, n, .015)
    customers.loc[idx, "phone"] = [f"05{rng.integers(100000, 999999)}" for _ in idx]
    customers.loc[_pick(rng, n, .008), "age"] = rng.choice([-5, 0, 150, 999], max(1, int(n * .008)))
    customers.loc[_pick(rng, n, .01), "loyalty_tier"] = "Diamond"

    # Inconsistent city spellings
    for city, variants in CITY_VARIANTS.items():
        mask = customers["city"] == city
        take = customers.index[mask][: int(mask.sum() * .18)]
        customers.loc[take, "city"] = [variants[i % len(variants)] for i in range(len(take))]

    # Duplicate customer rows appended with same id
    dupes = customers.iloc[_pick(rng, n, .012)].copy()
    customers = pd.concat([customers, dupes], ignore_index=True)

    # Product defects
    idx = _pick(rng, p, .04)
    products.loc[idx, "unit_price_sar"] = -np.abs(products.loc[idx, "unit_price_sar"])
    idx = _pick(rng, p, .03)
    products.loc[idx, "stock_qty"] = -rng.integers(1, 60, len(idx))
    products.loc[_pick(rng, p, .025), "category"] = None

    # Order defects
    orders.loc[_pick(rng, o, .012), "quantity"] = 0
    orders.loc[_pick(rng, o, .008), "discount_rate"] = rng.choice([1.5, -0.2, 2.0], max(1, int(o * .008)))
    idx = _pick(rng, o, .015)
    orders.loc[idx, "ship_date"] = orders.loc[idx, "order_date"] - pd.to_timedelta(3, unit="D")
    idx = _pick(rng, o, .01)
    orders.loc[idx, "customer_id"] = [f"C9{9000 + i}" for i in range(len(idx))]  # broken reference
    idx = _pick(rng, o, .006)
    orders.loc[idx, "product_id"] = [f"P9{900 + i}" for i in range(len(idx))]
    idx = _pick(rng, o, .01)
    orders.loc[idx, "total_sar"] = np.round(orders.loc[idx, "total_sar"] * 1.37, 2)  # arithmetic mismatch
    idx = _pick(rng, o, .004)
    orders.loc[idx, "order_date"] = pd.Timestamp("2027-06-01")  # future date
    idx = _pick(rng, o, .005)
    orders.loc[idx, "total_sar"] = orders.loc[idx, "total_sar"] * 60  # extreme outliers
    idx = _pick(rng, o, .008)
    orders.loc[idx, "status"] = "COMPLETED "  # inconsistent casing and spacing
    return customers
