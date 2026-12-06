"""Synthetic manipulation tests for the OSR CI contract, using real YAML fixtures."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import shlex

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("osr_workflow_contract", ROOT / "tools/qa-workflow-integrity.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        folder = self.root / ".github" / "workflows"
        folder.mkdir(parents=True)
        for name in gate.WORKFLOWS:
            shutil.copy2(ROOT / ".github" / "workflows" / name, folder / name)

    def mutate(self, workflow, old, new):
        path = self.root / ".github" / "workflows" / workflow
        s = path.read_text(encoding="utf-8")
        self.assertIn(old, s, "Fixture changed unexpectedly: " + old)
        path.write_text(s.replace(old, new, 1), encoding="utf-8")

    def report(self):
        return gate.inspect(self.root)

    def flags(self):
        return " | ".join(self.report()["issues"])

    def test_approved_real_workflows_are_valid(self):
        result = self.report()
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["workflows_checked"], 6)

    def test_deleted_rollback_preview_workflow_fails(self):
        (self.root / ".github/workflows/osr-rollback-preview.yml").unlink()
        self.assertIn("workflow file missing", self.flags())

    def test_manual_candidate_sha_cannot_be_optional(self):
        self.mutate("osr-rollback-preview.yml",
                    "        required: true", "        required: false")
        self.assertIn("manual SHA input or PR smoke trigger missing", self.flags())

    def test_preview_checkout_must_have_full_history(self):
        self.mutate("osr-rollback-preview.yml",
                    "fetch-depth: 0", "fetch-depth: 1")
        self.assertIn("full Git history fetch-depth 0 required", self.flags())

    def test_preview_workflow_cannot_add_git_reset(self):
        self.mutate("osr-rollback-preview.yml",
                    "          python tools/preview-rollback.py",
                    "          git reset --hard\n          python tools/preview-rollback.py")
        self.assertIn("read-only preview workflow contains prohibited Git write", self.flags())

    def test_preview_workflow_cannot_hardcode_candidate(self):
        self.mutate("osr-rollback-preview.yml",
                    "CANDIDATE_SHA: " + "$" + "{{ inputs.candidate_sha }}",
                    "CANDIDATE_SHA: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
        self.assertIn("candidate or current SHA binding missing", self.flags())

    def test_recovery_report_tests_cannot_be_removed(self):
        self.mutate("osr-rollback-preview.yml",
                    "python -m unittest discover -s tests -p 'test_live_operations_report.py' -v",
                    "python -c 'print(1)'")
        self.assertIn("required check command missing: python -m unittest discover -s tests -p 'test_live_operations_report.py' -v", self.flags())

    def test_recovery_source_changes_must_trigger_pr_and_push_checks(self):
        # mutate() changes only the first matching occurrence (PR).
        self.mutate("osr-rollback-preview.yml",
                    "      - 'tools/check-recovery-evidence.py'",
                    "      - 'tools/other.py'")
        self.assertIn("recovery evidence trigger coverage missing: pull_request", self.flags())
        self.assertNotIn("recovery evidence trigger coverage missing: push", self.flags())
        # Mutate the remaining occurrence (push) separately.
        self.mutate("osr-rollback-preview.yml",
                    "      - 'tools/check-recovery-evidence.py'",
                    "      - 'tools/other.py'")
        self.assertIn("recovery evidence trigger coverage missing: push", self.flags())

    def test_recovery_path_exclusion_cannot_override_required_paths(self):
        self.mutate("osr-rollback-preview.yml",
                    "      - 'tools/check-recovery-evidence.py'",
                    "      - 'tools/check-recovery-evidence.py'\n      - '!tools/check-recovery-evidence.py'")
        self.assertIn("recovery evidence trigger coverage missing", self.flags())

    def test_live_baseline_changes_must_trigger_operating_check(self):
        self.mutate("osr-live-public.yml",
                    "      - 'docs/OPERATIONS-BASELINE-V1.8.0.md'",
                    "      - 'docs/unrelated.md'")
        self.assertIn("live baseline trigger coverage missing", self.flags())

    def test_live_recovery_trigger_cannot_be_excluded(self):
        self.mutate("osr-live-public.yml",
                    "      - 'tools/check-recovery-evidence.py'",
                    "      - 'tools/check-recovery-evidence.py'\n      - '!tools/check-recovery-evidence.py'")
        self.assertIn("live baseline trigger coverage missing", self.flags())

    def test_deleted_governance_workflow_fails(self):
        (self.root / ".github/workflows/osr-operation-policy.yml").unlink()
        self.assertIn("workflow file missing", self.flags())

    def test_self_integrity_workflow_cannot_disappear(self):
        (self.root / ".github/workflows/osr-workflow-integrity.yml").unlink()
        self.assertEqual(self.report()["status"], "FAIL")

    def test_changed_governance_job_context_rejected(self):
        self.mutate("osr-operation-policy.yml", "  osr-policy-check:", "  unsupported-check:")
        self.assertIn("required CI job osr-policy-check missing", self.flags())

    def test_pull_request_trigger_must_exist(self):
        self.mutate("osr-browser-qa.yml", "  pull_request:\n", "  # pull_request removed\n")
        self.assertIn("required pull_request trigger removed", self.flags())

    def test_path_filtered_pr_trigger_rejected(self):
        self.mutate("osr-quality-baseline.yml", "  pull_request:\n", "  pull_request:\n    paths: ['docs/**']\n")
        self.assertIn("pull_request filtered", self.flags())

    def test_main_push_trigger_cannot_disappear(self):
        self.mutate("osr-browser-qa.yml", "    branches: [main]", "    branches: [feature]")
        self.assertIn("main push QA trigger removed", self.flags())

    def test_privileged_pull_request_target_trigger_rejected(self):
        self.mutate("osr-operation-policy.yml", "  pull_request:\n", "  pull_request_target:\n  pull_request:\n")
        self.assertIn("pull_request_target", self.flags())

    def test_write_permission_rejected(self):
        self.mutate("osr-operation-policy.yml", "  contents: read", "  contents: write")
        self.assertIn("contents permission must be read-only", self.flags())

    def test_job_skip_conditions_rejected(self):
        self.mutate("osr-operation-policy.yml", "  osr-policy-check:\n", "  osr-policy-check:\n    if: false\n")
        self.assertIn("required CI job must not have skip condition", self.flags())

    def test_credential_persistence_rejected(self):
        self.mutate("osr-operation-policy.yml", "persist-credentials: false", "persist-credentials: true")
        self.assertIn("checkout must use approved action and disable persisted credentials", self.flags())

    def test_critical_policy_command_removed_fails(self):
        self.mutate("osr-browser-qa.yml", "python tools/qa-operation-policy.py", "python -c 'print(1)'")
        self.assertIn("required check command missing: python tools/qa-operation-policy.py", self.flags())

    def test_browser_research_and_auth_check_missing_fails(self):
        self.mutate("osr-browser-qa.yml", "python tools/qa-auth.py", "python -c 'print(2)'")
        self.assertIn("required check command missing: python tools/qa-auth.py", self.flags())

    def test_lighthouse_budget_command_missing_fails(self):
        self.mutate("osr-quality-baseline.yml", "python3 tools/qa-lighthouse-budget.py", "python3 -c 'print(3)'")
        self.assertIn("required check command missing: python3 tools/qa-lighthouse-budget.py", self.flags())

    def test_live_operator_report_missing_policy_argument_fails(self):
        self.mutate("osr-live-public.yml", "--policy \"$RUNNER_TEMP/osr-policy.log\"", "--invalid")
        self.assertIn("operator report missing evidence input --policy ", self.flags())

    def test_missing_live_status_outcome_is_rejected(self):
        self.mutate("osr-live-public.yml",
                    '--outcome-policy "${{ steps.check_policy.outcome }}"',
                    "--removed-status")
        self.assertIn("operator report missing evidence input --outcome-policy", self.flags())

    def test_hardcoded_success_cannot_replace_actual_github_step_outcome(self):
        self.mutate("osr-live-public.yml",
                    '--outcome-links "${{ steps.check_links.outcome }}"',
                    '--outcome-links "success"')
        self.assertIn("live step outcome binding missing or hardcoded: links", self.flags())

    def test_live_stage_id_must_remain_unique(self):
        self.mutate("osr-live-public.yml", "id: check_links", "id: check_policy")
        self.assertIn("live monitoring stage IDs missing or duplicated", self.flags())

    def test_live_health_must_upload_failure_artifacts(self):
        self.mutate("osr-live-public.yml", "        if: always()\n        with:\n          name: osr-live-public-health",
                    "        if: success()\n        with:\n          name: osr-live-public-health")
        self.assertIn("failure artifacts must be published", self.flags())

    def test_duplicate_workflow_yaml_keys_detected(self):
        self.mutate("osr-operation-policy.yml", "name: OSR operational governance\n",
                    "name: OSR operational governance\nname: second duplicate\n")
        self.assertIn("invalid or ambiguous workflow YAML", self.flags())

    def test_false_step_condition_detected(self):
        self.mutate("osr-browser-qa.yml",
                    "      - name: Enforce approved public operating policy\n",
                    "      - name: Enforce approved public operating policy\n        if: false\n")
        self.assertIn("step has unreviewed conditional", self.flags())

    def test_masked_failure_command_rejected(self):
        self.mutate("osr-operation-policy.yml",
                    "run: python tools/qa-operation-policy.py",
                    "run: python tools/qa-operation-policy.py || true")
        self.assertIn("mandatory check command may not ignore failure", self.flags())

    def test_job_continue_on_error_rejected(self):
        self.mutate("osr-operation-policy.yml",
                    "  osr-policy-check:\n",
                    "  osr-policy-check:\n    continue-on-error: true\n")
        self.assertIn("required CI job must not ignore failures", self.flags())

    def test_step_continue_on_error_rejected(self):
        self.mutate("osr-operation-policy.yml",
                    "      - name: Block unauthorized production mode and domain drift\n",
                    "      - name: Block unauthorized production mode and domain drift\n        continue-on-error: true\n")
        self.assertIn("mandatory CI step must not ignore failure", self.flags())

    def test_unreviewed_checkout_version_rejected(self):
        self.mutate("osr-operation-policy.yml",
                    "uses: actions/checkout@v6", "uses: actions/checkout@v5")
        self.assertIn("checkout must use approved action", self.flags())

    def test_live_probe_without_pipefail_is_rejected(self):
        self.mutate("osr-live-public.yml",
                    "          set -o pipefail\n          python -u tools/qa-live-links.py",
                    "          python -u tools/qa-live-links.py")
        self.assertIn("live probe pipefail guard missing: links", self.flags())

    def test_all_five_live_probes_require_pipefail(self):
        for name in ("policy", "exposure", "revision", "public", "links"):
            with self.subTest(probe=name):
                path = self.root / ".github/workflows/osr-live-public.yml"
                original = path.read_text(encoding="utf-8")
                index = original.find("        id: check_" + name + "\n")
                self.assertGreaterEqual(index, 0)
                start = original.index("          set -o pipefail\n", index)
                path.write_text(original[:start] + original[start:].replace(
                    "          set -o pipefail\n", "", 1), encoding="utf-8")
                self.assertIn("live probe pipefail guard missing: " + name, self.flags())
                path.write_text(original, encoding="utf-8")

    def test_disabling_pipefail_after_guard_is_rejected(self):
        self.mutate("osr-live-public.yml",
                    "          set -o pipefail\n          python -u tools/qa-live-revision.py",
                    "          set -o pipefail\n          set +o pipefail\n          python -u tools/qa-live-revision.py")
        self.assertIn("live probe disables pipefail: revision", self.flags())

    def test_live_probe_logging_pipeline_must_exist(self):
        self.mutate("osr-live-public.yml",
                    'python -u tools/qa-live-public.py 2>&1 | tee "$RUNNER_TEMP/osr-public.log"',
                    'python -u tools/qa-live-public.py > "$RUNNER_TEMP/osr-public.log"')
        self.assertIn("live probe logging pipeline changed: public", self.flags())

    def test_live_probe_must_use_bash(self):
        self.mutate("osr-live-public.yml",
                    "        id: check_links\n        shell: bash\n        if: always()\n",
                    "        id: check_links\n        shell: sh\n        if: always()\n")
        self.assertIn("live probe shell is not explicit bash: links", self.flags())

    def test_live_probe_without_explicit_bash_is_rejected(self):
        self.mutate("osr-live-public.yml",
                    "        shell: bash\n        if: always()\n",
                    "        if: always()\n")
        self.assertIn("live probe shell is not explicit bash", self.flags())

    def test_live_probe_disabling_errexit_is_rejected(self):
        self.mutate("osr-live-public.yml",
                    "          set -o pipefail\n          python -u tools/qa-live-links.py",
                    "          set -o pipefail\n          set +e\n          python -u tools/qa-live-links.py")
        self.assertIn("live probe disables errexit: links", self.flags())

    def test_live_probe_cannot_mask_pipeline_failure(self):
        self.mutate("osr-live-public.yml",
                    'python -u tools/qa-live-links.py 2>&1 | tee "$RUNNER_TEMP/osr-links.log"',
                    'python -u tools/qa-live-links.py 2>&1 | tee "$RUNNER_TEMP/osr-links.log" || true')
        self.assertIn("mandatory check command may not ignore failure: python -u tools/qa-live-links.py", self.flags())

    def test_bash_pipefail_propagates_producer_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "log.txt"
            command = ("set -o pipefail\n"
                       + shlex.quote(sys.executable)
                       + " -c 'import sys; print(\"SYNTHETIC_PROBE_FAILURE\"); sys.exit(17)'"
                       + " 2>&1 | tee " + shlex.quote(str(destination)))
            result = subprocess.run(["bash", "-e", "-c", command],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 17)
            self.assertIn("SYNTHETIC_PROBE_FAILURE", destination.read_text(encoding="utf-8"))

    def test_bash_without_pipefail_misreports_producer_failure_as_success(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "log.txt"
            command = (shlex.quote(sys.executable)
                       + " -c 'import sys; print(\"FAILED_PROBE\"); sys.exit(17)'"
                       + " 2>&1 | tee " + shlex.quote(str(destination)))
            result = subprocess.run(["bash", "-e", "-c", command],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0)
            self.assertIn("FAILED_PROBE", destination.read_text(encoding="utf-8"))

    def test_test_isolation_preserves_repository_workflows(self):
        self.mutate("osr-browser-qa.yml", "  pull_request:\n", "  # remove in fixture\n")
        self.assertIn("  pull_request:\n",
                      (ROOT / ".github/workflows/osr-browser-qa.yml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
