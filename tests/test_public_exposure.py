"""Synthetic-source contract tests for the OSR public credential exposure gate."""
import base64
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

PATH = Path(__file__).resolve().parent.parent / "tools/qa-public-exposure.py"
spec = importlib.util.spec_from_file_location("exposure_gate", PATH)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def jwt(role):
    def enc(payload):
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return enc({"alg": "HS256", "typ": "JWT"}) + "." + enc({"role": role, "exp": 1999999999}) + "." + "A" * 48


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, file, content):
        path = self.root / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def scan(self):
        return gate.inspect(self.root)

    def test_normal_site_and_publishable_supabase_key_allowed(self):
        self.write("index.html", "<title>OSR</title>")
        self.write("cms/config.js", 'const key = "sb_publishable_s0mething-public-only";')
        result = self.scan()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["checked_files"], 2)

    def test_private_supabase_key_detected_without_echoing_bytes(self):
        secret = "sb_secret_" + "Q" * 24
        self.write("cms/config.js", secret)
        report = self.scan()
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["issues"][0]["rule"], "supabase_private_key")
        self.assertNotIn(secret, str(report))

    def test_embedded_private_pem_detected(self):
        self.write("index.html", "<p>-----BEGIN PRIVATE KEY-----</p>")
        self.assertIn("private_pem_key", [x["rule"] for x in self.scan()["issues"]])

    def test_dot_env_is_blocked(self):
        self.write(".env.production", "PASSWORD=some-value")
        report = self.scan()
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["issues"][0]["rule"], "unpublished_environment_file")

    def test_jwt_service_role_is_blocked(self):
        self.write("cms/api.js", 'const role = "' + jwt("service_role") + '"')
        self.assertIn("private_or_unknown_jwt", [x["rule"] for x in self.scan()["issues"]])

    def test_jwt_authenticated_is_blocked(self):
        self.write("cms/api.js", 'const token = "' + jwt("authenticated") + '"')
        self.assertIn("private_or_unknown_jwt", [x["rule"] for x in self.scan()["issues"]])

    def test_anon_public_token_can_be_used(self):
        self.write("cms/api.js", 'const anon = "' + jwt("anon") + '"')
        self.assertEqual(self.scan()["status"], "PASS")

    def test_public_docs_are_scanned_for_leaked_keys(self):
        self.write("docs/operating-guide.md", "sb_secret_" + "Q" * 30)
        self.write("index.html", "OSR homepage")
        report = self.scan()
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["checked_files"], 2)

    def test_workflow_yaml_is_scanned(self):
        self.write(".github/workflows/ci.yml", "secret: ghp_" + "Q" * 36)
        report = self.scan()
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["issues"][0]["rule"], "github_personal_token")


    def test_unknown_jwt_is_blocked(self):
        self.write("portal/post.js", 'const auth = "' + jwt("custom") + '"')
        self.assertEqual(self.scan()["status"], "FAIL")

    def test_big_public_script_not_silently_skipped(self):
        self.write("site.js", "0" * (gate.MAX_BYTES + 1))
        report = self.scan()
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["issues"][0]["rule"], "public_text_asset_exceeds_audit_size")


if __name__ == "__main__":
    unittest.main()
