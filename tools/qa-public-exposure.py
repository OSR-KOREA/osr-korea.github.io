#!/usr/bin/env python3
"""Fail closed on credible private credentials in OSR public Pages source files.

Only tests website-publishable files. Reports rule and file, NEVER a matched
secret. Publishable Supabase keys (sb_publishable_) are not private credentials.
"""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
EXTENSIONS = {".html", ".js", ".css", ".json", ".xml", ".txt", ".map", ".md", ".yml", ".yaml"}
SKIP_DIRS = {".git", "tools", "tests", "node_modules",
             ".lighthouseci", ".venv", "venv", "__pycache__"}
SKIP_FILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock"}
FORBIDDEN_FILES = {".env", ".env.local", ".env.production", ".env.development", ".npmrc"}
MAX_BYTES = 5_000_000
PATTERNS = {
    "private_pem_key": re.compile(rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    "supabase_private_key": re.compile(rb"\bsb_secret_[A-Za-z0-9_-]{12,}\b"),
    "github_personal_token": re.compile(rb"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b"),
    "github_fine_grained_token": re.compile(rb"\bgithub_pat_[A-Za-z0-9_]{35,}\b"),
    "aws_access_key": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "openai_private_key": re.compile(rb"\bsk-[A-Za-z0-9_-]{24,}\b"),
    "google_api_key": re.compile(rb"\bAIza[0-9A-Za-z_-]{35}\b"),
}
JWT = re.compile(rb"\beyJ[A-Za-z0-9_-]{20,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\b")


def secret_jwt(blob):
    for match in JWT.finditer(blob):
        middle = match.group().split(b".")[1]
        try:
            payload = json.loads(base64.urlsafe_b64decode(middle + b"=" * (-len(middle) % 4)))
        except (ValueError, UnicodeError):
            return True  # Unknown secret-bearing JWT in a public static resource.
        if not isinstance(payload, dict):
            return True
        # Only an explicitly anonymous project JWT may be public. User
        # authentication and service-role tokens must never ship in Pages.
        if payload.get("role") != "anon":
            return True
        if any(k in payload for k in ("service_role", "private_key", "refresh_token", "user_metadata")):
            return True
    return False


def inspect(root: Path):
    if not root.is_dir():
        raise ValueError("Website source directory not found")
    findings = []
    checked = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        rel = path.relative_to(root).as_posix()
        if path.name in FORBIDDEN_FILES:
            findings.append({"file": rel, "rule": "unpublished_environment_file"})
            continue
        if path.name in SKIP_FILES or path.suffix.lower() not in EXTENSIONS:
            continue
        if path.stat().st_size > MAX_BYTES:
            findings.append({"file": rel, "rule": "public_text_asset_exceeds_audit_size"})
            continue
        data = path.read_bytes()
        checked += 1
        for label, pattern in PATTERNS.items():
            if pattern.search(data):
                findings.append({"file": rel, "rule": label})
        if secret_jwt(data):
            findings.append({"file": rel, "rule": "private_or_unknown_jwt"})
    return {"status": "PASS" if not findings else "FAIL",
            "checked_files": checked, "issues": findings,
            "scope": "OSR website/public docs and CI YAML (excluding synthetic-test fixtures and Python audit code; RE:CARE is a separate repo)"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = inspect(args.root)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f'Public source exposure audit: {report["status"]}; {report["checked_files"]} inspected files; {len(report["issues"])} possible exposures')
    for row in report["issues"]:
        print("FLAG " + row["file"] + ": " + row["rule"] + " (value withheld)")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
