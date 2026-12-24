"""Tests. Developer: Abdalmahmoud Adil Alnoor Suliman."""
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.engine import DEFAULT_RULES, dimension_scores, grade, overall_score, run_all, run_rule
from src.generator import generate
from src.pipeline import evaluate
from src.profiler import profile_all, profile_frame
from src.remediation import remediate


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = generate()

    def test_shapes(self):
        self.assertEqual(len(self.data["customers"]), 3036)
        self.assertEqual(len(self.data["products"]), 120)
        self.assertEqual(len(self.data["orders"]), 8000)

    def test_deterministic(self):
        again = generate()
        pd.testing.assert_frame_equal(self.data["orders"], again["orders"])

    def test_defects_present(self):
        self.assertGreater(self.data["customers"]["email"].isna().sum(), 0)
        self.assertGreater(self.data["customers"].duplicated("customer_id").sum(), 0)
        self.assertGreater((self.data["products"]["unit_price_sar"] < 0).sum(), 0)


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = generate()
        cls.results = run_all(DEFAULT_RULES, cls.data)
        cls.by_name = {r.name: r for r in cls.results}

    def test_all_rules_run(self):
        self.assertEqual(len(self.results), 23)

    def test_pass_rate_math(self):
        for r in self.results:
            self.assertEqual(r.passed + r.failed, r.total)
            self.assertGreaterEqual(r.pass_rate, 0)
            self.assertLessEqual(r.pass_rate, 100)

    def test_known_defects_detected(self):
        self.assertGreater(self.by_name["Customer email present"].failed, 0)
        self.assertGreater(self.by_name["Customer id unique"].failed, 0)
        self.assertGreater(self.by_name["Order customer exists"].failed, 0)
        self.assertGreater(self.by_name["Order total arithmetic"].failed, 0)
        self.assertGreater(self.by_name["City spelling standard"].failed, 0)

    def test_clean_frame_passes(self):
        clean = {"customers": pd.DataFrame({
            "customer_id": ["C1"], "email": ["a@example.com"], "phone": ["+966512345678"],
            "city": ["Riyadh"], "age": [30.0], "loyalty_tier": ["Gold"]}),
            "products": self.data["products"], "orders": self.data["orders"]}
        rules = [r for r in DEFAULT_RULES if r["dataset"] == "customers"]
        for result in run_all(rules, clean):
            self.assertEqual(result.failed, 0, result.name)

    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            run_rule({"name": "x", "dataset": "customers", "type": "nope",
                      "dimension": "Validity"}, self.data)

    def test_scores_in_range(self):
        scores = dimension_scores(self.results)
        self.assertEqual(set(scores), {"Completeness", "Uniqueness", "Validity",
                                       "Consistency", "Integrity", "Timeliness"})
        self.assertTrue(all(0 <= v <= 100 for v in scores.values()))
        self.assertTrue(0 <= overall_score(self.results) <= 100)

    def test_grade_bands(self):
        self.assertEqual(grade(99), "Excellent")
        self.assertEqual(grade(98), "Good")
        self.assertEqual(grade(95), "Fair")
        self.assertEqual(grade(91), "Poor")
        self.assertEqual(grade(50), "Critical")

    def test_examples_capped(self):
        for r in self.results:
            self.assertLessEqual(len(r.examples), 5)

    def test_rules_json_roundtrip(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "rules.json"
        rules = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(rules), len(DEFAULT_RULES))


class ProfilerTests(unittest.TestCase):
    def test_profile_columns(self):
        data = generate()
        profiles = profile_all(data)
        self.assertEqual(len(profiles["customers"]), len(data["customers"].columns))

    def test_profile_missing(self):
        frame = pd.DataFrame({"a": [1, None, 3], "b": ["x", "x", "y"]})
        rows = {r["column"]: r for r in profile_frame(frame)}
        self.assertEqual(rows["a"]["missing"], 1)
        self.assertEqual(rows["b"]["top_value"], "x")


class RemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = generate()
        cls.cleaned, cls.audit = remediate(cls.data)

    def test_score_improves(self):
        before = evaluate(self.data)["score"]
        after = evaluate({k: self.cleaned[k] for k in ("customers", "products", "orders")})["score"]
        self.assertGreater(after, before)

    def test_no_duplicate_customers(self):
        self.assertEqual(self.cleaned["customers"].duplicated("customer_id").sum(), 0)

    def test_cities_canonical(self):
        allowed = {"Riyadh", "Jeddah", "Dammam", "Makkah", "Madinah", "Khobar", "Abha", "Tabuk"}
        present = set(self.cleaned["customers"]["city"].dropna())
        self.assertTrue(present.issubset(allowed))

    def test_totals_recomputed(self):
        orders = self.cleaned["orders"]
        expected = (orders["quantity"] * orders["unit_price_sar"]
                    * (1 - orders["discount_rate"])).round(2)
        self.assertTrue(((orders["total_sar"] - expected).abs() <= 0.05).all())

    def test_references_valid_after_quarantine(self):
        orders = self.cleaned["orders"]
        self.assertTrue(orders["customer_id"].isin(
            set(self.cleaned["customers"]["customer_id"])).all())
        self.assertGreater(len(self.cleaned["quarantine_orders"]), 0)

    def test_audit_trail(self):
        self.assertGreater(len(self.audit), 8)
        self.assertTrue(all(a["rows"] > 0 for a in self.audit))

    def test_original_untouched(self):
        self.assertGreater(self.data["customers"].duplicated("customer_id").sum(), 0)


if __name__ == "__main__":
    unittest.main()
