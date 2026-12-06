"""Offline safety and truthful-count tests for OSR production health reporting."""
from __future__ import annotations
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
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

    def _invoke_cli(self, status_overrides=None, ci_context=None):
        status_overrides = status_overrides or {}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            argv = [sys.executable, str(BASE / "tools/report-live-operations.py")]
            for name, log in records().items():
                target = root / (name + ".log")
                target.write_text(log, encoding="utf-8")
                argv.extend(("--" + name, str(target), "--outcome-" + name,
                             status_overrides.get(name, "success")))
            result_json = root / "report.json"
            result_md = root / "report.md"
            argv.extend(("--json", str(result_json), "--md", str(result_md)))
            env = {k: v for k, v in os.environ.items() if not k.startswith('GITHUB_')}
            if ci_context is not None:
                env.update(ci_context)
            process = subprocess.run(argv, capture_output=True, text=True, check=False, env=env)
            return process.returncode, json.loads(result_json.read_text(encoding="utf-8")), result_md.read_text(encoding="utf-8")

    def test_cli_pass_with_five_real_success_statuses(self):
        code, report, summary = self._invoke_cli()
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["schema_version"], 2)
        self.assertIn("GitHub 실행 결과", summary)

    def test_cli_fails_despite_success_logs_when_one_step_failed(self):
        code, report, summary = self._invoke_cli({"revision": "failure"})
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("failure", summary)

    def test_ci_report_binds_exact_run_attempt(self):
        env = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "OSR-KOREA/osr-korea.github.io",
               "GITHUB_REF": "refs/heads/main", "GITHUB_EVENT_NAME": "push",
               "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "2"}
        code, report, summary = self._invoke_cli(ci_context=env)
        self.assertEqual(code, 0)
        self.assertEqual(report["schema_version"], 3)
        self.assertEqual(report["execution"]["run_id"], 42)
        self.assertEqual(report["execution"]["run_attempt"], 2)
        self.assertIn("42 / 2", summary)

    def test_ci_invalid_run_context_cannot_pass(self):
        good = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "OSR-KOREA/osr-korea.github.io",
                "GITHUB_REF": "refs/heads/main", "GITHUB_EVENT_NAME": "push",
                "GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "2"}
        for key, value in (("GITHUB_REF", "refs/heads/test"), ("GITHUB_RUN_ID", ""),
                           ("GITHUB_RUN_ATTEMPT", "0"), ("GITHUB_SHA", "short"),
                           ("GITHUB_EVENT_NAME", "pull_request"), ("GITHUB_REPOSITORY", "other/repo")):
            with self.subTest(key=key):
                code, report, _ = self._invoke_cli(ci_context={**good, key: value})
                self.assertEqual(code, 1)
                self.assertEqual(report["status"], "FAIL")
                self.assertIsNone(report["execution"])

    def test_sensitive_material_in_logs_is_not_copied(self):
        data = records()
        data["links"] += "example-password-marker-and-access-token\n"
        summary = monitor.markdown(verified(data))
        self.assertNotIn("password-marker", summary)
        self.assertNotIn("access-token", summary)


if __name__ == "__main__":
    unittest.main()
