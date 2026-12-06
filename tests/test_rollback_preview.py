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


# Recovery evidence checks share this suite so the existing rollback CI executes them.
class RecoveryEvidenceTests(unittest.TestCase):
    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "recovery_evidence", SCRIPT.parent / "check-recovery-evidence.py")
        self.validator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.validator)
        self.sha = "a" * 40
        self.run = {
            "id": 42, "repository": {"full_name": self.validator.REPOSITORY},
            "head_repository": {"full_name": self.validator.REPOSITORY},
            "path": self.validator.WORKFLOW, "head_branch": "main",
            "head_sha": self.sha, "event": "push", "status": "completed",
            "conclusion": "success", "run_attempt": 1,
            "run_started_at": "2026-12-06T00:00:00Z",
            "updated_at": "2026-12-06T00:05:00Z",
        }
        self.report = {
            "schema_version": 2, "site": self.validator.SITE,
            "source_revision": self.sha, "status": "PASS",
            "checked_utc": "2026-12-06T00:03:00+00:00",
            "checked_kst": "2026-12-06T09:03:00+09:00",
            "checks": {k: {"status": "PASS", "step_outcome": "success", "count": v}
                       for k, v in self.validator.MINIMUM.items()},
        }

    def check(self):
        return self.validator.assess(self.sha, 42, self.run, self.report)

    def test_evidence_matches_but_never_authorizes_recovery(self):
        result = self.check()
        self.assertEqual(result["status"], "CONSISTENT_INPUTS")
        for key in ("artifact_provenance_verified", "pages_deployment_verified",
                    "candidate_proven_healthy", "rollback_authorized"):
            self.assertIs(result[key], False)
        self.assertIs(result["manual_review_required"], True)

    def test_v3_execution_binding_matches_exact_attempt(self):
        self.report["schema_version"] = 3
        self.report["execution"] = {"repository": self.validator.REPOSITORY,
                                    "run_id": 42, "run_attempt": 1,
                                    "event": "push", "ref": "refs/heads/main"}
        self.assertEqual(self.check()["status"], "CONSISTENT_INPUTS")
        self.assertTrue(self.check()["execution_binding_matches"])
        self.assertFalse(self.check()["artifact_provenance_verified"])
        self.assertFalse(self.check()["rollback_authorized"])
        self.run["run_attempt"] = 2
        self.assertEqual(self.check()["status"], "UNVERIFIED")
        self.assertFalse(self.check()["execution_binding_matches"])

    def test_v3_missing_or_invalid_execution_context(self):
        self.report["schema_version"] = 3
        self.assertEqual(self.check()["status"], "UNVERIFIED")
        good = {"repository": self.validator.REPOSITORY,
                "run_id": 42, "run_attempt": 1,
                "event": "push", "ref": "refs/heads/main"}
        for key, value in (("run_id", 43), ("run_attempt", True),
                           ("repository", "other/repo"), ("event", "schedule"),
                           ("ref", "refs/heads/test")):
            with self.subTest(key=key):
                self.report["execution"] = {**good, key: value}
                self.assertEqual(self.check()["status"], "UNVERIFIED")

    def test_legacy_report_does_not_claim_execution_binding(self):
        self.assertEqual(self.check()["status"], "CONSISTENT_INPUTS")
        self.assertFalse(self.check()["execution_binding_matches"])

    def artifact_fixture(self, directory, members=None):
        import hashlib
        import zipfile
        path = Path(directory) / "artifact.zip"
        if members is None:
            members = [("osr-live-health.json", json.dumps(self.report)),
                       ("osr-live-health.md", "summary")]
        with zipfile.ZipFile(path, "w") as archive:
            for name, body in members:
                archive.writestr(name, body)
        raw = path.read_bytes()
        metadata = {"id": 99, "name": self.validator.ARTIFACT_NAME,
                    "expired": False, "size_in_bytes": len(raw),
                    "digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
                    "workflow_run": {"id": 42, "head_sha": self.sha, "head_branch": "main",
                                     "repository_id": self.validator.REPO_ID,
                                     "head_repository_id": self.validator.REPO_ID}}
        return path, metadata

    def test_archive_matches_digest_and_identity_without_extracting(self):
        with tempfile.TemporaryDirectory() as directory:
            path, metadata = self.artifact_fixture(directory)
            report = self.validator.read_archive(path, metadata, self.sha, 42)
            self.assertEqual(report, self.report)
            self.assertEqual(list(Path(directory).iterdir()), [path])
            self.assertFalse(self.check()["artifact_provenance_verified"])

    def test_archive_rejects_wrong_digest_size_or_missing_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path, metadata = self.artifact_fixture(directory)
            for key, value in (("digest", "sha256:" + "b" * 64),
                               ("size_in_bytes", 0), ("expired", True),
                               ("name", "another-artifact"), ("id", False)):
                with self.subTest(key=key):
                    with self.assertRaises(ValueError):
                        self.validator.read_archive(path, {**metadata, key: value}, self.sha, 42)
            with self.assertRaises(ValueError):
                self.validator.read_archive(path, metadata, "b" * 40, 42)
            with self.assertRaises(ValueError):
                self.validator.read_archive(path, metadata, self.sha, 43)

    def test_archive_rejects_unexpected_paths_and_duplicate_members(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("../osr-live-health.md", "other.txt", "/osr-live-health.md"):
                path, metadata = self.artifact_fixture(directory, [
                    ("osr-live-health.json", json.dumps(self.report)), (name, "bad")])
                with self.assertRaises(ValueError):
                    self.validator.read_archive(path, metadata, self.sha, 42)
            path, metadata = self.artifact_fixture(directory, [
                ("osr-live-health.json", json.dumps(self.report)),
                ("osr-live-health.md", "summary"), ("extra", "bad")])
            with self.assertRaises(ValueError):
                self.validator.read_archive(path, metadata, self.sha, 42)

    def test_archive_rejects_oversized_expanded_member(self):
        with tempfile.TemporaryDirectory() as directory:
            path, metadata = self.artifact_fixture(directory, [
                ("osr-live-health.json", json.dumps(self.report)),
                ("osr-live-health.md", "a" * (self.validator.MAX_BYTES + 1))])
            with self.assertRaises(ValueError):
                self.validator.read_archive(path, metadata, self.sha, 42)

    def test_archive_cli_reports_integrity_but_not_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            path, metadata = self.artifact_fixture(directory)
            run_file = Path(directory) / "run.json"
            run_file.write_text(json.dumps(self.run), encoding="utf-8")
            meta_file = Path(directory) / "artifact.json"
            meta_file.write_text(json.dumps(metadata), encoding="utf-8")
            cmd = [sys.executable, str(SCRIPT.parent / "check-recovery-evidence.py"),
                   "--candidate", self.sha, "--run-id", "42",
                   "--archive", str(path), "--artifact-json", str(meta_file),
                   "--run-json", str(run_file)]
            process = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            result = json.loads(process.stdout)
            self.assertTrue(result["archive_digest_and_identity_match"])
            self.assertFalse(result["artifact_provenance_verified"])
            self.assertFalse(result["rollback_authorized"])
            meta_file.write_text(json.dumps({**metadata, "expired": True}), encoding="utf-8")
            process = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(process.returncode, 1)
            self.assertFalse(json.loads(process.stdout)["archive_digest_and_identity_match"])

    def test_run_identity_mismatches(self):
        for key, value in (("id", 43), ("head_sha", "b" * 40),
                           ("head_branch", "test"), ("path", "other.yml"),
                           ("event", "pull_request"), ("run_attempt", 0),
                           ("repository", {"full_name": "other/repo"}),
                           ("head_repository", {"full_name": "other/repo"})):
            with self.subTest(key=key):
                original = self.run[key]
                self.run[key] = value
                self.assertEqual(self.check()["status"], "UNVERIFIED")
                self.run[key] = original

    def test_incomplete_or_failed_run_is_unverified(self):
        for conclusion in ("failure", "cancelled", "skipped", None):
            with self.subTest(conclusion=conclusion):
                self.run["conclusion"] = conclusion
                self.assertEqual(self.check()["status"], "UNVERIFIED")
        self.run["conclusion"] = "success"
        self.run["status"] = "in_progress"
        self.assertEqual(self.check()["status"], "UNVERIFIED")

    def test_report_identity_mismatch(self):
        for key, value in (("source_revision", "b" * 40), ("schema_version", 1),
                           ("site", "https://example.invalid/"), ("status", "FAIL"),
                           ("checked_kst", "2026-12-06T09:04:00+09:00")):
            with self.subTest(key=key):
                original = self.report[key]
                self.report[key] = value
                self.assertEqual(self.check()["status"], "UNVERIFIED")
                self.report[key] = original

    def test_report_outside_run_window_or_naive_timestamp(self):
        for utc, kst in (("2026-12-06T00:06:00Z", "2026-12-06T09:06:00+09:00"),
                         ("2026-12-06T00:03:00", "2026-12-06T09:03:00")):
            self.report.update(checked_utc=utc, checked_kst=kst)
            self.assertEqual(self.check()["status"], "UNVERIFIED")

    def test_all_five_step_outcomes_required(self):
        for key, row in self.report["checks"].items():
            with self.subTest(key=key):
                row["step_outcome"] = "skipped"
                self.assertEqual(self.check()["status"], "UNVERIFIED")
                row["step_outcome"] = "success"
        self.report["checks"].pop("links")
        self.assertEqual(self.check()["status"], "UNVERIFIED")

    def test_count_cannot_be_boolean_or_below_minimum(self):
        for count in (True, 40, "41"):
            self.report["checks"]["revision"]["count"] = count
            self.assertEqual(self.check()["status"], "UNVERIFIED")

    def test_cli_offline_and_missing_evidence(self):
        import tempfile
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as directory:
            root = SCRIPT.parent / "check-recovery-evidence.py"
            run_path = Path(directory) / "run.json"
            report_path = Path(directory) / "report.json"
            run_path.write_text(json.dumps(self.run), encoding="utf-8")
            report_path.write_text(json.dumps(self.report), encoding="utf-8")
            command = [sys.executable, str(root), "--candidate", self.sha,
                       "--run-id", "42", "--run-json", str(run_path),
                       "--report", str(report_path)]
            success = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(success.returncode, 0, success.stderr)
            result = json.loads(success.stdout)
            self.assertEqual(result["metadata_source"], "offline_untrusted_export")
            self.assertFalse(result["rollback_authorized"])
            report_path.unlink()
            rejected = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(rejected.returncode, 1)
            self.assertEqual(json.loads(rejected.stdout)["status"], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
