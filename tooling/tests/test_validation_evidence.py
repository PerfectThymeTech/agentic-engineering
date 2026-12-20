"""Attempt-specific CI evidence, using the same REST page reader as readiness."""

import json
from contextlib import chdir
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tooling.ci import validation
from tooling.tests.test_validation import ValidationFixture

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tooling/ci"))

import ci_recovery_github as github
import readiness
import validation_evidence as evidence


def stamp_project(target, run, jobs, tier="full"):
    def step(name, conclusion="success"):
        return dict(name=name, status="completed", conclusion=conclusion)

    by_name = {job["name"]: job for job in jobs}
    prep, final, work = (by_name[n] for n in (evidence.PREPARE, evidence.PROJECT, evidence.EXECUTE))
    prep["steps"] = [step("Bind validation target"), step(f"Prepared target {target.binding} {tier}")]
    work["steps"] = [step("Verify project checkout"), step(f"Validation target {target.binding}")]
    for suite in evidence.SUITES:
        skipped = tier == "focused" and suite == "duration"
        work["steps"].append(step(evidence.DRIVER_STEPS[suite], "skipped" if skipped else "success"))
        if not skipped:
            proof = evidence.proof(target.binding, run, work["id"], suite)
            work["steps"].append(step(f"Suite proof {suite} {proof}"))
    marker = evidence._digest("confirmed-v2", target.binding, run["path"], run["id"], run["run_attempt"],
                              prep["id"], work["id"], final["id"], tier)
    final["steps"] = [step("Confirm current validation target"), step(f"Confirmed execution {marker}")]


class RunnerComparisonTest(ValidationFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(chdir(self.repo))
        self.focused = self.attempt(self.draft)
        self.full = self.attempt(self.ready)

    def attempt(self, event):
        selection = validation.select(event, event["event"]["pull_request"])
        t = selection.target
        target = evidence.Target(t.repository_id, t.number, "topic", t.head, t.base, t.tested_commit,
                                 t.tree_sha, t.event, None if t.draft else 42, t.draft)
        run = dict(id=event["run_id"], run_attempt=1, path=evidence.CI if t.draft else evidence.READY,
                   head_sha=t.head, event=t.event, status="completed", conclusion="success")
        jobs = []

        def job(name, start, end, *steps):
            jobs.append(dict(name=name, id=10 * run["id"] + len(jobs), run_id=run["id"], run_attempt=1,
                             head_sha=t.head, status="completed", conclusion="success", labels=["ubuntu-latest"],
                             runner_id=300 + len(jobs), created_at="2026-12-18T01:00:00Z",
                             started_at=f"2026-12-18T01:01:{start:02d}Z", completed_at=f"2026-12-18T01:01:{end:02d}Z",
                             steps=[dict(name=s, status="completed", conclusion="success") for s in steps]))

        if not t.draft:
            job("Determine validation owner", 0, 4, "Check readiness ownership")
        job(evidence.HARNESS, 5, 35, evidence.UNIT, evidence.LOCKS)
        job(evidence.DEPENDENCY, 5, 12, evidence.REVIEW)
        job(evidence.PREPARE, 5, 7)
        job(evidence.PROJECT, 50, 53)
        job(evidence.EXECUTE, 36, 44 if t.draft else 49)
        stamp_project(target, run, jobs, selection.tier)
        return target, run, jobs

    def test_parallel_allocations_exclude_wait_and_include_routing(self):
        draft, ready = (evidence.measure(*a) for a in (self.focused, self.full))
        self.assertEqual(draft.jobs, (("Harness checks", 30), ("Dependency review", 7), ("Project preparation", 2),
                                      ("Project execution", 8), ("Project checks", 3)))
        self.assertEqual(ready.jobs, (("Determine validation owner", 4), ("Harness checks", 30),
                                      ("Dependency review", 7), ("Project preparation", 2),
                                      ("Project execution", 13), ("Project checks", 3)))
        self.assertEqual((draft.suites, ready.suites), (("latency",), ("latency", "duration")))
        self.assertEqual((draft.seconds, ready.seconds, evidence.delta(draft, ready)), (50, 59, 9))
        self.full[2][1]["completed_at"] = "2026-12-18T01:01:20Z"
        self.assertEqual(evidence.delta(draft, evidence.measure(*self.full)), -6)

    def test_cancellations_and_skips_are_not_completed_pairs(self):
        project = self.full[2][-1]
        project.update(conclusion="cancelled", steps=[])
        self.full[1]["conclusion"] = "cancelled"
        cancelled = evidence.measure(*self.full)
        self.assertEqual((cancelled.seconds, cancelled.cancelled_seconds), (59, 13))
        self.assertFalse(cancelled.suites)
        with self.assertRaises(ValueError):
            evidence.delta(evidence.measure(*self.focused), cancelled)
        with patch.dict(project, runner_id=None):
            unknown = evidence.measure(*self.full)
            self.assertIsNone(unknown.cancelled_seconds)
            self.assertNotIn(evidence.EXECUTE, dict(unknown.jobs))
        with patch.dict(project, runner_id=0):
            before_start = evidence.measure(*self.full)
            self.assertEqual((before_start.seconds, before_start.cancelled_seconds), (46, 0))
            self.assertEqual(before_start.cancelled, (evidence.EXECUTE,))
        project.update(conclusion="skipped", runner_id=0)
        skipped = evidence.measure(*self.full)
        self.assertEqual(skipped.skipped, (evidence.EXECUTE,))
        self.assertEqual(skipped.seconds, 46)
        self.assertNotIn(evidence.EXECUTE, dict(skipped.jobs))
        with self.assertRaises(ValueError):
            evidence.delta(evidence.measure(*self.focused), skipped)

    def test_missing_or_conflicting_allocations_never_produce_a_delta(self):
        target, run, jobs = self.full
        draft = evidence.measure(*self.focused)
        for changes in (dict(runner_id=None), dict(runner_id=True), dict(runner_id=0),
                        dict(started_at=None), dict(completed_at=None), dict(completed_at="invalid"),
                        dict(completed_at="2026-12-18T01:00:00Z")):
            with self.subTest(changes=changes), patch.dict(jobs[-1], changes):
                measurement = evidence.measure(*self.full)
                self.assertIsNone(measurement.seconds)
                with self.assertRaises(ValueError):
                    evidence.delta(draft, measurement)
        for changes in (dict(run_attempt=2), dict(id=jobs[0]["id"]), dict(run_id=101),
                        dict(labels=["other"]), dict(steps=[])):
            with self.subTest(changes=changes), patch.dict(jobs[-1], changes), self.assertRaises(ValueError):
                evidence.delta(draft, evidence.measure(*self.full))
        with self.assertRaises(ValueError):
            evidence.delta(draft, evidence.measure(target, run, jobs[1:]))

    def test_refuse_different_policy_tree_head_or_incomplete_suite(self):
        draft = evidence.measure(*self.focused)
        ready = evidence.measure(*self.full)
        for field in ("base", "tree", "head", "commit"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                evidence.delta(draft, replace(ready, target=replace(ready.target, **{field: "f"*40})))
        self.full[2][-1]["steps"][-2]["conclusion"] = "skipped"
        with self.assertRaises(ValueError):
            evidence.delta(draft, evidence.measure(*self.full))


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.api = github.GitHub("owner/repo", self.request, None)
        self.target = evidence.Target(9, 7, "topic", "b" * 40, "a" * 40, "c" * 40, "d" * 40,
                                      "pull_request", 42)
        self.run = dict(id=11, run_attempt=2, repository={"id": 9}, workflow_id=4, created_at="2026-12-18T11:00:00Z",
                        path=evidence.CI, event="pull_request", head_sha=self.target.head,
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
                (evidence.EXECUTE, []),
            ], 1)
        ]
        self.jobs[2:2] = [dict(self.jobs[-1], id=5, name=evidence.PREPARE),
                          dict(self.jobs[-1], id=6, name=evidence.PROJECT)]
        stamp_project(self.target, self.run, self.jobs)
        self.source = "e" * 40
        self.total = len(self.jobs)
        self.runs = [self.run]
        self.timeline = [dict(event="ready_for_review", id=42, created_at="2026-12-18T10:59:00Z")]

    def request(self, args, *, timeout):
        path = args[-1].removeprefix("repos/owner/repo/")
        if path == "issues/7/timeline?per_page=100":
            return json.dumps([self.timeline])
        if path == f"actions/runs?head_sha={self.target.head}&per_page=100":
            return json.dumps([dict(workflow_runs=self.runs, total_count=len(self.runs))])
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

    def test_execution_needs_exact_driver_proof_and_a_distinct_confirmation(self):
        execution = next(j for j in self.jobs if j["name"] == "Project execution")
        confirmation = next(j for j in self.jobs if j["name"] == evidence.PROJECT)
        for suite in ("latency", "duration"):
            marker = next(s for s in execution["steps"] if s["name"].startswith(f"Suite proof {suite} "))
            with patch.dict(marker, name=f"Suite proof {suite} " + "0" * 64):
                self.assertFalse(self.observe().passed)
        for job in (execution, confirmation):
            with patch.dict(job, id=77):
                self.assertFalse(self.observe().passed)
        with patch.dict(confirmation, id=execution["id"]), self.assertRaises(ValueError):
            self.observe()
        with patch.dict(confirmation, steps=[]):
            self.assertFalse(self.observe().passed)

    def test_each_driver_is_verified_even_when_the_other_fails(self):
        work = self.jobs[-1]
        work["conclusion"] = self.run["conclusion"] = "failure"
        for index, passed in ((2, "duration"), (4, "latency")):
            with (patch.dict(work["steps"][index], conclusion="failure"),
                  patch.dict(work["steps"][index + 1], conclusion="skipped")):
                proof = self.observe()
                self.assertEqual(proof.suites, (passed,))
                self.assertFalse(proof.passed)
                self.assertEqual(self.checks()[-1].outcome, "failed")

    def test_proof_cannot_move_to_another_attempt_or_be_duplicated(self):
        work = self.jobs[-1]
        marker = work["steps"][3]
        for run in (dict(self.run, id=12), dict(self.run, run_attempt=3), dict(self.run, path=evidence.READY)):
            token = evidence.proof(self.target.binding, run, work["id"], "latency")
            with patch.dict(marker, name="Suite proof latency " + token):
                self.assertNotIn("latency", self.observe().suites)
                self.assertFalse(self.observe().passed)
        work["steps"].append(dict(marker))
        self.assertFalse(self.observe().passed)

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
        stamp_project(self.target, self.run, self.jobs)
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
        stamp_project(self.target, self.run, self.jobs, "focused")
        steps = self.jobs[-1]["steps"]
        project = self.checks()[-1]
        self.assertEqual((project.tier, project.scope), ("focused", ("latency",)))
        self.assertIn("duration", project.remaining)
        self.assertIn("readiness", project.remaining)
        steps.pop(4)
        self.assertEqual(self.checks()[-1].outcome, "unavailable")

    @patch("readiness_github.ReadinessStore.existing", return_value=None)
    def test_native_ready_retry_requires_current_routing_for_status_and_queue(self, store):
        self.assertTrue(self.observe().passed)
        self.run["path"] = evidence.READY
        stamp_project(self.target, self.run, self.jobs)
        required = self.jobs
        step = dict(name="Check readiness ownership", status="completed", conclusion="success")
        route = dict(required[0], name=evidence.ROUTE, id=4, steps=[step])
        for routing in ([], [dict(route, run_attempt=1)], [dict(route, id=3)], [route, route],
                        [dict(route, conclusion="skipped")], [dict(route, steps=[dict(step, conclusion="skipped")])]):
            with self.subTest(routing=routing):
                self.jobs = routing + required
                self.total = len(self.jobs)
                self.assertFalse(self.observe().passed)
                project = evidence.for_pr(self.api, self.pr())[-1]
                self.assertEqual(project.scope, ("latency", "duration"))
                self.assertEqual(project.remaining, "Re-run all jobs")
                with self.assertRaises(ValueError):
                    evidence.require_ready(self.api, self.pr(), 42)
        self.jobs = [route, *required]
        self.total = len(self.jobs)
        self.assertTrue(evidence.require_ready(self.api, self.pr(), 42).passed)
        self.assertEqual(self.checks()[-1].remaining, "none")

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
            stamp_project(self.target, self.run, self.jobs)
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

    def test_conflicting_target_marker_cannot_prove_a_start_or_completion(self):
        self.jobs[-1]["steps"].append(dict(name="Validation target " + "0" * 64,
                                           status="completed", conclusion="success"))
        proof = self.observe()
        self.assertFalse(proof.started or proof.passed)
        self.assertEqual(self.checks()[-1].freshness, "stale")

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
            self.jobs[-1]["steps"][4]["conclusion"] = "skipped"
            with self.assertRaises(ValueError):
                evidence.require_ready(self.api, pr, 42)

    @patch("readiness_github.ReadinessStore.existing", return_value=None)
    def test_reopen_invalidates_same_head_ready_proof_and_status(self, store):
        self.timeline.append(dict(event="reopened", id=43, created_at="2026-12-18T12:00:00Z"))
        self.assertEqual(evidence.for_pr(self.api, self.pr())[-1].freshness, "stale")
        with self.assertRaises(ValueError):
            evidence.require_ready(self.api, self.pr(), 42)
        self.run.update(path=evidence.CI, created_at="2026-12-18T12:00:01Z")
        self.assertTrue(evidence.require_ready(self.api, self.pr(), 42).passed)
        self.assertEqual(evidence.for_pr(self.api, self.pr())[-1].freshness, "current")

    def tracked_dispatch(self):
        event = readiness.HoldEvent(42, "ready_for_review", self.timeline[0]["created_at"], 5, True)
        handoff = readiness.ReadyHandoff("owner/repo", 9, 7, "topic", self.target.head, self.target.base,
                                         "returned:41", event)
        op = readiness.Reservation(handoff.round_id, handoff.head, "dispatch", 8, 1, ready_event=42,
                                   result="confirmed", workflow_run_id=10)
        self.enterContext(patch("readiness_github.ready_handoff", return_value=handoff))
        store = self.enterContext(patch("readiness_github.ReadinessStore.existing"))
        store.return_value = readiness.Tracking(9, 7, 1, 2, 1, (op,))
        self.runs.append(dict(self.run, id=10, event="workflow_dispatch", head_repository={"id": 9},
                              display_title="sdd-ci-merge-" + self.target.head, pull_requests=[]))
        self.run["created_at"] = "2026-12-18T12:01:00Z"
        return store

    def test_tracked_reopen_selects_new_candidate_without_replacing_original_receipt(self):
        self.tracked_dispatch()
        pr = self.pr()
        _, original, receipt = evidence._pr_selection(self.api, pr, 42)
        self.assertEqual((original["id"], receipt), (10, 10))
        self.timeline.append(dict(event="reopened", id=43, created_at="2026-12-18T12:00:00Z"))
        project = evidence.for_pr(self.api, pr)[-1]
        self.assertEqual((project.run_id, project.environment, project.remaining), (11, "candidate-merge", "none"))
        self.assertEqual(evidence.require_ready(self.api, pr, 42).run_id, 11)
        self.jobs[-1]["steps"][4]["conclusion"] = "skipped"
        self.assertEqual(evidence.for_pr(self.api, pr)[-1].remaining, "Re-run all jobs")
        with self.assertRaises(ValueError):
            evidence.require_ready(self.api, pr, 42)

    def test_tracked_reopen_rejects_stale_missing_or_unconfirmed_work(self):
        store = self.tracked_dispatch()
        state = store.return_value
        self.timeline.append(dict(event="reopened", id=43, created_at="2026-12-18T12:00:00Z"))
        for changes in (dict(result="uncertain"), dict(workflow_run_id=None), dict(round_id="returned:40")):
            with self.subTest(changes=changes):
                store.return_value = replace(state, attempts=(replace(state.attempts[0], **changes),))
                with self.assertRaises(ValueError):
                    evidence.for_pr(self.api, self.pr())
                with self.assertRaises(ValueError):
                    evidence.require_ready(self.api, self.pr(), 42)
        store.return_value = state
        with patch.dict(self.run, event="workflow_dispatch", head_repository={"id": 9}):
            with self.assertRaisesRegex(ValueError, "reopened candidate"):
                evidence.for_pr(self.api, self.pr())
            with self.assertRaisesRegex(ValueError, "reopened candidate"):
                evidence.require_ready(self.api, self.pr(), 42)
        self.run["created_at"] = "2026-12-18T11:59:00Z"
        self.assertEqual(evidence.for_pr(self.api, self.pr())[-1].freshness, "stale")
        with self.assertRaises(ValueError):
            evidence.require_ready(self.api, self.pr(), 42)
        self.runs.remove(self.run)
        with self.assertRaises(ValueError):
            evidence.require_ready(self.api, self.pr(), 42)

    @patch("readiness_github.ReadinessStore.existing", return_value=None)
    def test_reopen_during_queue_proof_invalidates_selection_even_in_same_second(self, store):
        verify = evidence.verify

        def reopen(*args, **kwargs):
            proof = verify(*args, **kwargs)
            self.timeline.append(dict(event="reopened", id=43, created_at=self.run["created_at"]))
            return proof

        with patch.object(evidence, "verify", side_effect=reopen):
            with self.assertRaises(ValueError):
                evidence.require_ready(self.api, self.pr(), 42)

    def test_fork_without_actions_pr_links_needs_verified_fork_and_exact_marker(self):
        target = replace(self.target, head_repo_id=10)
        self.run.update(pull_requests=[], head_repository={"id": 10})
        stamp_project(target, self.run, self.jobs)
        self.assertTrue(evidence.verify(self.api, target, self.run).passed)
        with self.assertRaises(ValueError):
            evidence.verify(self.api, replace(target, head_repo_id=11), self.run)
        self.assertFalse(evidence.verify(self.api, replace(target, number=99), self.run).passed)
