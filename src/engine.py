"""Declarative data quality rule engine.

Developer: Abdalmahmoud Adil Alnoor Suliman (عبدالمحمود عادل النور سليمان)

Rules are plain dictionaries, so they can live in JSON (see examples/rules.json)
and be reviewed by non programmers. Supported rule types:
not_null, unique, regex, range, allowed_values, referential,
date_order, arithmetic, not_future, outlier_iqr.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

DIMENSIONS = ["Completeness", "Uniqueness", "Validity", "Consistency", "Integrity", "Timeliness"]
DIMENSION_WEIGHTS = {"Completeness": .22, "Uniqueness": .16, "Validity": .24,
                     "Consistency": .16, "Integrity": .14, "Timeliness": .08}
SEVERITY_WEIGHT = {"critical": 3, "high": 2, "medium": 1, "low": 0.5}


@dataclass
class CheckResult:
    name: str
    dataset: str
    dimension: str
    severity: str
    total: int
    failed: int
    examples: list = field(default_factory=list)
    advice_en: str = ""
    advice_ar: str = ""

    @property
    def passed(self) -> int:
        return self.total - self.failed

    @property
    def pass_rate(self) -> float:
        return 100.0 * self.passed / self.total if self.total else 100.0

    def to_dict(self) -> dict:
        d = asdict(self)
        d["passed"] = self.passed
        d["pass_rate"] = round(self.pass_rate, 2)
        return d


def _examples(df: pd.DataFrame, mask: pd.Series, id_col: str | None, limit: int = 5) -> list:
    bad = df[mask]
    if id_col and id_col in df.columns:
        return [str(v) for v in bad[id_col].head(limit)]
    return [str(i) for i in bad.index[:limit]]


def run_rule(rule: dict, data: dict[str, pd.DataFrame], reference_date="2026-12-21") -> CheckResult:
    df = data[rule["dataset"]]
    kind = rule["type"]
    col = rule.get("column")
    id_col = rule.get("id_column")
    total = len(df)

    if kind == "not_null":
        mask = df[col].isna() | (df[col].astype(str).str.strip() == "") if df[col].dtype == object else df[col].isna()
    elif kind == "unique":
        mask = df.duplicated(subset=[col], keep=False) & df[col].notna()
    elif kind == "regex":
        pattern = re.compile(rule["pattern"])
        mask = df[col].notna() & ~df[col].astype(str).map(lambda v: bool(pattern.match(v)))
    elif kind == "range":
        values = pd.to_numeric(df[col], errors="coerce")
        mask = values.notna() & ((values < rule.get("min", -np.inf)) | (values > rule.get("max", np.inf)))
    elif kind == "allowed_values":
        mask = df[col].notna() & ~df[col].isin(rule["values"])
    elif kind == "referential":
        parent = data[rule["parent_dataset"]][rule["parent_column"]]
        mask = df[col].notna() & ~df[col].isin(set(parent.dropna()))
    elif kind == "date_order":
        mask = df[col].notna() & df[rule["other_column"]].notna() & (df[col] > df[rule["other_column"]])
    elif kind == "not_future":
        mask = df[col].notna() & (pd.to_datetime(df[col]) > pd.Timestamp(reference_date))
    elif kind == "arithmetic":
        expected = df[rule["quantity"]] * df[rule["price"]] * (1 - df[rule["discount"]])
        mask = df[col].notna() & expected.notna() & ((df[col] - expected).abs() > rule.get("tolerance", 0.05))
    elif kind == "outlier_iqr":
        values = pd.to_numeric(df[col], errors="coerce")
        q1, q3 = values.quantile(.25), values.quantile(.75)
        iqr = q3 - q1
        factor = rule.get("factor", 3.0)
        mask = values.notna() & ((values < q1 - factor * iqr) | (values > q3 + factor * iqr))
    else:
        raise ValueError(f"Unknown rule type: {kind}")

    mask = mask.fillna(False).astype(bool)
    return CheckResult(
        name=rule["name"], dataset=rule["dataset"], dimension=rule["dimension"],
        severity=rule.get("severity", "medium"), total=int(total), failed=int(mask.sum()),
        examples=_examples(df, mask, id_col),
        advice_en=rule.get("advice_en", ""), advice_ar=rule.get("advice_ar", ""),
    )


def run_all(rules: list[dict], data: dict[str, pd.DataFrame]) -> list[CheckResult]:
    return [run_rule(rule, data) for rule in rules]


def dimension_scores(results: list[CheckResult]) -> dict[str, float]:
    """Severity weighted pass rate per dimension, 0 to 100."""
    scores = {}
    for dim in DIMENSIONS:
        subset = [r for r in results if r.dimension == dim]
        if not subset:
            scores[dim] = 100.0
            continue
        weights = np.array([SEVERITY_WEIGHT[r.severity] for r in subset], dtype=float)
        rates = np.array([r.pass_rate for r in subset])
        scores[dim] = float(np.average(rates, weights=weights))
    return scores


def overall_score(results: list[CheckResult]) -> float:
    scores = dimension_scores(results)
    return float(sum(scores[d] * DIMENSION_WEIGHTS[d] for d in DIMENSIONS))


def grade(score: float) -> str:
    if score >= 99:
        return "Excellent"
    if score >= 97:
        return "Good"
    if score >= 94:
        return "Fair"
    if score >= 90:
        return "Poor"
    return "Critical"


DEFAULT_RULES: list[dict] = [
    {"name": "Customer email present", "dataset": "customers", "type": "not_null", "column": "email",
     "dimension": "Completeness", "severity": "high", "id_column": "customer_id",
     "advice_en": "Require email at signup and backfill from the CRM.",
     "advice_ar": "اجعل البريد إلزاميا عند التسجيل واستكمله من نظام العملاء."},
    {"name": "Customer phone present", "dataset": "customers", "type": "not_null", "column": "phone",
     "dimension": "Completeness", "severity": "medium", "id_column": "customer_id",
     "advice_en": "Collect phone with OTP verification.", "advice_ar": "اجمع الجوال مع التحقق برمز."},
    {"name": "Customer city present", "dataset": "customers", "type": "not_null", "column": "city",
     "dimension": "Completeness", "severity": "medium", "id_column": "customer_id",
     "advice_en": "Use a city dropdown instead of free text.", "advice_ar": "استخدم قائمة مدن بدل النص الحر."},
    {"name": "Order total present", "dataset": "orders", "type": "not_null", "column": "total_sar",
     "dimension": "Completeness", "severity": "critical", "id_column": "order_id",
     "advice_en": "Compute totals in the backend, never trust the client.",
     "advice_ar": "احسب الإجمالي في الخادم ولا تعتمد على العميل."},
    {"name": "Product category present", "dataset": "products", "type": "not_null", "column": "category",
     "dimension": "Completeness", "severity": "medium", "id_column": "product_id",
     "advice_en": "Make category mandatory in the catalog form.", "advice_ar": "اجعل الفئة إلزامية في نموذج المنتج."},
    {"name": "Customer id unique", "dataset": "customers", "type": "unique", "column": "customer_id",
     "dimension": "Uniqueness", "severity": "critical", "id_column": "customer_id",
     "advice_en": "Add a primary key constraint and dedupe on email and phone.",
     "advice_ar": "أضف قيد مفتاح أساسي وادمج المكرر بالبريد والجوال."},
    {"name": "Order id unique", "dataset": "orders", "type": "unique", "column": "order_id",
     "dimension": "Uniqueness", "severity": "critical", "id_column": "order_id",
     "advice_en": "Generate order ids from one sequence service.", "advice_ar": "ولد أرقام الطلبات من خدمة واحدة."},
    {"name": "Email format valid", "dataset": "customers", "type": "regex", "column": "email",
     "pattern": r"^[^@\s]+@[^@\s]+\.[^@\s]+$", "dimension": "Validity", "severity": "high",
     "id_column": "customer_id", "advice_en": "Validate email format at entry and confirm by message.",
     "advice_ar": "تحقق من صيغة البريد عند الإدخال وأكده برسالة."},
    {"name": "Saudi phone format valid", "dataset": "customers", "type": "regex", "column": "phone",
     "pattern": r"^\+9665\d{8}$", "dimension": "Validity", "severity": "high", "id_column": "customer_id",
     "advice_en": "Normalize phones to the +9665 format at entry.",
     "advice_ar": "وحد صيغة الجوال إلى +9665 عند الإدخال."},
    {"name": "Age in human range", "dataset": "customers", "type": "range", "column": "age",
     "min": 13, "max": 100, "dimension": "Validity", "severity": "medium", "id_column": "customer_id",
     "advice_en": "Store date of birth and derive age.", "advice_ar": "خزن تاريخ الميلاد واحسب العمر منه."},
    {"name": "Loyalty tier allowed", "dataset": "customers", "type": "allowed_values", "column": "loyalty_tier",
     "values": ["Bronze", "Silver", "Gold", "Platinum"], "dimension": "Validity", "severity": "low",
     "id_column": "customer_id", "advice_en": "Use an enum in the database.",
     "advice_ar": "استخدم قائمة قيم ثابتة في قاعدة البيانات."},
    {"name": "City spelling standard", "dataset": "customers", "type": "allowed_values", "column": "city",
     "values": ["Riyadh", "Jeddah", "Dammam", "Makkah", "Madinah", "Khobar", "Abha", "Tabuk"],
     "dimension": "Consistency", "severity": "medium", "id_column": "customer_id",
     "advice_en": "Map city variants to one canonical list.", "advice_ar": "اربط صيغ المدينة بقائمة موحدة."},
    {"name": "Product price positive", "dataset": "products", "type": "range", "column": "unit_price_sar",
     "min": 0.01, "max": 100000, "dimension": "Validity", "severity": "critical", "id_column": "product_id",
     "advice_en": "Add a check constraint for positive prices.", "advice_ar": "أضف قيدا يمنع الأسعار السالبة."},
    {"name": "Stock not negative", "dataset": "products", "type": "range", "column": "stock_qty",
     "min": 0, "max": 1000000, "dimension": "Validity", "severity": "high", "id_column": "product_id",
     "advice_en": "Block overselling in the inventory service.", "advice_ar": "امنع البيع فوق المخزون في خدمة المخزون."},
    {"name": "Quantity at least one", "dataset": "orders", "type": "range", "column": "quantity",
     "min": 1, "max": 1000, "dimension": "Validity", "severity": "high", "id_column": "order_id",
     "advice_en": "Reject zero quantity lines at checkout.", "advice_ar": "ارفض الكمية صفر عند الدفع."},
    {"name": "Discount between zero and one", "dataset": "orders", "type": "range", "column": "discount_rate",
     "min": 0, "max": 1, "dimension": "Validity", "severity": "critical", "id_column": "order_id",
     "advice_en": "Store discount as a rate with a database check.",
     "advice_ar": "خزن الخصم كنسبة مع قيد في قاعدة البيانات."},
    {"name": "Order status standard", "dataset": "orders", "type": "allowed_values", "column": "status",
     "values": ["completed", "shipped", "pending", "cancelled", "returned"],
     "dimension": "Consistency", "severity": "medium", "id_column": "order_id",
     "advice_en": "Use one status enum across services.", "advice_ar": "استخدم قائمة حالات واحدة في كل الخدمات."},
    {"name": "Ship date not before order date", "dataset": "orders", "type": "date_order",
     "column": "order_date", "other_column": "ship_date", "dimension": "Consistency",
     "severity": "high", "id_column": "order_id",
     "advice_en": "Validate date order in the shipping workflow.",
     "advice_ar": "تحقق من ترتيب التواريخ في سير الشحن."},
    {"name": "Order total arithmetic", "dataset": "orders", "type": "arithmetic", "column": "total_sar",
     "quantity": "quantity", "price": "unit_price_sar", "discount": "discount_rate", "tolerance": 0.05,
     "dimension": "Consistency", "severity": "critical", "id_column": "order_id",
     "advice_en": "Recompute totals server side and audit mismatches.",
     "advice_ar": "أعد حساب الإجمالي في الخادم وراجع الفروقات."},
    {"name": "Order customer exists", "dataset": "orders", "type": "referential", "column": "customer_id",
     "parent_dataset": "customers", "parent_column": "customer_id", "dimension": "Integrity",
     "severity": "critical", "id_column": "order_id",
     "advice_en": "Add a foreign key from orders to customers.",
     "advice_ar": "أضف مفتاحا خارجيا من الطلبات إلى العملاء."},
    {"name": "Order product exists", "dataset": "orders", "type": "referential", "column": "product_id",
     "parent_dataset": "products", "parent_column": "product_id", "dimension": "Integrity",
     "severity": "critical", "id_column": "order_id",
     "advice_en": "Add a foreign key from orders to products.",
     "advice_ar": "أضف مفتاحا خارجيا من الطلبات إلى المنتجات."},
    {"name": "Order date not in future", "dataset": "orders", "type": "not_future", "column": "order_date",
     "dimension": "Timeliness", "severity": "high", "id_column": "order_id",
     "advice_en": "Use server time for order timestamps.", "advice_ar": "استخدم وقت الخادم لطابع الطلب."},
    {"name": "Order total not extreme outlier", "dataset": "orders", "type": "outlier_iqr",
     "column": "total_sar", "factor": 6.0, "dimension": "Validity", "severity": "medium",
     "id_column": "order_id", "advice_en": "Flag extreme totals for manual review before settlement.",
     "advice_ar": "راجع الإجماليات المتطرفة يدويا قبل التسوية."},
]
