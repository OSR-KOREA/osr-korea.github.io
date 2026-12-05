"""Offline policy contracts using current checked-out approved public files."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("operation_policy", ROOT / "tools/qa-operation-policy.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.paths = [
            "cms/config.js", "CNAME", "robots.txt", "site-menu.json",
            "sitemap.xml", "contact/index.html", "privacy/index.html", "index.html",
        ]
        for name in self.paths:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)

    def mutate(self, file, old, new):
        path = self.root / file
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def scan(self):
        return gate.inspect(self.root)

    def test_current_operating_mode_approved_baseline(self):
        result = self.scan()
        self.assertEqual(result["status"], "PASS", result["findings"])
        self.assertEqual(len(result["checked_files"]), 8)

    def test_analytics_cannot_be_silently_enabled(self):
        self.mutate("cms/config.js", "analyticsEnabled:false", "analyticsEnabled:true")
        self.assertIn("analyticsEnabled", str(self.scan()["findings"]))

    def test_contact_cannot_be_silently_enabled(self):
        self.mutate("cms/config.js", "contactEnabled:false", "contactEnabled:true")
        self.assertIn("contactEnabled", str(self.scan()["findings"]))

    def test_mfa_cannot_be_silently_enforced(self):
        self.mutate("cms/config.js", "mfaEnabled:false", "mfaEnabled:true")
        self.assertIn("mfaEnabled", str(self.scan()["findings"]))

    def test_mfa_enrollment_policy_is_separately_guarded(self):
        self.mutate("cms/config.js", "mfaEnrollmentRequired:false", "mfaEnrollmentRequired:true")
        self.assertIn("mfaEnrollmentRequired", str(self.scan()["findings"]))

    def test_turnstile_activation_needs_approval(self):
        self.mutate("cms/config.js", "turnstileSiteKey:''", "turnstileSiteKey:'fake-public-test-site-key'")
        self.assertIn("turnstileSiteKey", str(self.scan()["findings"]))

    def test_contact_form_must_remain_hidden(self):
        self.mutate("contact/index.html", 'method="post" hidden', 'method="post"')
        self.assertIn("unapproved visible", str(self.scan()["findings"]))

    def test_contact_fields_must_remain_disabled(self):
        self.mutate("contact/index.html", 'id="contact-fields" disabled', 'id="contact-fields"')
        self.assertIn("unapproved enabled", str(self.scan()["findings"]))

    def test_no_external_script_without_review(self):
        self.mutate("index.html", "</head>", '<script src="https://third-party.example/analytics.js"></script></head>')
        self.assertIn("unapproved external script", str(self.scan()["findings"]))

    def test_recare_separation_is_guarded(self):
        self.mutate("site-menu.json", "https://osr-korea.github.io/RECARE/", "https://different.example/recare/")
        self.assertIn("RE:CARE", str(self.scan()["findings"]))

    def test_official_domain_is_guarded(self):
        (self.root / "CNAME").write_text("other.example", encoding="utf-8")
        self.assertIn("CNAME", str(self.scan()["findings"]))

    def test_privacy_draft_cannot_be_silently_presented_as_approved(self):
        self.mutate("privacy/index.html", "운영 전 검토 초안", "승인된 공식 처리방침")
        self.assertIn("draft", str(self.scan()["findings"]))

    def test_sitemap_origin_is_guarded(self):
        self.mutate("sitemap.xml", "https://osr.co.kr/", "http://osr.co.kr/")
        self.assertIn("insecure", str(self.scan()["findings"]))

    def test_missing_file_fails_closed(self):
        (self.root / "cms/config.js").unlink()
        self.assertEqual(self.scan()["status"], "FAIL")

    def test_secret_content_does_not_appear_in_report(self):
        token = "sb_secret_" + "S" * 40
        self.mutate("cms/config.js", "sb_publishable_", token)
        report = self.scan()
        self.assertEqual(report["status"], "FAIL")
        self.assertNotIn(token, str(report))


if __name__ == "__main__":
    unittest.main()
