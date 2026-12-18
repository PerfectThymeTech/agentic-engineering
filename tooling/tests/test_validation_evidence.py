"""Attempt-specific CI evidence, using the same REST page reader as readiness."""

import json
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tooling/ci"))

import ci_recovery_github as github
import validation_evidence as evidence


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.api = github.GitHub("owner/repo", self.request, None)
        self.target = evidence.Target(9, 7, "topic", "b" * 40, "a" * 40, "c" * 40, "d" * 40,
                                      "pull_request", 42)
        self.run = dict(id=11, run_attempt=2, repository={"id": 9}, workflow_id=4, created_at="2026-12-18T11:00:00Z",
                        path=evidence.READY, event="pull_request", head_sha=self.target.head,
                        head_branch="topic", pull_requests=[{"number": 7}],
                        display_title=f"sdd-ci-merge-{self.target.commit}", status="completed",
                        conclusion="success")
        self.commit = dict(sha=self.target.commit, tree={"sha": self.target.tree},
                           parents=[{"sha": self.target.base}, {"sha": self.target.head}])
        self.jobs = [
            dict(id=i, run_id=11, run_attempt=2, head_sha=self.target.head, name=name, status="completed",
                 conclusion="success", steps=[dict(name=s, status="completed", conclusion="success")
                                              for s in steps])
            for i, (name, steps) in enumerate([
                ("Harness checks", ["Unit tests (gate ledger, SDD gates, action pins, agent rules)",
                                    "Check that agentic workflow lock files are up to date"]),
                ("Dependency review", ["Review dependency changes"]),
                ("Project checks", ["Verify project checkout", f"Validation target {self.target.binding}",
                                    "Build and test", "Latency suite completed", "Duration suite completed",
                                    "Confirm current validation target"]),
            ], 1)
        ]
        self.source = "e" * 40
        self.total = 3

    def request(self, args, *, timeout):
        path = args[-1].removeprefix("repos/owner/repo/")
        if path == "issues/7/timeline?per_page=100":
            return json.dumps([[dict(event="ready_for_review", id=42, created_at="2026-12-18T10:59:00Z")]])
        if path == f"actions/runs?head_sha={self.target.head}&per_page=100":
            return json.dumps([dict(workflow_runs=[self.run], total_count=1)])
        if path in ("actions/runs/11/attempts/2/jobs?per_page=100", "actions/runs/11/attempts/1/jobs?per_page=100"):
            return json.dumps([dict(jobs=self.jobs, total_count=self.total)])
        if path.startswith("contents/"):
            return json.dumps(dict(type="file", sha=self.source if path.endswith(self.target.commit) else "e"*40))
        return json.dumps({
            "actions/runs/11": self.run, "git/commits/" + self.target.commit: self.commit,
            "actions/workflows/ci-ready.yml": dict(id=4, path=evidence.READY, state="active"),
            "actions/workflows/ci.yml": dict(id=4, path=evidence.CI, state="active"),
        }[path])

    def observe(self):
        return evidence.verify(self.api, self.target, self.run)

    def checks(self):
        return evidence.observe(self.api, self.target, self.run)

    def pr(self):
        return dict(number=7, draft=False, merge_commit_sha=self.target.commit,
                    head=dict(ref="topic", sha=self.target.head, repo=dict(id=9)),
                    base=dict(ref="main", sha=self.target.base, repo=dict(id=9)))

    @patch("readiness_github.ReadinessStore.existing", return_value=None)
    def test_refresh_uses_live_transition_and_rechecks_selected_attempt(self, store):
        pr = self.pr()
        self.assertEqual(evidence.for_pr(self.api, pr), self.checks())
        with patch.dict(pr, merge_commit_sha="a"*40):
            stale = evidence.for_pr(self.api, pr)[-1]
            self.assertEqual(stale.freshness, "stale")
            self.assertIsNone(stale.commit)
        with patch.object(evidence, "latest_ready", side_effect=[self.run, dict(self.run, id=12)]):
            with self.assertRaises(ValueError):
                evidence.for_pr(self.api, pr)

    def test_queue_refresh_checks_the_live_named_ref_not_just_a_matching_run(self):
        pr = self.pr()
        branch = "gh-readonly-queue/main/pr-7-" + self.target.head
        group = self.target.commit
        self.target = replace(self.target, branch=branch, head=group, event="merge_group")
        self.run.update(path=evidence.CI, head_sha=group, head_branch=branch, event="merge_group",
                        created_at="2026-12-18T11:00:00Z")
        for job in self.jobs:
            job["head_sha"] = group
        self.jobs[-1]["steps"][1]["name"] = f"Validation target {self.target.binding}"
        ref = dict(ref="refs/heads/" + branch, object=dict(sha=group))

        def request(args, *, timeout):
            if "actions/runs?" in args[-1]:
                self.assertIn("event=merge_group", args[-1])
                return json.dumps([dict(workflow_runs=[self.run], total_count=1)])
            if "git/ref/heads/" in args[-1]:
                self.assertTrue(args[-1].endswith(branch))
                return json.dumps(ref)
            return self.request(args, timeout=timeout)

        api = github.GitHub("owner/repo", request, None)
        self.assertEqual(evidence.for_queue(api, pr)[-1].head, group)
        ref["object"]["sha"] = "a"*40
        with self.assertRaises(ValueError):
            evidence.for_queue(api, pr)

    def test_check_scope_and_attempt_links_require_verified_work(self):
        self.jobs[-1].update(html_url="https://bad.invalid/log", details_url="private")
        harness, dependency, project = self.checks()
        self.assertEqual(project.environment, "candidate-merge")
        self.assertEqual(project.tier, "full")
        self.assertEqual(project.scope, ("latency", "duration"))
        self.assertEqual(project.link, "actions/runs/11/job/3")
        self.assertEqual((project.run_id, project.attempt), (11, 2))
        for check in (harness, dependency, project):
            self.assertTrue(check.started)
            self.assertEqual((check.outcome, check.remaining), ("successful", "none"))
        self.source = "f" * 40
        with self.assertRaises(ValueError):
            self.checks()

    def test_draft_focus_requires_positive_completion_and_explicit_deferral(self):
        self.target = replace(self.target, draft=True)
        self.run.update(run_attempt=1, path=evidence.CI)
        for job in self.jobs:
            job.update(run_attempt=1)
        steps = self.jobs[-1]["steps"]
        steps[1]["name"] = f"Validation target {self.target.binding}"
        steps[4]["conclusion"] = "skipped"
        project = self.checks()[-1]
        self.assertEqual((project.tier, project.scope), ("focused", ("latency",)))
        self.assertIn("duration", project.remaining)
        self.assertIn("readiness", project.remaining)
        steps.pop(4)
        self.assertEqual(self.checks()[-1].outcome, "unavailable")

    def test_partial_retry_never_borrows_old_jobs_or_hides_completed_suites(self):
        self.jobs = self.jobs[-1:]
        self.total = 1
        harness, dependency, project = self.checks()
        self.assertEqual(harness.outcome, "unavailable")
        self.assertEqual(dependency.link, "actions/runs/11/attempts/2")
        self.assertEqual(project.scope, ("latency", "duration"))
        self.assertIn("Re-run all jobs", project.remaining)
        self.jobs[0]["run_attempt"] = 1
        with self.assertRaises(ValueError):
            self.checks()

    def test_terminal_failures_and_pending_without_steps_are_not_success(self):
        for status, conclusion, outcome in (
                ("completed", "failure", "failed"), ("completed", "cancelled", "cancelled"),
                ("completed", "skipped", "skipped"), ("queued", None, "pending"),
                ("in_progress", None, "pending"), ("completed", "private", "unavailable"),
                ("completed", "success", "unavailable")):
            with self.subTest(outcome=outcome):
                self.jobs[-1].update(status=status, conclusion=conclusion, steps=[])
                self.run.update(status=status, conclusion=conclusion)
                project = self.checks()[-1]
                self.assertFalse(project.started or project.scope)
                self.assertEqual(project.outcome, outcome)
                self.assertNotEqual(project.remaining, "none")

    def test_stale_transition_exposes_gap_not_current_coverage(self):
        self.target = replace(self.target, ready_event=43)
        for check in self.checks():
            self.assertEqual(check.freshness, "stale")
            self.assertFalse(check.scope)
            self.assertNotEqual(check.remaining, "none")

    def test_dispatch_and_queue_keep_distinct_targets_and_exemption(self):
        for event, environment in (("workflow_dispatch", "pr-head"), ("merge_group", "queue")):
            self.target = replace(self.target, event=event, commit=self.target.head)
            self.run.update(event=event, path=evidence.CI, display_title="sdd-ci-merge-" + self.target.head)
            self.commit["sha"] = self.target.head
            self.jobs[-1]["steps"][1]["name"] = f"Validation target {self.target.binding}"
            self.jobs[1]["steps"].append(dict(name="Resolve workflow-dispatch pull request refs",
                                              status="completed", conclusion="success"))
            if event == "merge_group":
                self.jobs[1]["steps"][0]["conclusion"] = "skipped"
            _, dependency, project = self.checks()
            self.assertEqual(project.environment, environment)
            if event == "merge_group":
                self.assertFalse(dependency.started or dependency.scope)
                self.assertEqual((dependency.outcome, dependency.remaining), ("skipped", "not applicable"))
            else:
                self.assertTrue(dependency.started)

    def test_only_bounded_explicit_advisory_history_is_accepted(self):
        row = dict(environment="local", head=self.target.head, commit=self.target.commit,
                   suites=["latency"], outcome="successful")
        prefix = "- 2026-12-18 — validation: "
        history = "## History\n" + prefix + json.dumps(row)
        history += "\n" + prefix + json.dumps(dict(row, environment="restored", head="f"*40))
        local, restored = evidence.workspace(history, self.target.head)
        self.assertEqual((local.environment, restored.environment), ("local", "restored"))
        self.assertEqual(restored.freshness, "stale")
        self.assertIsNone(local.run_id)
        self.assertIn("remote", local.remaining)
        self.assertEqual(len(evidence.workspace(history * 100, self.target.head)), 2)
        for changes in (dict(environment="queue"), dict(outcome="private"), dict(link="https://bad.invalid"),
                        dict(head="a"*39 + ")"), dict(commit=None), dict(suites=["private"]),
                        dict(suites=[]), dict(suites=["latency"] * 2), dict(suites="latency")):
            with self.subTest(changes=changes):
                self.assertFalse(evidence.workspace("## History\n" + prefix + json.dumps(dict(row, **changes)),
                                                    self.target.head))
        for raw in ("{}", "not json", " " * 2048 + json.dumps(row),
                    '{"head":"private",' + json.dumps(row)[1:]):
            self.assertFalse(evidence.workspace("## History\n" + prefix + raw, self.target.head))
        self.assertFalse(evidence.workspace(prefix + json.dumps(row) + "\n## History\n", self.target.head))

    def test_complete_current_work_only(self):
        proof = self.observe()
        self.assertTrue(proof.started and proof.passed)
        self.assertEqual(proof.suites, ("latency", "duration"))
        for job in self.jobs:
            for step in job["steps"]:
                with self.subTest(step=step["name"]), patch.dict(step, conclusion="skipped"):
                    self.assertFalse(self.observe().passed)
            with patch.dict(job, run_attempt=1):
                with self.assertRaises(ValueError):
                    self.observe()

    def test_setup_is_not_a_start_and_started_is_not_passed(self):
        project = self.jobs[-1]
        with patch.dict(project, status="in_progress", conclusion=None, steps=project["steps"][:3]):
            self.assertTrue(self.observe().started)
            self.assertFalse(self.observe().passed)
        with patch.dict(project, steps=[]):
            self.assertFalse(self.observe().started)

    def test_title_without_verified_source_and_current_tree_is_not_proof(self):
        for obj, changes in [(self.commit, dict(tree={"sha": "f"*40})), (self.commit, dict(parents=[])),
                             (self.run, dict(event="push")), (self.run, dict(workflow_id=5)),
                             (self.run, dict(pull_requests=[{"number": 8}])),
                             (self.run, dict(display_title="sdd-ci-merge-" + "f"*40))]:
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(ValueError):
                self.observe()
        self.source = "f" * 40
        with self.assertRaises(ValueError):
            self.observe()

    def test_changed_transition_and_policy_inputs_do_not_match(self):
        for change in (dict(ready_event=43), dict(base="f"*40), dict(draft=True)):
            with self.subTest(change=change):
                self.assertFalse(evidence.inspect_jobs(replace(self.target, **change), self.run, self.jobs).passed)

    def test_incomplete_pages_and_superseded_attempt(self):
        with self.assertRaises(ValueError):
            evidence.verify(self.api, self.target, dict(self.run, run_attempt=1))
        with self.assertRaises(ValueError):
            evidence.verify(self.api, self.target, self.run, reserved_id=11)
        self.total += 1
        with self.assertRaises(github.Unavailable):
            self.observe()

    def test_only_latest_named_ready_work_counts(self):
        run = dict(self.run, created_at="2026-12-18T11:00:00Z")
        other = dict(run, id=13, pull_requests=[{"number": 8}])
        self.assertEqual(evidence.latest_ready([run, other], self.target, None), run)
        failed = dict(run, id=12, conclusion="failure", run_attempt=1)
        self.assertEqual(evidence.latest_ready([failed, run], self.target, None), failed)
        dispatch = dict(run, id=16, path=evidence.CI, event="workflow_dispatch", pull_requests=[])
        with self.assertRaises(ValueError):
            evidence.latest_ready([run, dispatch], self.target, 15)
        self.assertEqual(evidence.latest_ready([run, dispatch], self.target, 16), dispatch)
        with self.assertRaises(ValueError):
            evidence.latest_ready([other], self.target, None)

    def test_queue_exemption_does_not_require_a_dependency_scan(self):
        run = dict(self.run, event="merge_group")
        self.jobs[1]["steps"][0]["conclusion"] = "skipped"
        self.assertTrue(evidence.prerequisites(run, self.jobs))
        self.assertFalse(evidence.prerequisites(self.run, self.jobs))
        self.jobs[1]["conclusion"] = "skipped"
        self.assertFalse(evidence.prerequisites(run, self.jobs))

    def test_queue_requires_full_ready_proof_for_this_transition(self):
        pr = dict(number=7, merge_commit_sha=self.target.commit,
                  head=dict(ref="topic", sha=self.target.head, repo=dict(id=9)),
                  base=dict(sha=self.target.base, repo=dict(id=9)))
        with patch("readiness_github.ReadinessStore.existing", return_value=None):
            self.assertTrue(evidence.require_ready(self.api, pr, 42).passed)
            with self.assertRaises(ValueError):
                evidence.require_ready(self.api, pr, 43)
            self.jobs[2]["steps"][4]["conclusion"] = "skipped"
            with self.assertRaises(ValueError):
                evidence.require_ready(self.api, pr, 42)

    def test_fork_without_actions_pr_links_needs_verified_fork_and_exact_marker(self):
        target = replace(self.target, head_repo_id=10)
        self.run.update(pull_requests=[], head_repository={"id": 10})
        self.jobs[2]["steps"][1]["name"] = f"Validation target {target.binding}"
        self.assertTrue(evidence.verify(self.api, target, self.run).passed)
        with self.assertRaises(ValueError):
            evidence.verify(self.api, replace(target, head_repo_id=11), self.run)
        self.assertFalse(evidence.verify(self.api, replace(target, number=99), self.run).passed)
