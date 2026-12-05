"""Offline contract tests: Lighthouse lab budget, completeness and variances."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

PATH = Path(__file__).resolve().parent.parent / "tools/qa-lighthouse-budget.py"
spec = importlib.util.spec_from_file_location("osr_lighthouse_budget", PATH)
budget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(budget)


def sample(path, lcp=1900, cls=0, performance=0.98):
    return {"finalUrl": "http://127.0.0.1:8765" + path,
            "categories": {
                "performance": {"score": performance},
                "accessibility": {"score": 1},
                "best-practices": {"score": 1},
                "seo": {"score": 1},
            },
            "audits": {
                "largest-contentful-paint": {"numericValue": lcp},
                "cumulative-layout-shift": {"numericValue": cls},
            }}


class Tests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def write(self, variations=None):
        variations = variations or {}
        idx = 0
        for path in budget.PATHS:
            for run in range(3):
                idx += 1
                overrides = variations.get((path, run), {})
                self.root.joinpath(f"lhr-{idx}.json").write_text(
                    json.dumps(sample(path, **overrides)), encoding="utf-8")

    def test_good_three_runs_all_pages(self):
        self.write()
        result = budget.inspect(self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(len(result["checks"]), 3)

    def test_single_outlier_not_false_fail(self):
        self.write({("/", 0): {"lcp": 4500}})
        result = budget.inspect(self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["checks"][0]["lcp_median_ms"], 1900)

    def test_three_run_median_regression_fails(self):
        self.write({("/", 0): {"lcp": 3500}, ("/", 1): {"lcp": 3000}})
        result = budget.inspect(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("LCP", result["failures"][0])

    def test_accessibility_deterioration_fails(self):
        self.write()
        p = self.root / "lhr-1.json"
        row = json.loads(p.read_text(encoding="utf-8"))
        row["categories"]["accessibility"]["score"] = 0.85
        p.write_text(json.dumps(row), encoding="utf-8")
        result = budget.inspect(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("accessibility", result["failures"][0])

    def test_missing_run_is_not_success(self):
        self.write()
        (self.root / "lhr-9.json").unlink()
        result = budget.inspect(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("expected 3", result["failures"][0])

    def test_missing_report_folder_fails_closed(self):
        with self.assertRaises(budget.BudgetError):
            budget.inspect(self.root / "missing")

    def test_unknown_origin_is_not_accepted(self):
        self.write()
        p = self.root / "lhr-1.json"
        row = json.loads(p.read_text(encoding="utf-8"))
        row["finalUrl"] = "https://not-osr.example/"
        p.write_text(json.dumps(row), encoding="utf-8")
        with self.assertRaises(budget.BudgetError):
            budget.inspect(self.root)


if __name__ == "__main__":
    unittest.main()
