"""Offline safety and truthful-count tests for OSR production health reporting."""
from __future__ import annotations
import datetime as dt
import importlib.util
from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("osr_operations", BASE / "tools/report-live-operations.py")
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)


def records(revision=41, pages=29, link_good=78, link_total=78, path_count=31):
    return {
        "policy": "OSR configuration policy: PASS; checked files 8; findings 0\n",
        "exposure": "Public source exposure audit: PASS; 118 inspected files; 0 possible exposures\n",
        "revision": (f"PASS {revision} deployed public HTML, search/detail JS and interior CSS assets byte-identical to checked-out revision\n"),
        "public": (f"PASS live public domain smoke: {pages} public pages, SEO, image, 404, RE:CARE\n"),
        "links": (f"PASS deployed internal links and assets {link_good}/{link_total} across {path_count} public pages\n"),
    }


def verified(logs, **kwargs):
    return monitor.evaluate(logs, outcomes={name: "success" for name in monitor.CHECKS}, **kwargs)


class Tests(unittest.TestCase):
    def test_three_independent_checks_pass(self):
        result = verified(records(), revision="ab0123")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["checks"]["revision"]["count"], 41)
        self.assertEqual(result["checks"]["links"]["count"], 78)

    def test_missing_policy_evidence_is_failure(self):
        report = verified({**records(), "policy": ""})
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"]["policy"]["status"], "FAIL")

    def test_missing_exposure_is_failure(self):
        report = verified({**records(), "exposure": ""})
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"]["exposure"]["status"], "FAIL")

    def test_missing_revision_is_not_a_pass(self):
        report = verified({**records(), "revision": ""})
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"]["revision"]["status"], "FAIL")

    def test_public_failure_is_not_masked(self):
        report = verified({**records(), "public": "HTTP 404"})
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"]["public"]["status"], "FAIL")

    def test_partial_links_are_rejected(self):
        report = verified(records(link_good=77))
        self.assertEqual(report["status"], "FAIL")

    def test_unexpected_lower_asset_coverage_rejected(self):
        report = verified(records(revision=36))
        self.assertEqual(report["status"], "FAIL")

    def test_malformed_counts_fail(self):
        report = verified(records(link_good=0, link_total=0))
        self.assertEqual(report["status"], "FAIL")

    def test_stable_kst_timestamp_and_honest_label(self):
        timestamp = dt.datetime(2026, 12, 6, 0, 0, tzinfo=dt.timezone.utc)
        report = verified(records(), now=timestamp, revision="ab0123")
        self.assertEqual(report["checked_kst"], "2026-12-06T09:00:00+09:00")
        summary = monitor.markdown(report)
        self.assertIn("CrUX", summary)
        self.assertIn("실제 이용자", summary)

    def test_fail_closed_when_github_step_status_missing(self):
        result = monitor.evaluate(records())
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(set(result["checks"]), set(monitor.CHECKS))
        self.assertTrue(all(row["step_outcome"] == "missing" for row in result["checks"].values()))

    def test_log_pass_does_not_override_failed_github_step(self):
        statuses = {name: "success" for name in monitor.CHECKS}
        statuses["revision"] = "failure"
        result = monitor.evaluate(records(), outcomes=statuses)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["checks"]["revision"]["status"], "FAIL")
        self.assertIn("GitHub step not successful", result["checks"]["revision"]["detail"])

    def test_skipped_step_does_not_become_pass(self):
        statuses = {name: "success" for name in monitor.CHECKS}
        statuses["links"] = "skipped"
        report = monitor.evaluate(records(), outcomes=statuses)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checks"]["links"]["step_outcome"], "skipped")

    def test_cancelled_step_cannot_pass(self):
        statuses = {name: "success" for name in monitor.CHECKS}
        statuses["policy"] = "cancelled"
        self.assertEqual(monitor.evaluate(records(), outcomes=statuses)["status"], "FAIL")

    def test_unknown_outcome_cannot_pass_even_with_good_logs(self):
        statuses = {name: "success" for name in monitor.CHECKS}
        statuses["exposure"] = "unknown"
        report = monitor.evaluate(records(), outcomes=statuses)
        self.assertEqual(report["checks"]["exposure"]["status"], "FAIL")
        self.assertIn("unknown", report["checks"]["exposure"]["detail"])

    def test_operator_markdown_shows_step_outcomes(self):
        report = verified(records(), revision="ab0123")
        summary = monitor.markdown(report)
        self.assertIn("GitHub 실행 결과", summary)
        self.assertIn("| success |", summary)

    def test_sensitive_material_in_logs_is_not_copied(self):
        data = records()
        data["links"] += "example-password-marker-and-access-token\n"
        summary = monitor.markdown(verified(data))
        self.assertNotIn("password-marker", summary)
        self.assertNotIn("access-token", summary)


if __name__ == "__main__":
    unittest.main()
