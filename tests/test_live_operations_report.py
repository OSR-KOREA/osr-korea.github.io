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


SHA = "ab0123" * 6 + "abcd"

def verified(logs, **kwargs):
    identity = dict(revision=SHA, checkout_revision=SHA, ref="refs/heads/main",
                    run_id="123456", run_attempt="1")
    identity.update(kwargs)
    return monitor.evaluate(logs, outcomes={name: "success" for name in monitor.CHECKS}, **identity)


class Tests(unittest.TestCase):
    def test_three_independent_checks_pass(self):
        result = verified(records(), revision=SHA)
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
        report = verified(records(), now=timestamp, revision=SHA)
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
        report = verified(records(), revision=SHA)
        summary = monitor.markdown(report)
        self.assertIn("GitHub 실행 결과", summary)
        self.assertIn("| success |", summary)

    def _invoke_cli(self, status_overrides=None, env_overrides=None):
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
            sha = subprocess.run(["git", "rev-parse", "--verify", "HEAD^{commit}"],
                                 cwd=BASE, capture_output=True, text=True, check=True).stdout.strip()
            env = {**os.environ, "GITHUB_SHA": sha, "GITHUB_REF": "refs/heads/main",
                   "GITHUB_RUN_ID": "123456", "GITHUB_RUN_ATTEMPT": "1", **(env_overrides or {})}
            process = subprocess.run(argv, capture_output=True, text=True, check=False, env=env)
            return process.returncode, json.loads(result_json.read_text(encoding="utf-8")), result_md.read_text(encoding="utf-8")

    def test_cli_pass_with_five_real_success_statuses(self):
        code, report, summary = self._invoke_cli()
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["schema_version"], 3)
        self.assertIn("GitHub 실행 결과", summary)

    def test_cli_fails_despite_success_logs_when_one_step_failed(self):
        code, report, summary = self._invoke_cli({"revision": "failure"})
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("failure", summary)

    def test_exact_main_identity_is_required(self):
        report = verified(records())
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["source_revision"], SHA)
        self.assertEqual(report["evidence_identity"]["checkout_revision"], SHA)
        self.assertEqual(report["evidence_identity"]["run_id"], "123456")
        self.assertEqual(report["evidence_identity"]["status"], "PASS")

    def test_short_overlong_or_missing_revision_is_not_a_pass(self):
        for sha in ("", SHA[:7], SHA + "a", "z" * 40):
            with self.subTest(sha=sha):
                report = verified(records(), revision=sha)
                self.assertEqual(report["status"], "FAIL")
                self.assertIsNone(report["source_revision"])

    def test_checkout_mismatch_cannot_pass(self):
        report = verified(records(), checkout_revision="a" * 40)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["evidence_identity"]["status"], "FAIL")

    def test_nonmain_or_missing_run_metadata_cannot_pass(self):
        for fields in ({"ref": "refs/heads/feature"}, {"run_id": ""},
                       {"run_attempt": "0"}, {"run_id": "not-an-id"}):
            with self.subTest(fields=fields):
                self.assertEqual(verified(records(), **fields)["status"], "FAIL")

    def test_cli_checks_actual_checkout_and_main_ref(self):
        for overrides in ({"GITHUB_SHA": "0" * 40}, {"GITHUB_REF": "refs/heads/test"}):
            with self.subTest(overrides=overrides):
                code, report, _ = self._invoke_cli(env_overrides=overrides)
                self.assertEqual(code, 1)
                self.assertEqual(report["evidence_identity"]["status"], "FAIL")

    def test_sensitive_material_in_logs_is_not_copied(self):
        data = records()
        data["links"] += "example-password-marker-and-access-token\n"
        summary = monitor.markdown(verified(data))
        self.assertNotIn("password-marker", summary)
        self.assertNotIn("access-token", summary)


if __name__ == "__main__":
    unittest.main()
