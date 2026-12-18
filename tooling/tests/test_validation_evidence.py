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
        self.run = dict(id=11, run_attempt=2, repository={"id": 9}, workflow_id=4,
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
        if path in ("actions/runs/11/attempts/2/jobs?per_page=100", "actions/runs/11/attempts/1/jobs?per_page=100"):
            return json.dumps([dict(jobs=self.jobs, total_count=self.total)])
        if path.startswith("contents/"):
            return json.dumps(dict(type="file", sha=self.source if path.endswith(self.target.commit) else "e"*40))
        return json.dumps({
            "actions/runs/11": self.run, "git/commits/" + self.target.commit: self.commit,
            "actions/workflows/ci-ready.yml": dict(id=4, path=evidence.READY, state="active"),
        }[path])

    def observe(self):
        return evidence.verify(self.api, self.target, self.run)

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
