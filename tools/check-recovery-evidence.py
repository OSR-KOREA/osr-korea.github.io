#!/usr/bin/env python3
"""Read-only OSR recovery evidence cross-check; never approves a rollback."""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

REPOSITORY = "OSR-KOREA/osr-korea.github.io"
WORKFLOW = ".github/workflows/osr-live-public.yml"
SITE = "https://osr.co.kr/"
MINIMUM = {"policy": 8, "exposure": 25, "revision": 41, "public": 25, "links": 65}
EVENTS = {"push", "schedule", "workflow_dispatch"}
SHA = re.compile(r"[0-9a-f]{40}\Z")
MAX_BYTES = 1024 * 1024


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp missing")
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp timezone missing")
    return parsed


def assess(candidate, run_id, run, report):
    issues = []
    def require(ok, label):
        if not ok:
            issues.append(label)
    require(isinstance(candidate, str) and bool(SHA.fullmatch(candidate)), "invalid candidate SHA")
    require(type(run_id) is int and run_id > 0, "invalid run ID")
    if not isinstance(run, dict) or not isinstance(report, dict):
        issues.append("invalid evidence objects")
        run, report = {}, {}
    require(type(run.get("id")) is int and run.get("id") == run_id, "run ID mismatch")
    for field in ("repository", "head_repository"):
        repo = run.get(field)
        require(isinstance(repo, dict) and repo.get("full_name") == REPOSITORY, field + " mismatch")
    require(run.get("path") == WORKFLOW, "workflow mismatch")
    require(run.get("head_branch") == "main", "not main")
    require(run.get("head_sha") == candidate, "run SHA mismatch")
    require(isinstance(run.get("event"), str) and run["event"] in EVENTS, "unapproved event")
    require(run.get("status") == "completed" and run.get("conclusion") == "success", "run not successful")
    require(type(run.get("run_attempt")) is int and run["run_attempt"] > 0, "attempt missing")
    schema = report.get("schema_version")
    require(type(schema) is int and schema in (2, 3), "report schema mismatch")
    execution = report.get("execution")
    binding_matches = (type(schema) is int and schema == 3 and isinstance(execution, dict)
                       and execution.get("repository") == REPOSITORY
                       and type(execution.get("run_id")) is int and execution["run_id"] == run_id
                       and type(execution.get("run_attempt")) is int
                       and execution["run_attempt"] == run.get("run_attempt")
                       and execution.get("event") == run.get("event")
                       and execution.get("ref") == "refs/heads/main")
    if schema == 3:
        require(binding_matches, "report run or attempt binding mismatch")
    require(report.get("site") == SITE, "site mismatch")
    require(report.get("source_revision") == candidate, "report SHA mismatch")
    require(report.get("status") == "PASS", "report not PASS")
    try:
        checked = timestamp(report.get("checked_utc"))
        require(timestamp(report.get("checked_kst")) == checked, "report time mismatch")
        require(timestamp(run.get("run_started_at")) <= checked <= timestamp(run.get("updated_at")), "report outside run time")
    except (ValueError, TypeError, OverflowError):
        issues.append("invalid evidence time")
    checks = report.get("checks")
    require(isinstance(checks, dict) and set(checks) == set(MINIMUM), "check set mismatch")
    for key, minimum in MINIMUM.items():
        row = checks.get(key) if isinstance(checks, dict) else None
        require(isinstance(row, dict) and row.get("status") == "PASS"
                and row.get("step_outcome") == "success"
                and type(row.get("count")) is int and row["count"] >= minimum,
                key + " check insufficient")
    return {
        "status": "CONSISTENT_INPUTS" if not issues else "UNVERIFIED",
        "candidate_sha": candidate if isinstance(candidate, str) and SHA.fullmatch(candidate) else None,
        "run_id": run_id if type(run_id) is int and run_id > 0 else None,
        "issues": issues,
        "execution_binding_matches": bool(binding_matches and not issues),
        "artifact_provenance_verified": False,
        "pages_deployment_verified": False,
        "candidate_proven_healthy": False,
        "rollback_authorized": False,
        "manual_review_required": True,
    }


def read_json(path):
    with path.open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversized input")
    return json.loads(raw)


def fetch_run(run_id):
    if type(run_id) is not int or run_id <= 0:
        raise ValueError("invalid run ID")
    url = "https://api.github.com/repos/" + REPOSITORY + "/actions/runs/" + str(run_id)
    request = Request(url, headers={"Accept": "application/vnd.github+json",
                                    "User-Agent": "OSR-read-only-evidence-check"})
    with urlopen(request, timeout=15) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversized response")
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--run-id", required=True, type=int)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--run-json", type=Path, help="Optional offline run metadata export; not authenticated evidence")
    args = parser.parse_args()
    try:
        if not SHA.fullmatch(args.candidate) or args.run_id <= 0:
            raise ValueError("invalid input")
        run = read_json(args.run_json) if args.run_json else fetch_run(args.run_id)
        report = read_json(args.report)
        result = assess(args.candidate, args.run_id, run, report)
    except (OSError, ValueError, TypeError, OverflowError):
        result = assess(args.candidate, args.run_id, {}, {})
        result["issues"] = ["evidence unavailable or invalid"]
    result["metadata_source"] = "offline_untrusted_export" if args.run_json else "public_github_api"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "CONSISTENT_INPUTS" else 1


if __name__ == "__main__":
    sys.exit(main())
