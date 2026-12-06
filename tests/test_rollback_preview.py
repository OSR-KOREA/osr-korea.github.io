"""Deterministic isolated-Git tests for read-only OSR rollback preview."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools/preview-rollback.py"
spec = importlib.util.spec_from_file_location("osr_rollback_preview", SCRIPT)
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


class RollbackPreviewTests(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def write(self, name, data):
        target = self.repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(data, encoding="utf-8")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "site"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "OSR Fixture")
        self.write("README.md", "first\n")
        self.write("index.html", "original\n")
        self.write("cms/config.js", "analyticsEnabled:false\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "first")
        self.base = self.git("rev-parse", "HEAD")
        self.write("README.md", "revised\n")
        self.write("cms/config.js", "analyticsEnabled:false\n/* newer */\n")
        (self.repo / "index.html").unlink()
        self.write("assets/photo.webp", "synthetic binary substitute")
        self.write(".github/workflows/sample.yml", "name: example\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "second")
        self.head = self.git("rev-parse", "HEAD")

    def test_preview_finds_all_statuses_and_risk_areas(self):
        report = preview.collect(self.repo, self.base, self.head)
        self.assertEqual(report["status"], "REVIEW_REQUIRED")
        self.assertEqual(report["changes_count"], 5)
        self.assertEqual(report["areas"], {
            "public_site": 2, "governance": 2, "documentation": 1, "other": 0})
        self.assertEqual(report["extra_review_count"], 2)
        self.assertEqual({x["change"] for x in report["changes"]}, {"A", "M", "D"})
        self.assertFalse(report["candidate_proven_healthy"])
        self.assertTrue(report["approval_required"])

    def test_forward_and_rollback_directions_are_distinct(self):
        report = preview.collect(self.repo, self.base, self.head)
        self.assertEqual(report["schema_version"], 2)
        self.assertEqual(report["comparison_direction"], "candidate_to_current")
        self.assertEqual(report["rollback_direction"], "current_to_candidate")
        paths = {x["path"]: (x["change"], x["rollback_change"])
                 for x in report["changes"]}
        self.assertEqual(paths["index.html"], ("D", "A"))
        self.assertEqual(paths["assets/photo.webp"], ("A", "D"))
        self.assertEqual(paths["cms/config.js"], ("M", "M"))
        self.assertEqual(preview.REVERSE_CHANGE["T"], "T")
        rendered = preview.markdown(report)
        self.assertIn("후보→현재", rendered)
        self.assertIn("현재→후보", rendered)
        self.assertIn("| D | A | index.html |", rendered)
        self.assertIn("| A | D | assets/photo.webp |", rendered)

    def test_cli_refuses_existing_json_without_touching_it(self):
        out = Path(self.tmp.name) / "existing"
        out.mkdir()
        existing = out / "preview.json"
        existing.write_text("preserve me", encoding="utf-8")
        process, _, path_md = self.run_cli(out=out)
        self.assertEqual(process.returncode, 2)
        self.assertIn("overwrite refused", process.stderr)
        self.assertEqual(existing.read_text(encoding="utf-8"), "preserve me")
        self.assertFalse(path_md.exists())

    def test_cli_refuses_existing_markdown_before_creating_json(self):
        out = Path(self.tmp.name) / "existing"
        out.mkdir()
        existing = out / "preview.md"
        existing.write_text("preserve me", encoding="utf-8")
        process, path_json, _ = self.run_cli(out=out)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(existing.read_text(encoding="utf-8"), "preserve me")
        self.assertFalse(path_json.exists())

    def test_same_candidate_and_current_has_no_changes(self):
        report = preview.collect(self.repo, self.head, self.head)
        self.assertEqual(report["status"], "NO_CHANGES")
        self.assertEqual(report["changes"], [])
        self.assertEqual(report["extra_review_count"], 0)

    def test_invalid_sha_is_not_passed_to_git(self):
        with self.assertRaisesRegex(preview.PreviewError, "40-character"):
            preview.collect(self.repo, "HEAD; echo unexpected", self.head)

    def test_unknown_candidate_commit_rejected(self):
        with self.assertRaises(preview.PreviewError):
            preview.collect(self.repo, "a" * 40, self.head)

    def test_wrong_checked_out_head_rejected(self):
        with self.assertRaisesRegex(preview.PreviewError, "must match"):
            preview.collect(self.repo, self.base, self.base)

    def test_nonancestor_candidate_rejected(self):
        self.git("checkout", "-q", "-b", "alternate", self.base)
        self.write("another.md", "unrelated branch\n")
        self.git("add", "another.md")
        self.git("commit", "-q", "-m", "alternate")
        alternate = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "main")
        with self.assertRaisesRegex(preview.PreviewError, "not an ancestor"):
            preview.collect(self.repo, alternate, self.head)

    def test_timestamp_is_seoul_local_and_requires_zone(self):
        stamp = dt.datetime(2026, 12, 6, 0, 0, tzinfo=dt.timezone.utc)
        report = preview.collect(self.repo, self.base, self.head, now=stamp)
        self.assertEqual(report["generated_kst"], "2026-12-06T09:00:00+09:00")
        with self.assertRaisesRegex(preview.PreviewError, "timezone"):
            preview.collect(self.repo, self.base, self.head,
                            now=dt.datetime(2026, 12, 6))

    def test_markdown_escapes_adversarial_path(self):
        escaped = preview.markdown_escape("a|b<svg>\r\n" + chr(96))
        self.assertIn(r"\|", escaped)
        self.assertIn("&lt;svg&gt;", escaped)
        self.assertNotIn("<svg>", escaped)
        self.assertNotIn("\n", escaped)

    def run_cli(self, candidate=None, current=None, out=None):
        destination = out if out is not None else Path(self.tmp.name) / "reports"
        report_json = destination / "preview.json"
        report_md = destination / "preview.md"
        p = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.repo),
             "--candidate", candidate or self.base,
             "--current", current or self.head,
             "--json", str(report_json), "--md", str(report_md)],
            capture_output=True, text=True, check=False)
        return p, report_json, report_md

    def test_cli_produces_report_and_does_not_change_repository(self):
        old_status = self.git("status", "--porcelain")
        process, path_json, path_md = self.run_cli()
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(self.git("status", "--porcelain"), old_status)
        result = json.loads(path_json.read_text(encoding="utf-8"))
        self.assertEqual(result["changes_count"], 5)
        self.assertIn("복구 영향 미리보기", path_md.read_text(encoding="utf-8"))

    def test_cli_refuses_to_write_reports_inside_checkout(self):
        process, path_json, _ = self.run_cli(out=self.repo / "reports")
        self.assertEqual(process.returncode, 2)
        self.assertFalse(path_json.exists())
        self.assertIn("outside the checkout", process.stderr)

    def test_cli_invalid_head_fails_closed_without_output(self):
        process, path_json, _ = self.run_cli(current=self.base)
        self.assertEqual(process.returncode, 2)
        self.assertFalse(path_json.exists())

    def test_preview_does_not_echo_file_contents(self):
        self.write("cms/config.js", "fictional_private_string_DO_NOT_ECHO\n")
        self.git("add", "cms/config.js")
        self.git("commit", "-q", "-m", "third")
        current = self.git("rev-parse", "HEAD")
        report = preview.collect(self.repo, self.base, current)
        self.assertNotIn("fictional_private_string_DO_NOT_ECHO",
                         json.dumps(report, ensure_ascii=False))

    def test_candidate_commit_ancestry_is_not_claimed_as_health_validation(self):
        result = preview.collect(self.repo, self.base, self.head)
        self.assertFalse(result["candidate_proven_healthy"])
        self.assertIn("별도로", preview.markdown(result))


if __name__ == "__main__":
    unittest.main()
