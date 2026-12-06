#!/usr/bin/env python3
"""OSR CI integrity contract: stop silent reduction of required PR safeguards.

Parses GitHub Actions YAML with an explicit YAML BaseLoader (so 'on' is not
coerced to bool), checks event/job/permission/step contracts. Does not replace
GitHub branch protection: a user able to modify this gate can also bypass it
until required status checks are enforced at repository level.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = {
    "osr-rollback-preview.yml": {
        "name": "OSR rollback impact preview",
        "job": "preview",
        "pr": False,
        "commands": [
            "python -m unittest discover -s tests -p 'test_rollback_preview.py' -v",
            "python -m unittest discover -s tests -p 'test_live_operations_report.py' -v",
            "python tools/preview-rollback.py",
        ],
        "step_names": [
            "Reject manual requests on branches other than main",
            "Preview reviewed candidate against checked-out main (never deploy)",
            "Smoke-test Git comparison using PR base (not a healthy-deployment claim)",
        ],
        "allowed_conditions": [
            "github.event_name == 'workflow_dispatch'",
            "github.event_name == 'pull_request'",
        ],
    },
    "osr-workflow-integrity.yml": {
        "name": "OSR workflow integrity",
        "job": "integrity",
        "pr": True,
        "commands": [
            "python tools/qa-workflow-integrity.py",
            "python -m unittest discover -s tests -p 'test_workflow_integrity.py' -v",
        ],
    },
    "osr-operation-policy.yml": {
        "name": "OSR operational governance",
        "job": "osr-policy-check",
        "pr": True,
        "commands": [
            "python tools/qa-operation-policy.py",
            "python -m unittest discover -s tests -p 'test_operation_policy.py' -v",
        ],
    },
    "osr-browser-qa.yml": {
        "name": "OSR browser QA",
        "job": "browser",
        "pr": True,
        "commands": [
            "python tools/qa-operation-policy.py",
            "python -m unittest discover -s tests -p 'test_operation_policy.py' -v",
            "python tools/qa-public-exposure.py",
            "python tools/qa-home-css.py",
            "python tools/qa-inner-css.py",
            "python tools/qa-release.py",
            "python tools/build-home-critical.py",
            "python tools/qa-home-critical-preview.py",
            "python tools/qa-browser.py",
            "python tools/qa-auth.py",
            "python tools/qa-search.py",
            "python tools/qa-public-journeys.py",
            "python tools/qa-public-content.py",
        ],
    },
    "osr-quality-baseline.yml": {
        "name": "OSR accessibility and performance baseline",
        "job": "audit",
        "pr": True,
        "commands": [
            "python3 tools/qa-lighthouse-budget.py",
        ],
        "step_names": [
            "Audit public sitemap with axe and Playwright",
            "Lighthouse CI baseline",
            "Gate significant Lighthouse laboratory regressions",
        ],
    },
    "osr-live-public.yml": {
        "name": "OSR live public deployment smoke",
        "job": "verify",
        "pr": False,
        "commands": [
            "python tools/qa-operation-policy.py",
            "python tools/qa-public-exposure.py",
            "python -u tools/qa-live-revision.py",
            "python -u tools/qa-live-public.py",
            "python -u tools/qa-live-links.py",
            "python tools/report-live-operations.py",
        ],
        "step_names": ["Issue operator-readable health verdict"],
    },
}

FORBIDDEN_EVENTS = {"pull_request_target", "workflow_run", "repository_dispatch"}
FORBIDDEN_KEYS = {"paths", "paths-ignore", "branches", "branches-ignore", "types"}


class UniqueLoader(yaml.BaseLoader):
    """Treat duplicate YAML keys as invalid rather than silently overriding."""


def unique_mapping(loader, node):
    # BaseLoader intentionally does not expand YAML merge mappings.
    result = {}
    for key, val in node.value:
        k = loader.construct_object(key, deep=True)
        if k in result:
            raise yaml.constructor.ConstructorError(None, None, f"Duplicate YAML key: {k}", node.start_mark)
        result[k] = loader.construct_object(val, deep=True)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def _commands(steps):
    """Only runnable lines count; not comments/echoed explanatory text."""
    found = []
    for step in steps:
        if not isinstance(step, dict):
            continue
        for line in step.get("run", "").splitlines():
            stripped = line.strip()
            if stripped.startswith(("python ", "python3 ")):
                found.append(stripped)
    return found


def inspect(root: Path):
    issues = []
    inspected = []
    for filename, expected in WORKFLOWS.items():
        path = root / ".github" / "workflows" / filename
        inspected.append(filename)
        if not path.is_file():
            issues.append(filename + ": workflow file missing")
            continue
        try:
            obj = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)
        except (yaml.YAMLError, UnicodeError, OSError) as exc:
            issues.append(filename + ": invalid or ambiguous workflow YAML (" + type(exc).__name__ + ")")
            continue
        if not isinstance(obj, dict):
            issues.append(filename + ": invalid YAML top-level mapping")
            continue
        prefix = filename + ": "
        if obj.get("name") != expected["name"]:
            issues.append(prefix + "workflow name changed")
        events = obj.get("on")
        if not isinstance(events, dict):
            issues.append(prefix + "GitHub trigger 'on' missing or invalid")
            continue
        for event in FORBIDDEN_EVENTS:
            if event in events:
                issues.append(prefix + "unreviewed privileged or indirect trigger " + event)
        if expected["pr"]:
            if "pull_request" not in events:
                issues.append(prefix + "required pull_request trigger removed")
            elif isinstance(events["pull_request"], dict) and (
                FORBIDDEN_KEYS.intersection(events["pull_request"])
            ):
                issues.append(prefix + "pull_request filtered; required check may never run")
            elif isinstance(events["pull_request"], list):
                issues.append(prefix + "pull_request trigger has unexpected list")
        else:
            if "schedule" not in events and "workflow_dispatch" not in events:
                issues.append(prefix + "scheduled or manual live inspection removed")
        push = events.get("push")
        if not isinstance(push, dict) or "main" not in push.get("branches", []):
            issues.append(prefix + "main push QA trigger removed")
        permissions = obj.get("permissions")
        if not isinstance(permissions, dict) or permissions.get("contents") != "read":
            issues.append(prefix + "contents permission must be read-only")
        elif any(key != "contents" or value != "read" for key, value in permissions.items()):
            issues.append(prefix + "unexpected workflow permission grant")
        jobs = obj.get("jobs")
        if not isinstance(jobs, dict) or not isinstance(jobs.get(expected["job"]), dict):
            issues.append(prefix + "required CI job " + expected["job"] + " missing")
            continue
        job = jobs[expected["job"]]
        if "if" in job:
            issues.append(prefix + "required CI job must not have skip condition")
        if job.get("continue-on-error") not in (None, "false"):
            issues.append(prefix + "required CI job must not ignore failures")
        if "permissions" in job and job["permissions"] not in ({"contents": "read"},):
            issues.append(prefix + "job permissions must not escalate")
        steps = job.get("steps")
        if not isinstance(steps, list):
            issues.append(prefix + "job steps missing")
            continue
        checkouts = [step for step in steps if isinstance(step, dict) and
                     str(step.get("uses", "")).startswith("actions/checkout@")]
        if len(checkouts) != 1 or checkouts[0].get("uses") != "actions/checkout@v6" or checkouts[0].get("with", {}).get("persist-credentials") != "false":
            issues.append(prefix + "checkout must use approved action and disable persisted credentials")
        got = _commands(steps)
        for cmd in expected["commands"]:
            candidates = [actual for actual in got if actual.startswith(cmd) and
                          (len(actual) == len(cmd) or actual[len(cmd)] in " \t\\|&;")]
            if not candidates:
                issues.append(prefix + "required check command missing: " + cmd)
            elif any(re.search(r"\|\||;\s*(?:true|:)(?=\s|$)", actual) for actual in candidates):
                issues.append(prefix + "mandatory check command may not ignore failure: " + cmd)
        names = {step.get("name") for step in steps if isinstance(step, dict)}
        for title in expected.get("step_names", []):
            if title not in names:
                issues.append(prefix + "required stage missing: " + title)
        for step in steps:
            if not isinstance(step, dict):
                continue
            label = str(step.get("name") or step.get("uses") or "unnamed")
            allowed_conditions = {"always()", "success()", *expected.get("allowed_conditions", [])}
            if "if" in step and step["if"] not in allowed_conditions:
                issues.append(prefix + "step has unreviewed conditional: " + label)
            if step.get("continue-on-error") not in (None, "false"):
                issues.append(prefix + "mandatory CI step must not ignore failure: " + label)
        if filename == "osr-rollback-preview.yml":
            required_paths = {"tools/preview-rollback.py", "tools/check-recovery-evidence.py",
                              "tools/report-live-operations.py", "tests/test_rollback_preview.py",
                              "tests/test_live_operations_report.py", ".github/workflows/osr-rollback-preview.yml"}
            for event_name in ("pull_request", "push"):
                trigger = events.get(event_name)
                paths = trigger.get("paths") if isinstance(trigger, dict) else None
                if (not isinstance(paths, list)
                        or any(not isinstance(item, str) or item.startswith("!") for item in paths)
                        or not required_paths.issubset(paths)
                        or any(key in trigger for key in ("paths-ignore", "branches-ignore", "types"))
                        or (event_name == "pull_request" and "branches" in trigger)):
                    issues.append(prefix + "recovery evidence trigger coverage missing: " + event_name)
            dispatcher = events.get("workflow_dispatch")
            inputs = dispatcher.get("inputs", {}) if isinstance(dispatcher, dict) else {}
            candidate_input = inputs.get("candidate_sha", {}) if isinstance(inputs, dict) else {}
            if (not isinstance(candidate_input, dict) or
                    candidate_input.get("required") != "true" or
                    "pull_request" not in events):
                issues.append(prefix + "manual SHA input or PR smoke trigger missing")
            if len(checkouts) == 1 and checkouts[0].get("with", {}).get("fetch-depth") != "0":
                issues.append(prefix + "full Git history fetch-depth 0 required")
            joined = "\n".join(str(step.get("run", "")) for step in steps if isinstance(step, dict))
            if 'git reset' in joined or 'git push' in joined or 'git checkout -' in joined:
                issues.append(prefix + "read-only preview workflow contains prohibited Git write")
            for expected_env in ("${{ inputs.candidate_sha }}", "${{ github.sha }}",
                                 "${{ github.event.pull_request.base.sha }}"):
                environment = "\n".join(str(step.get("env", "")) for step in steps
                                        if isinstance(step, dict))
                if expected_env not in environment:
                    issues.append(prefix + "candidate or current SHA binding missing")
            if not any(str(step.get("uses", "")).startswith("actions/upload-artifact@") and
                       step.get("if") == "always()" for step in steps if isinstance(step, dict)):
                issues.append(prefix + "rollback report artifact required on all results")
        if filename == "osr-live-public.yml":
            required_live_paths = {"tools/report-live-operations.py",
                                   "tools/check-recovery-evidence.py",
                                   "tools/preview-rollback.py",
                                   "tests/test_rollback_preview.py",
                                   "docs/OPERATIONS-BASELINE-V1.8.0.md"}
            live_push = events.get("push")
            live_paths = live_push.get("paths") if isinstance(live_push, dict) else None
            if (not isinstance(live_paths, list)
                    or any(not isinstance(item, str) or item.startswith("!") for item in live_paths)
                    or not required_live_paths.issubset(live_paths)):
                issues.append(prefix + "live baseline trigger coverage missing")
            joined = "\n".join(str(step.get("run", "")) for step in steps if isinstance(step, dict))
            for needed in ('--policy ', '--exposure ', '--revision ', '--public ', '--links ', '--json ', '--md ',
                           '--outcome-policy ', '--outcome-exposure ', '--outcome-revision ',
                           '--outcome-public ', '--outcome-links '):
                if needed not in joined:
                    issues.append(prefix + "operator report missing evidence input " + needed)
            artifacts = [step for step in steps if isinstance(step, dict)
                         and str(step.get("uses", "")).startswith("actions/upload-artifact@")]
            for name in ("policy", "exposure", "revision", "public", "links"):
                expected_binding = '--outcome-' + name + ' "${{ steps.check_' + name + '.outcome }}"'
                if expected_binding not in joined:
                    issues.append(prefix + "live step outcome binding missing or hardcoded: " + name)
            required_step_ids = {"check_policy", "check_exposure", "check_revision", "check_public", "check_links"}
            present_step_ids = [step.get("id") for step in steps if isinstance(step, dict) and step.get("id")]
            if not required_step_ids.issubset(present_step_ids) or len(present_step_ids) != len(set(present_step_ids)):
                issues.append(prefix + "live monitoring stage IDs missing or duplicated")
            for name, command in (
                ("policy", "python tools/qa-operation-policy.py"),
                ("exposure", "python tools/qa-public-exposure.py"),
                ("revision", "python -u tools/qa-live-revision.py"),
                ("public", "python -u tools/qa-live-public.py"),
                ("links", "python -u tools/qa-live-links.py"),
            ):
                hits = [step for step in steps if isinstance(step, dict)
                        and step.get("id") == "check_" + name]
                if len(hits) != 1:
                    issues.append(prefix + "live pipeline check stage missing or duplicated: " + name)
                    continue
                step = hits[0]
                run_text = str(step.get("run", ""))
                executable = [line.strip() for line in run_text.splitlines()
                              if line.strip() and not line.strip().startswith("#")]
                if not executable or executable[0] != "set -o pipefail":
                    issues.append(prefix + "live probe pipefail guard missing: " + name)
                if re.search(r"\bset\s+\+o\s+pipefail\b", run_text):
                    issues.append(prefix + "live probe disables pipefail: " + name)
                if not any(line.startswith(command + " ") and
                           " | tee " in line for line in executable):
                    issues.append(prefix + "live probe logging pipeline changed: " + name)
                if re.search(r"(?m)^\s*set\s+\+e(?:\s|$)", run_text):
                    issues.append(prefix + "live probe disables errexit: " + name)
                if step.get("shell") != "bash":
                    issues.append(prefix + "live probe shell is not explicit bash: " + name)
            if not artifacts or not any(step.get("if") == "always()" for step in artifacts):
                issues.append(prefix + "failure artifacts must be published on all runs")
    return {"status": "PASS" if not issues else "FAIL",
            "workflows_checked": len(inspected),
            "files": inspected, "issues": issues,
            "scope": "PR triggers, read-only permissions, mandatory job identities and runnable QA checks"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    report = inspect(args.root)
    print(f'OSR workflow integrity: {report["status"]}; workflows {report["workflows_checked"]}; findings {len(report["issues"])}')
    for issue in report["issues"]:
        print("FLAG " + issue)
    return 1 if report["status"] != "PASS" else 0


if __name__ == "__main__":
    sys.exit(main())
