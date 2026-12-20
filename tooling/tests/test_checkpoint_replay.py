"""Offline replay of the original wrappers and the checkpoint policy."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from dataclasses import asdict, replace
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from tooling.tests import checkpoint_candidate as candidate, execution_policy as policy
from tooling.tests.test_auto_continue import NOW, ledger_text, run as agent_run, tasks_text
from tooling.tests.test_execution_policy import READY
from tooling.tests.test_gates import PASSED, gates, run as gate


PHASES = (4, 11, 2)
FOLLOW_UP = "T018"


class Replay:
    """Start at an already published approval; only count events after it."""

    def __init__(self, root):
        self.work = root / "work"
        self.remote = root / "remote.git"
        self.work.mkdir()
        self.seconds = 0
        self.sessions = []
        self.pushes = []
        self.attempts = []
        self.other_commits = 0
        self.pending = []
        self.tasks = self.work / "tasks.md"
        self.git("init", "-q", "-b", "feature")
        self.git("init", "-q", "--bare", "-b", "feature", str(self.remote))
        self.configure_worktree()
        self.phases = []
        first = 1
        for number, size in enumerate(PHASES, 1):
            phase = [f"T{i:03d}" for i in range(first, first + size)]
            self.phases.append(phase)
            self.append_phase(f"Phase {number}", phase)
            first += size
        self.commit("docs(replay): approve tasks Refs #176")
        self.approval = self.git("rev-parse", "HEAD")
        self.git("push", "origin", "HEAD")

    def configure_worktree(self):
        self.git("config", "user.name", "Replay")
        self.git("config", "user.email", "replay@example.com")
        self.git("remote", "add", "origin", str(self.remote))

    def git(self, *args):
        date = f"{1700000000 + self.seconds} +0000"
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        return subprocess.run(["git", *args], cwd=self.work, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def append_phase(self, title, tasks):
        with self.tasks.open("a", encoding="utf-8") as stream:
            stream.write(f"## {title}\n")
            for task in tasks:
                stream.write(f"- [ ] {task} Add result {task}\n")

    def commit(self, subject):
        self.git("add", "-A")
        self.git("commit", "-qm", subject)

    def complete(self, task, *, tick=True):
        self.seconds += 60
        result = self.work / "result.txt"
        with result.open("a", encoding="utf-8") as stream:
            stream.write(f"{task}\n")
        expected = [f"T{i:03d}" for i in range(1, int(task[1:]) + 1)]
        if result.read_text(encoding="utf-8").splitlines() != expected:
            raise AssertionError(f"{task} result mismatch")
        with (self.work / "research.md").open("a", encoding="utf-8") as stream:
            stream.write(f"{task}: ordered results through {task} passed\n")
        if tick:
            text = self.tasks.read_text(encoding="utf-8")
            self.tasks.write_text(text.replace(f"[ ] {task}", f"[X] {task}"), encoding="utf-8")
        self.commit(f"feat(replay): add result ({task}) Refs #176")
        self.attempts.append(task)
        self.pending.append(task)

    def publish(self):
        output = self.git("push", "--porcelain", "origin", "HEAD")
        if any(line.startswith("=\t") for line in output.splitlines()):
            return
        self.pushes.append(tuple(self.pending))
        self.pending.clear()

    def fresh_checkout(self):
        """Simulate a new worker with no local history or timer from the interrupted run."""
        self.work = self.work.parent / "replacement" / self.work.name
        self.work.mkdir(parents=True)
        self.tasks = self.work / "tasks.md"
        self.git("init", "-q", "-b", "feature")
        self.configure_worktree()
        self.git("fetch", "origin", "feature")
        self.git("merge", "--ff-only", "FETCH_HEAD")
        self.pending.clear()

    def ledger(self, reason):
        with (self.work / "gates.md").open("a", encoding="utf-8") as stream:
            stream.write(f"{self.seconds}: {reason}\n")
        self.commit(f"docs(replay): {reason} Refs #176")
        self.other_commits += 1
        self.publish()

    def end_session(self, reason):
        previous = sum(size for size, _ in self.sessions)
        self.sessions.append((self.task_commits - previous, reason))
        self.ledger(reason)

    def baseline(self):
        for phase in self.phases:
            for index, task in enumerate(phase, 1):
                self.complete(task)
                self.publish()
                if index % 10 == 0 and index < len(phase):
                    self.end_session("task limit")
            if phase != self.phases[-1]:
                self.end_session("phase")
        self.append_phase("Phase 4: Convergence", [FOLLOW_UP])
        self.ledger("append follow-up")
        self.end_session("convergence follow-up")
        self.complete(FOLLOW_UP)
        self.publish()
        self.end_session("complete")

    def bounded(self):
        batch = policy.Batch()

        def checkpoint(*events, duration=0):
            nonlocal batch
            # Fresh readings for the same uninterrupted, adequately funded session.
            resources = {}
            for name in ("time", "context", "cost"):
                resource = getattr(READY.capacity, name)
                reading = replace(resource.spent, observed_at=self.seconds, value=3600 - self.seconds)
                resources[name] = replace(resource, live=reading)
            capacity = replace(READY.capacity, now=self.seconds, reserve_seconds=720, **resources)
            final = "completion" in events
            state = replace(READY, capacity=capacity, work_remaining=not final, converged=final)
            publication = batch.publication(self.seconds, duration=duration, events=events)
            decision = policy.decide(replace(state, publish=publication))
            if decision.publish == "due":
                self.publish()
                if self.git(f"--git-dir={self.remote}", "rev-parse", "HEAD") != batch.commits[-1]:
                    raise AssertionError("unconfirmed checkpoint")
                batch = policy.Batch()
                decision = policy.decide(state)
            if decision.next == "complete":
                self.end_session(decision.reason)
            elif not decision.can_work:
                raise AssertionError(decision)

        for phase in [*self.phases, [FOLLOW_UP]]:
            if phase == [FOLLOW_UP]:
                self.append_phase("Phase 4: Convergence", phase)
                self.ledger("append follow-up")
            for task in phase:
                checkpoint(duration=60)
                self.complete(task)
                batch = batch.append(self.git("rev-parse", "HEAD"), self.seconds)
                if task == FOLLOW_UP:
                    checkpoint("phase", "completion")
                elif task == phase[-1]:
                    checkpoint("phase")
                else:
                    checkpoint()

    @property
    def restarts(self):
        return len(self.sessions) - 1

    @property
    def task_commits(self):
        return len(self.attempts)

    @property
    def replayed(self):
        return self.task_commits - len(set(self.attempts))

    @property
    def task_pushes(self):
        return sum(bool(batch) for batch in self.pushes)

    def verify_history(self, case, count):
        """Check each remote commit, not just the final checklist or the event log."""
        remote = f"--git-dir={self.remote}"
        history = self.git(remote, "log", "--reverse", "--format=%H %s", f"{self.approval}..HEAD")
        tasks = []
        for line in history.splitlines():
            sha, subject = line.split(" ", 1)
            if subject.startswith("docs(replay):"):
                continue
            task = f"T{len(tasks) + 1:03d}"
            case.assertEqual(subject, f"feat(replay): add result ({task}) Refs #176")
            diff = self.git(remote, "show", "--format=", "-U0", sha).splitlines()
            ticks = [s for s in diff if s.startswith(("-- [", "+- ["))]
            case.assertEqual(ticks, [f"-- [ ] {task} Add result {task}", f"+- [X] {task} Add result {task}"],
                             f"{task} checkbox")
            case.assertIn(f"+{task}: ordered results through {task} passed", diff)
            case.assertIn(f"+{task}", diff)
            tasks.append(task)
        case.assertEqual(len(tasks), count)
        case.assertEqual(len(history.splitlines()), count + self.other_commits)
        case.assertEqual(tasks, [task for batch in self.pushes for task in batch])


class CheckpointReplayTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.replay = Replay(Path(tmp.name))

    def test_immediate_publication_baseline(self):
        run = self.replay
        run.baseline()
        self.assertEqual(run.seconds, 18 * 60)
        self.assertEqual(run.sessions, [(4, "phase"), (10, "task limit"), (1, "phase"),
                                        (2, "convergence follow-up"), (1, "complete")])
        self.assertEqual(run.restarts, 4)
        self.assertEqual(run.replayed, 0)
        self.assertEqual(run.task_commits, 18)
        self.assertEqual(run.task_pushes, 18)
        # Four pauses, the separately appended follow-up and the final ledger.
        self.assertEqual(run.other_commits, 6)
        self.assertEqual(len(run.pushes) - run.task_pushes, 6)
        run.verify_history(self, 18)

    def test_paired_replay_preserves_trace_with_fewer_pushes_and_pauses(self):
        before = self.replay
        before.baseline()
        with tempfile.TemporaryDirectory() as root:
            after = Replay(Path(root))
            self.assertEqual(after.approval, before.approval)
            after.bounded()
            for run in (before, after):
                run.verify_history(self, 18)
                self.assertEqual((run.seconds, run.task_commits, run.replayed), (1080, 18, 0))
            self.assertEqual([len(batch) for batch in after.pushes if batch], [3, 1, 3, 3, 3, 2, 2, 1])
            self.assertEqual((after.task_pushes, after.other_commits, len(after.pushes)), (8, 2, 10))
            self.assertEqual(after.sessions, [(18, "converged")])
            self.assertLess(len(after.pushes), len(before.pushes))
            self.assertLess(after.restarts, before.restarts)

    def test_only_remote_updates_count_as_publications(self):
        run = self.replay
        run.ledger("handoff")
        run.publish()
        self.assertEqual(run.pushes, [()])
        self.assertEqual(run.task_pushes, 0)

    def test_passing_check_without_task_tick_is_not_traceable(self):
        run = self.replay
        run.complete("T001", tick=False)
        run.publish()
        with self.assertRaisesRegex(AssertionError, "T001 checkbox"):
            run.verify_history(self, 1)


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run = self.run_git = Replay(Path(tmp.name))
        for task in ("T001", "T002", "T003"):
            run.complete(task)
        run.publish()
        self.published = run.git("rev-parse", "HEAD")
        scope = replace(READY.scope, revision=run.approval, feature=run.work.name)
        writer = replace(READY.writer, branch="feature")
        self.state = replace(READY, writer=writer, owner=writer, scope=scope, approval=scope)
        self.session = policy.Session(self.published, self.published, duplicate=False, manual_takeover=False)

    def advance_base(self, path, content="upstream\n"):
        run = self.run_git
        base = run.work.parent / "base"
        if not base.exists():
            run.git("worktree", "add", "-q", "-b", "main", str(base), run.approval)
        target = base / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        run.git("-C", str(base), "add", "-A")
        run.git("-C", str(base), "commit", "-qm", "feat(replay): update base Refs #176")
        run.git("-C", str(base), "push", "origin", "HEAD")
        return run.git("-C", str(base), "rev-parse", "HEAD")

    def pending(self, count=2):
        run = self.run_git
        batch = policy.Batch()
        for i in range(4, 4 + count):
            run.complete(f"T{i:03d}")
            batch = batch.append(run.git("rev-parse", "HEAD"), run.seconds)
        self.session = replace(self.session, intended_tip=batch.commits[-1])
        return batch

    def inspect(self, batch, **changes):
        changes.setdefault("session", self.session)
        state = replace(self.state, **changes)
        return candidate.inspect_checkpoint(self.run_git.work, state, batch)

    def test_rejected_push_and_interruption_replay_only_lost_tasks(self):
        run = self.run_git
        batch = self.pending()
        self.assertEqual(self.inspect(batch).action, "publish")
        remote = f"--git-dir={run.remote}"
        run.git(remote, "config", "receive.hideRefs", "refs/heads/feature")
        with self.assertRaises(subprocess.CalledProcessError):
            run.publish()
        run.git(remote, "config", "--unset", "receive.hideRefs")
        failed = replace(batch, outcome="failed")
        self.assertEqual(self.inspect(failed).action, "retry")
        run.fresh_checkout()
        result = self.inspect(failed)
        self.assertEqual(result.action, "resume")
        self.assertEqual(result.checkpoint.sha, self.published)
        self.assertEqual(result.checkpoint.completed, ("T001", "T002", "T003"))
        self.assertEqual(result.checkpoint.open[:2], ("T004", "T005"))
        for task in result.checkpoint.open[:2]:
            run.complete(task)
        run.publish()
        self.assertEqual(run.replayed, 2)
        run.verify_history(self, 5)

    def test_third_unpublished_commit_is_the_replay_bound(self):
        run = self.run_git
        batch = self.pending(3)
        self.assertEqual(self.inspect(batch).action, "publish")
        run.fresh_checkout()
        result = self.inspect(replace(batch, outcome="unknown"))
        for task in result.checkpoint.open[:3]:
            run.complete(task)
        self.assertEqual(run.replayed, policy.MAX_PENDING)
        run.publish()
        run.verify_history(self, 6)

    def test_lost_acknowledgement_and_competing_advance_never_replay(self):
        run = self.run_git
        batch = replace(self.pending(), outcome="unknown")
        run.publish()
        run.fresh_checkout()
        result = self.inspect(batch)
        self.assertEqual((result.action, result.checkpoint.completed[-1]), ("confirmed", "T005"))
        self.assertEqual(result.checkpoint.open[0], "T006")
        self.assertEqual(run.replayed, 0)
        run.ledger("another writer")
        result = self.inspect(batch)
        self.assertEqual((result.action, result.included), ("yield", True))
        self.assertEqual(result.checkpoint.completed[-1], "T005")
        run.verify_history(self, 5)

    def test_dirty_or_mismatched_batch_and_missing_history_block_publication(self):
        run = self.run_git
        batch = self.pending()
        bad = replace(batch, commits=batch.commits[1:])
        self.assertEqual(self.inspect(bad).action, "stop")
        (run.work / "unfinished").write_text("partial", encoding="utf-8")
        result = self.inspect(batch)
        self.assertEqual((result.action, result.checkpoint.completed[-1]), ("stop", "T003"))
        self.assertTrue(result.unfinished)
        run.git("add", "unfinished")
        self.assertEqual(self.inspect(batch).action, "stop")
        run.git("remote", "remove", "origin")
        result = self.inspect(batch)
        self.assertEqual((result.action, result.checkpoint), ("stop", None))

    def test_extra_commit_or_reopened_task_cannot_be_published_as_the_same_batch(self):
        run = self.run_git
        batch = self.pending()
        run.tasks.write_text(run.tasks.read_text().replace("[X] T005", "[ ] T005"))
        run.commit("docs(replay): reopen T005 Refs #176")
        self.assertEqual(self.inspect(batch).action, "stop")
        self.session = replace(self.session, intended_tip=run.git("rev-parse", "HEAD"))
        self.assertEqual(self.inspect(batch).action, "stop")

    def test_duplicate_takeover_and_stale_writer_yield_without_writing(self):
        batch = self.pending()
        for override in (dict(duplicate=True), dict(manual_takeover=True), dict(duplicate=None)):
            with self.subTest(override=override):
                session = replace(self.session, **override)
                self.assertEqual(self.inspect(batch, session=session).action, "yield")
        for override in (dict(owner=None), dict(writer=replace(self.state.writer, session="other")),
                         dict(triage_busy=True), dict(hold=True), dict(approval=None)):
            self.assertEqual(self.inspect(batch, **override).action, "yield")
        run = self.run_git
        run.git("push", "origin", f"{batch.commits[0]}:refs/heads/feature")
        result = self.inspect(batch)
        self.assertEqual((result.action, result.included), ("yield", False))
        self.assertEqual(result.checkpoint.completed[-1], "T004")
        self.assertEqual(run.git("rev-parse", "HEAD"), batch.commits[-1])
        self.assertEqual(run.git(f"--git-dir={run.remote}", "rev-parse", "HEAD"), batch.commits[0])

    def test_unavailable_start_invalid_tip_and_ambiguous_task_history_stop(self):
        batch = self.pending()
        for field, value in (("start_revision", "0" * 40), ("expected_head", "HEAD"),
                             ("intended_tip", "--all"), ("intended_tip", batch.commits[0])):
            session = replace(self.session, **{field: value})
            self.assertEqual(self.inspect(batch, session=session).action, "stop")
        run = self.run_git
        run.append_phase("Duplicate task", ["T001"])
        run.ledger("ambiguous")
        result = self.inspect(batch)
        self.assertEqual((result.action, result.checkpoint), ("stop", None))

    def preflight(self, *args, **environment):
        run = self.run_git
        state = replace(self.state, session=self.session)
        env = {"SDD_SESSION_ID": "run-1", **environment}
        with chdir(run.work), patch.object(gates, "RUNTIME_DIR", run.work.parent / ".runtime"), \
                patch.dict(os.environ, env, clear=True):
            _, out = budget("--feature-dir", str(run.work), "--format", "json",
                            "--event", *args, execution=state)
        return json.loads(out)

    def add_ledger(self):
        run = self.run_git
        feature = ("--feature-dir", str(run.work))
        with chdir(run.work):
            gate("init", *feature, "--issue", "176")
            gate("set", *feature, *PASSED[:5], "approved_by=maintainer", "implement=in-progress")
            (run.work / "spec.md").touch()
            run.commit("docs(replay): record test approval Refs #176")

    def prepare_boundary(self):
        self.add_ledger()
        run = self.run_git
        run.publish()
        self.session = replace(self.session, expected_head=run.git("rev-parse", "HEAD"))
        scope = self.state.scope
        capacity = self.state.capacity
        resources = {}
        for name in ("time", "context", "cost"):
            resource = getattr(capacity, name)
            resources[name] = replace(resource, bound=replace(resource.bound, scope=scope),
                                      spent=replace(resource.spent, scope=scope),
                                      remaining=replace(resource.remaining, scope=scope))
        capacity = replace(capacity, usage=replace(capacity.usage, scope=scope), **resources)
        base = policy.BasePolicy("main", ("lib/", "lockfile"), False, False, self.session.expected_head)
        self.state = replace(self.state, capacity=capacity, base=base)

    def test_resume_cannot_bypass_reserve_or_open_a_new_batch_over_pending_work(self):
        self.prepare_boundary()
        self.advance_base("notes")
        self.assertFalse(self.preflight("resume")["stop"])
        self.assertEqual(self.preflight("resume", SDD_SESSION_START="1000000")["next"], "handoff")
        self.pending(1)
        self.assertTrue(self.preflight("resume")["stop"])

    def test_preflight_confirms_only_after_verified_remote_inclusion(self):
        self.add_ledger()
        batch = self.pending(1)
        due = self.preflight("phase", "--pending", batch.commits[0])
        self.assertEqual((due["publish"], due["recovery"]["action"]), ("due", "publish"))
        early = self.preflight("confirmed")
        self.assertEqual((early["stop"], early["publish"]), (True, "reconcile"))
        self.assertEqual(self.preflight("before")["pending"], 1)
        self.run_git.publish()
        confirmed = self.preflight("confirmed")
        self.assertEqual((confirmed["publish"], confirmed["pending"]), ("none", 0))
        self.assertEqual(confirmed["recovery"]["checkpoint"]["completed"][-1], "T004")

    def test_reordered_ticks_and_ledger_only_commit_keep_the_last_published_id(self):
        run = self.run_git
        for task in ("T010", "T005"):
            run.tasks.write_text(run.tasks.read_text().replace(f"[ ] {task}", f"[X] {task}"))
            run.commit(f"feat(replay): complete ({task}) Refs #176")
        run.ledger("handoff")
        self.session = replace(self.session, expected_head=run.git("rev-parse", "HEAD"))
        result = self.inspect(policy.Batch())
        self.assertEqual((result.action, result.checkpoint.completed[-2:]), ("resume", ("T010", "T005")))
        self.assertEqual(result.checkpoint.open[0], "T004")

    def test_resume_and_handoff_ignore_unrelated_drift_but_refetch_for_dependencies(self):
        self.prepare_boundary()
        run = self.run_git
        first = self.advance_base("library/unrelated")
        for event in ("resume", "handoff"):
            data = self.preflight(event)
            self.assertEqual((data["stop"], data["base"]["action"], data["base"]["sha"]),
                             (event == "handoff", "skip", first))
        second = self.advance_base("lib/source")
        for event in ("resume", "handoff"):
            data = self.preflight(event)
            self.assertTrue(data["stop"])
            self.assertEqual((data["base"]["action"], data["base"]["sha"], data["reason"]),
                             ("integrate", second, "affected dependency"))
            self.assertTrue(data["base"]["recheck"])
        self.assertEqual(run.git("rev-parse", "HEAD"), self.session.expected_head)
        self.assertEqual(run.git("status", "--porcelain"), "")

    def test_conflicts_freshness_and_final_policy_are_separate_reasons(self):
        self.prepare_boundary()
        self.advance_base("notes")
        original = self.state.base
        for flag, reason in (("require_fresh", "required freshness"), ("final", "final policy")):
            self.state = replace(self.state, base=replace(original, **{flag: True}))
            for event in ("resume", "handoff"):
                data = self.preflight(event)
                self.assertEqual((data["base"]["action"], data["reason"]), ("integrate", reason))
        self.state = replace(self.state, base=original)
        self.advance_base("result.txt", "conflicts with the task results\n")
        for event in ("resume", "handoff"):
            data = self.preflight(event)
            self.assertEqual((data["base"]["action"], data["reason"]), ("integrate", "merge conflict"))
        self.assertEqual(self.run_git.git("status", "--porcelain"), "")

    def test_unknown_impact_or_unavailable_base_stops_without_integrating(self):
        self.prepare_boundary()
        self.advance_base("notes")
        original = self.state.base
        for change in (dict(dependencies=None), dict(dependencies=("../lib",)), dict(require_fresh=None),
                       dict(branch="missing"), dict(branch="main:other"), dict(validated_revision="HEAD")):
            with self.subTest(change=change):
                self.state = replace(self.state, base=replace(original, **change))
                data = self.preflight("handoff")
                self.assertEqual((data["stop"], data["next"], data["base"]["action"]), (True, "human", "stop"))
        self.assertEqual(self.run_git.git("rev-parse", "HEAD"), self.session.expected_head)

    def test_integration_and_both_dependency_changes_need_fresh_checks(self):
        self.prepare_boundary()
        run = self.run_git
        sha = self.advance_base("lockfile")
        self.assertEqual(self.preflight("resume")["base"]["action"], "integrate")
        self.assertTrue(self.preflight("before")["stop"])
        run.git("merge", "--no-edit", sha)
        run.publish()
        self.session = replace(self.session, expected_head=run.git("rev-parse", "HEAD"))
        data = self.preflight("handoff")
        self.assertEqual((data["stop"], data["base"]["action"]), (True, "recheck"))
        self.assertTrue(self.preflight("before")["stop"])
        checked = replace(self.state.base, validated_revision=self.session.expected_head)
        self.state = replace(self.state, base=checked)
        self.assertEqual(self.preflight("handoff")["base"]["action"], "skip")
        self.assertFalse(self.preflight("before")["stop"])
        for change in ("local", "shared"):
            self.state = replace(self.state, base=replace(checked, dependency_change=change))
            data = self.preflight("before", "--duration-seconds", "1")
            self.assertEqual((data["stop"], data["base"]["action"], data["publish"]), (True, "recheck", "none"))
        self.state = replace(self.state, base=checked)
        self.assertFalse(self.preflight("before")["stop"])

    def test_reserve_hook_does_not_order_an_unconditional_merge(self):
        self.prepare_boundary()
        self.advance_base("unrelated")
        self.preflight("handoff")
        env = {"SDD_SESSION_ID": "run-1", "SDD_SESSION_START": "1000000"}
        with patch.object(gates, "RUNTIME_DIR", self.run_git.work.parent / ".runtime"), \
                patch.object(gates.tempfile, "gettempdir", return_value=str(self.run_git.work.parent)), \
                patch.dict(os.environ, env, clear=True), patch.object(gates.sys, "stdin", None):
            code, output = budget("--format", "hook")
        self.assertEqual(code, 0)
        notice = json.loads(output)["additionalContext"]
        self.assertIn("check base freshness", notice)
        self.assertNotIn("merge the default branch", notice)

    def test_current_base_does_not_hide_unchecked_local_dependency_commit(self):
        self.prepare_boundary()
        run = self.run_git
        run.git("push", "origin", f"{run.approval}:refs/heads/main")
        (run.work / "lockfile").touch()
        run.commit("build(replay): update local dependency Refs #176")
        run.publish()
        self.session = replace(self.session, expected_head=run.git("rev-parse", "HEAD"))
        data = self.preflight("resume")
        self.assertEqual((data["stop"], data["base"]["action"]), (True, "recheck"))

    def test_rechecked_local_dependency_preserves_batch_until_shared_change(self):
        self.prepare_boundary()
        self.advance_base("unrelated")
        self.assertFalse(self.preflight("resume")["stop"])
        batch = self.pending(1)
        commit = self.preflight("commit", "--pending", batch.commits[0])
        self.assertEqual((commit["stop"], commit["publish"], commit["pending"]), (True, "none", 1))
        before = ("before", "--duration-seconds", "1")
        self.assertFalse(self.preflight(*before, "--event", "local-dependency")["stop"])
        original = self.state
        self.state = replace(original, base=replace(original.base, dependency_change="local"))
        data = self.preflight(*before)
        self.assertEqual((data["stop"], data["publish"], data["pending"]), (True, "none", 1))
        self.state = original
        data = self.preflight(*before)
        self.assertEqual((data["stop"], data["publish"], data["pending"]), (False, "none", 1))
        data = self.preflight(*before, "--event", "shared-state")
        self.assertEqual((data["stop"], data["publish"], data["pending"]), (True, "due", 1))


def budget(*argv, execution=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature-dir")
    parser.add_argument("--event", action="append", default=[])
    parser.add_argument("--pending", action="append", default=[])
    parser.add_argument("--duration-seconds", type=int)
    parser.add_argument("--outcome", default="pending")
    parser.add_argument("--format")
    args = parser.parse_args(argv)
    session = os.environ["SDD_SESSION_ID"]
    timer = gates.session_budget(os.environ, gates.time.time())
    if args.format == "hook":
        reminder = candidate.hook_notice(gates.RUNTIME_DIR, session, timer)
        return 0, json.dumps({"additionalContext": reminder})
    try:
        result = candidate.preflight(args, session, timer, execution, gates.RUNTIME_DIR)
    except ValueError as error:
        result = {"stop": True, "reason": str(error)}
    out = json.dumps(result) if args.format == "json" else " ".join(f"{k}={v}" for k, v in result.items())
    return int(result["stop"]), out


class TimerTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
        self.enterContext(chdir(root))
        self.dir = root / "042-photo-albums"
        self.dir.mkdir()
        self.enterContext(patch.object(gates, "RUNTIME_DIR", root / ".runtime"))
        gate("init", "--feature-dir", str(self.dir))
        (self.dir / "spec.md").touch()

    def hook(self, minutes, tool="bash", environ=None):
        with patch.dict(os.environ, environ, clear=True), patch.object(gates.time, "time", return_value=1000000 + minutes * 60):
            return json.loads(budget("--format", "hook")[1])["additionalContext"]

    def test_cross_phase_candidates_include_followups(self):
        (self.dir / "tasks.md").write_text("## First\n- [X] T001 a\n- [ ] T003 b\n"
                                           "## Convergence\n- [ ] T009 gap\n- [X] T010 fixed\n- [ ] T008 follow-up\n")
        progress = candidate.task_progress(self.dir)
        self.assertEqual(progress["scope"], ["T003", "T009", "T008"])
        self.assertEqual((progress["phase_open"], progress["done"]), (1, 2))

    def execution(self):
        (self.dir / 'tasks.md').write_text('## First\n- [ ] T001 task\n')
        gate("set", "--feature-dir", str(self.dir), *PASSED[:6], "implement=in-progress")
        scope = replace(READY.scope, feature=self.dir.name, human="octocat")
        capacity = READY.capacity
        resources = {}
        for name in ("time", "cost", "context"):
            resource = getattr(capacity, name)
            resources[name] = replace(resource, bound=replace(resource.bound, scope=scope),
                                      spent=replace(resource.spent, scope=scope),
                                      remaining=replace(resource.remaining, scope=scope))
        capacity = replace(capacity, usage=replace(capacity.usage, scope=scope), **resources)
        return replace(READY, scope=scope, approval=scope, capacity=capacity)

    def preflight(self, execution, now, *args, fmt="json"):
        with patch.object(gates.time, "monotonic", return_value=now), \
                patch.dict(os.environ, {"SDD_SESSION_ID": "run-1"}, clear=True):
            code, out = budget("--feature-dir", str(self.dir), "--format", fmt, *args, execution=execution)
        return code, json.loads(out) if fmt == "json" else out

    def test_execution_timer_preflight_and_hook_share_a_deadline(self):
        state = self.execution()
        first = ("--pending", "a" * 40)
        both = (*first, "--pending", "b" * 40)
        self.assertEqual(self.preflight(state, 0, "--event", "before")[0], 0)
        code, data = self.preflight(state, 720, "--event", "commit", *first)
        self.assertEqual((code, data["publish"], data["next"], data["pending"]), (1, "none", "handoff", 1))
        code, data = self.preflight(state, 1260, "--event", "commit", *both)
        self.assertEqual((code, data["seconds_left"]), (1, 60))
        env = {"SDD_SESSION_ID": "run-1"}
        with patch.object(gates.time, "monotonic", return_value=1319):
            self.assertEqual(self.hook(0, environ=env), "")
        with patch.object(gates.time, "monotonic", return_value=1320):
            notice = self.hook(0, environ=env)
            self.assertIn("publish=due", notice)
            self.assertIn("actor=agent", notice)
            self.assertEqual(self.hook(0, environ={"SDD_SESSION_ID": "other"}), "")
        code, data = self.preflight(state, 1320, "--event", "before", *both, "--duration-seconds", "0")
        self.assertEqual((code, data["publish"], data["next"], data["actor"]), (1, "due", "work", "agent"))
        code, text = self.preflight(state, 1320, "--event", "before", *both, fmt="text")
        self.assertEqual(code, 1)
        for key in ("publish", "next", "actor", "reason"):
            self.assertIn(f"{key}={data[key]}", text)

    def test_preflight_blocks_before_long_actions_and_on_unverified_evidence(self):
        state = self.execution()
        pending = ("--pending", "a" * 40)
        self.preflight(state, 0, "--event", "before")
        self.preflight(state, 1, "--event", "commit", *pending)
        self.assertEqual(self.preflight(state, 541, "--event", "before", "--event", "test",
                                        *pending, "--duration-seconds", "59")[0], 0)
        for extra in (("--duration-seconds", "60"), (), ("--event", "shared-state", "--duration-seconds", "1")):
            code, data = self.preflight(state, 541, "--event", "before", *pending, *extra)
            self.assertEqual((code, data["publish"]), (1, "due"))
        code, data = self.preflight(None, 542, "--event", "before")
        self.assertEqual((code, data["next"]), (1, "human"))
        gate("set", "--feature-dir", str(self.dir), "awaiting=human")
        code, data = self.preflight(state, 543, "--event", "before")
        self.assertEqual((code, data["reason"]), (1, "human hold"))

    def test_unavailable_timer_never_gives_a_pending_commit_a_fresh_window(self):
        state = self.execution()
        args = ("--event", "before", "--pending", "a" * 40, "--duration-seconds", "1")
        code, data = self.preflight(state, 100, *args)
        self.assertEqual((code, data["publish"]), (1, "due"))
        timer, = gates.RUNTIME_DIR.glob("checkpoint-*.json")
        timer.write_text("not json", encoding="utf-8")
        self.assertIn("checkpoint", self.hook(0, environ={"SDD_SESSION_ID": "run-1"}))
        code, data = self.preflight(state, 101, *args)
        self.assertEqual((code, data["publish"]), (1, "due"))
        timer.unlink()
        self.assertEqual(self.preflight(state, 102, *args)[1]["publish"], "due")
        self.assertEqual(self.preflight(state, 103, "--event", "phase")[1]["publish"], "due")

    def test_failed_checkpoint_stays_frozen_through_a_push_notice(self):
        state = self.execution()
        self.preflight(state, 0, "--event", "before")
        self.preflight(state, 1, "--event", "commit", "--pending", "a" * 40)
        code, data = self.preflight(state, 2, "--event", "before", "--outcome", "unknown")
        self.assertEqual((code, data["publish"], data["pending"]), (1, "reconcile", 1))
        self.assertIn("publish=reconcile", self.hook(0, "report_progress", {"SDD_SESSION_ID": "run-1"}))
        self.assertEqual(self.preflight(replace(state, hold=True), 3, "--event", "confirmed")[0], 1)
        self.assertEqual(self.preflight(state, 3, "--event", "before")[1]["publish"], "reconcile")
        code, data = self.preflight(state, 4, "--event", "confirmed")
        self.assertEqual((code, data["pending"], data["next"]), (1, 0, "handoff"))
        self.assertEqual(self.hook(0, environ={"SDD_SESSION_ID": "run-1"}), "")

    def test_preflight_cannot_clear_blockers_from_the_snapshot(self):
        state = self.execution()
        for count in (-1, None, False, 5):
            with self.subTest(count=count):
                code, data = self.preflight(replace(state, gap_passes=count), 0, "--event", "before")
                self.assertEqual((code, data["next"]), (1, "human"))
        for publication in ("due", "reconcile", "invalid"):
            with self.subTest(publication=publication):
                code, data = self.preflight(replace(state, publish=publication), 0, "--event", "confirmed")
                self.assertEqual(code, 1)
                self.assertNotEqual(data["publish"], "due", "no empty push")

    def test_pending_work_is_due_when_capacity_requires_a_human(self):
        state = self.execution()
        self.preflight(state, 0, "--event", "before")
        self.preflight(state, 1, "--event", "commit", "--pending", "a" * 40)
        code, data = self.preflight(replace(state, capacity=None), 2, "--event", "before",
                                    "--duration-seconds", "1")
        self.assertEqual((code, data["publish"], data["next"]), (1, "due", "human"))
        self.assertIn("publish=due next=human", self.hook(0, environ={"SDD_SESSION_ID": "run-1"}))

    def test_open_questions_or_failed_validation_suppress_publication(self):
        for change in (dict(questions_open=True), dict(validated=False)):
            with self.subTest(change=change):
                state = self.execution()
                self.preflight(state, 0, "--event", "before")
                self.preflight(state, 1, "--event", "commit", "--pending", "a" * 40)
                code, data = self.preflight(replace(state, **change), 2, "--event", "before",
                                            "--duration-seconds", "1")
                self.assertEqual((code, data["publish"], data["next"]), (1, "none", "human"))

    def test_third_commit_and_phase_flush_resume_only_after_confirmation(self):
        state = self.execution()
        self.preflight(state, 0, "--event", "before")
        pending = []
        for i in range(1, 4):
            pending.extend(("--pending", str(i) * 40))
            code, data = self.preflight(state, i, "--event", "commit", *pending)
            self.assertEqual((code, data["pending"], data["publish"]), (1, i, "due" if i == 3 else "none"))
        self.assertEqual(self.preflight(state, 4, "--event", "confirmed")[1]["pending"], 0)
        code, data = self.preflight(state, 5, "--event", "commit", "--event", "phase", "--pending", "d" * 40)
        self.assertEqual((code, data["publish"]), (1, "due"))
        self.assertEqual(self.preflight(state, 6, "--event", "before", "--duration-seconds", "1")[0], 1)
        self.assertEqual(self.preflight(state, 7, "--event", "confirmed")[1]["next"], "handoff")
        self.assertEqual(self.preflight(state, 8, "--event", "before", "--duration-seconds", "1")[0], 0)

    def test_unwritable_timer_and_invalid_durations_do_not_allow_work(self):
        state = self.execution()
        self.preflight(state, 0, "--event", "before")
        with patch.object(gates.os, "replace", side_effect=OSError):
            code, data = self.preflight(state, 1, "--event", "commit", "--pending", "a" * 40)
        self.assertEqual((code, data["publish"]), (1, "due"))
        self.assertEqual(len(list(gates.RUNTIME_DIR.iterdir())), 1)
        self.assertEqual(self.preflight(state, 2, "--event", "before", "--duration-seconds", "-1")[0], 1)
        self.assertEqual(self.preflight(state, 3, "--event", "before", "--duration-seconds", "81")[0], 1)

    def test_execution_preserves_reserve_notices_and_stops_before_crossing_reserve(self):
        state = self.execution()
        env = {"SDD_SESSION_ID": "run-1", "SDD_SESSION_START": "1000000"}
        self.preflight(state, 0, "--event", "before")
        self.preflight(state, 1, "--event", "commit", "--pending", "a" * 40)
        with patch.dict(os.environ, env, clear=True), patch.object(gates.time, "time", return_value=1_000_000 + 46 * 60), \
                patch.object(gates.time, "monotonic", return_value=2):
            code, out = budget("--feature-dir", str(self.dir), "--event", "before",
                            "--duration-seconds", "61", "--format", "json", execution=state)
        data = json.loads(out)
        self.assertEqual((code, data["publish"], data["next"], data["reason"]),
                         (1, "due", "handoff", "shutdown reserve"))
        notice = self.hook(50, environ=env)
        self.assertIn("under the 12-minute reserve", notice)
        self.assertIn("publish=due", notice)

    def test_execution_blocks_open_questions_and_wrong_writer_without_replacing_timer(self):
        state = self.execution()
        self.preflight(state, 0, "--event", "before")
        self.preflight(state, 1, "--event", "commit", "--pending", "a" * 40)
        other = replace(state, writer=replace(state.writer, session="other"))
        code, data = self.preflight(other, 2, "--event", "confirmed")
        self.assertEqual((code, data["reason"]), (1, "writer not verified"))
        (self.dir / "questions.md").write_text("---\nstatus: open\n---\n", encoding="utf-8")
        code, data = self.preflight(state, 3, "--event", "before", "--duration-seconds", "1")
        self.assertEqual((code, data["reason"], data["pending"]), (1, "open questions", 1))


SESSION_BOUNDS = ('SDD capacity: {"time":["seconds",3600,72000],"context":["tokens",100,2000],'
                  '"cost":["units",10,200]}')


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.directory = "specs/042-x"
        self.pending, self.approved, self.completed, self.head = (s * 40 for s in "abcd")
        self.pr = {"number": 14, "state": "open", "head": {"ref": "copilot/x", "sha": self.head,
                                                           "repo": {"full_name": "o/r"}}}
        self.runs = [dict(agent_run(7), head_sha=self.pending, head_branch="copilot/x")]
        self.comments = [{"user": {"login": "owner", "type": "User"}, "id": 12,
                          "created_at": "2026-12-10T11:01:00Z", "body": "@copilot approve " + self.pending}]
        self.gates = ledger_text().replace("approval: approved", "approval: approved\napproved_by: owner\n"
                                          "analyze: passed\nclarify: passed\nplan: done\ntasks: done")
        self.plan = 'SDD capacity: {"time":["seconds",3600,7200],"cost":["units",10,20],"context":["tokens",100,200]}'
        self.check = "| T001 | verify | ordered output | in order | pass |\n"
        self.files = {
            self.pending: {"gates.md": ledger_text(approval="pending"), "tasks.md": tasks_text(0, 2),
                           "plan.md": self.plan, "spec.md": "FR-001: Order results", "research.md": "## Checks\n"},
            self.approved: {"gates.md": self.gates},
            self.completed: {"tasks.md": tasks_text(1, 2), "research.md": "## Checks\n" + self.check},
            self.head: {"gates.md": self.gates + "- 2026-12-10 — approved for implementation again\n"},
        }


    def snapshot(self, runtime=None):
        def commit(sha):
            index = list(self.files).index(sha)
            names = {f"{self.directory}/{name}" for name in self.files[sha]}
            if "tasks.md" in self.files[sha] and index:
                names.add("lib.py")
            task = self.files[sha].get("tasks.md", "").count("[X]")
            return list(self.files)[index-1], f"feat(x): order output (T{task:03d}) Refs #42", names, "2026-12-10T11:02:00Z"

        def read(sha, name):
            for ref in reversed(list(self.files)[:list(self.files).index(sha) + 1]):
                if name in self.files[ref]:
                    return self.files[ref][name]
            raise ValueError("missing history")

        history = candidate.published_history(self.directory, self.pr["head"]["sha"], commit, read)
        return candidate.execution_evidence("o/r", self.pr, self.directory, self.runs, self.comments,
                                            lambda c: c["user"]["login"] == "owner", NOW, history, runtime=runtime)

    def test_pins_history_to_real_transition_and_counts_legacy_requests_after_takeover(self):
        evidence = self.snapshot()
        self.assertEqual(evidence["progress"], "verified")
        state = evidence["state"]
        self.assertEqual(state.approval.revision, self.approved)
        self.assertEqual(state.capacity.usage.consumed(), (0, 1))
        self.assertIn("requirement unknown", state.capacity.blocker(state.scope, state.writer, restart=True))
        self.assertEqual(asdict(evidence["checkpoint"])["completed"], ("T001",))
        self.runs.append(dict(agent_run(8, at="2026-12-10T11:35:00Z"), head_sha=self.completed, head_branch="copilot/x"))
        self.assertEqual(self.snapshot()["progress"], "stall")
        self.comments.append(dict(self.comments[0], id=13, created_at="2026-12-10T11:30:00Z",
                                  body="<!-- sdd-auto-continue:relay after=7 approval=1 session=1 tasks=1 passes=0 -->"))
        evidence = self.snapshot()
        self.assertEqual(evidence["state"].capacity.usage.consumed(), (1, 2))
        self.assertEqual(evidence["progress"], "stall")

    def test_rerun_attempt_cannot_claim_progress_published_by_an_earlier_attempt(self):
        self.assertEqual(self.snapshot()["progress"], "verified")
        self.runs[-1] = dict(self.runs[-1], run_attempt=2)
        self.assertEqual(self.snapshot()["progress"], "unknown")

    def test_drift_missing_history_or_untrusted_approval_cannot_supply_evidence(self):
        original = self.files[self.head]
        for change in ({"plan.md": "SDD capacity: {}"}, {"spec.md": "changed"},
                       {"tasks.md": tasks_text(1, 2).replace("task", "edit")}, {"research.md": "changed"}):
            self.files[self.head] = change
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.snapshot()
        self.files[self.head] = original
        self.runs[0]["head_sha"] = "e" * 40
        with self.assertRaises(ValueError):
            self.snapshot()
        self.runs[0]["head_sha"] = self.pending
        self.comments[0]["user"]["login"] = "stranger"
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_missing_capacity_and_unverified_research_are_not_progress_authority(self):
        self.files[self.pending]["plan.md"] = "No capacity bounds"
        self.files[self.completed]["research.md"] = "## Checks\n"
        evidence = self.snapshot()
        self.assertEqual(evidence["progress"], "stall")
        self.assertIsNone(evidence["state"].capacity.time)
        self.files[self.head] = {"tasks.md": tasks_text(1, 2) + "- [ ] T003 fix per FR-099\n",
                                 "research.md": "## Checks\n| T003 | run | expected | missing | fail | FR-099 |\n"}
        with self.assertRaises(ValueError):
            self.snapshot()


    def test_edited_approval_cannot_supply_evidence(self):
        self.comments[0]["updated_at"] = "2026-12-10T11:02:00Z"
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_approved_limits_alone_do_not_establish_demand_or_allowance(self):
        evidence = self.snapshot()
        state = evidence["state"]
        self.assertIsNone(state.capacity.time.needed)
        self.assertIn("time capacity requirement unknown", state.capacity.blocker(state.scope, state.writer, restart=True))
        details = candidate.execution_details(evidence["checkpoint"], state.capacity, evidence["usage"])
        self.assertEqual(details["capacity"], "time: unknown, context: unknown, cost: unknown")

    def test_partial_readings_retain_confirmed_values_without_synthetic_bounds(self):
        evidence = self.snapshot()
        scope, usage = evidence["state"].scope, evidence["usage"]
        reading = policy.Reading("seconds", 800, int(NOW.timestamp()), "7", True, scope)
        runtime = {"time": policy.Resource("seconds", 80, live=reading),
                   "cost": policy.Resource("credits", 1, bound=policy.Bound(scope, "credits", 5, 100))}
        cap = candidate._capacity(scope, usage, "", "", NOW, runtime=runtime)
        writer = evidence["state"].writer
        self.assertIn("context", cap.blocker(scope, writer, restart=False))
        self.assertIsNone(cap.cost.bound)
        details = candidate.execution_details(evidence["checkpoint"], cap, usage, writer=writer)
        self.assertEqual(details["capacity"], "time: 800 seconds, context: unknown, cost: unknown")

    def test_ambiguous_approved_limits_cannot_supply_fallback(self):
        state = self.snapshot()["state"]
        limit = '"cost":["credits",1,2]'
        for plan in (f'SDD capacity: {{{limit},{limit}}}', f'SDD capacity: {{{limit}}}\n' * 2,
                     'SDD capacity: {'):
            with self.subTest(plan=plan):
                cap = candidate._capacity(state.scope, state.capacity.usage, plan, "", NOW)
                self.assertIsNone(cap.cost)

    def test_history_matches_pinned_local_reader(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        feature = root / self.directory
        feature.mkdir(parents=True)

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

        git("init", "-q", "-b", "copilot/x")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        revisions = {}
        for ref, files in self.files.items():
            for name, content in files.items():
                (feature / name).write_text(content, encoding="utf-8")
            if ref == self.completed:
                (root / "lib.py").write_text("result = 1\n")
            git("add", "-A")
            with patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2026-12-10T11:02:00Z"}):
                git("commit", "-qm", "feat(x): order output (T001) Refs #42")
            revisions[git("rev-parse", "HEAD")] = files
        self.files = revisions
        self.pending, self.approved, self.completed, self.head = revisions
        self.pr["head"]["sha"] = self.head
        self.runs[0]["head_sha"] = self.pending
        self.comments[0]["body"] = "@copilot approve " + self.pending
        remote = self.snapshot()
        (feature / "tasks.md").write_text("unpublished local edits")
        local = candidate.local_history(feature, self.head)
        self.assertEqual(local["approval"], remote["state"].scope.revision)
        self.assertEqual(local["steps"][-1].checked, remote["checkpoint"].completed)
        self.assertEqual(policy.progress(local["steps"], "42", local["approval"],
                                         local["approval"], local["approval"]), remote["progress"])
        with self.assertRaises(ValueError):
            candidate.local_history(feature, "--all")

    def test_checkpoint_distinguishes_none_from_unknown_and_escapes_units(self):
        evidence = self.snapshot()
        cap = evidence["state"].capacity
        cap = replace(cap, cost=replace(cap.cost, unit="| @mention\n<!-- sdd-status:end -->"))
        empty = replace(evidence["checkpoint"], completed=())
        details = candidate.execution_details(empty, cap, evidence["usage"])
        self.assertEqual(details["published"], "none")
        self.assertNotIn("@mention", str(details))
        unknown = candidate.execution_details()
        for key in ("published", "remaining", "restarts", "capacity", "unfinished"):
            self.assertEqual(unknown[key], "unknown")
        rows = candidate.execution_rows("| Converge loop | pending | |", details)
        self.assertIn("Automatic restarts: 0/16", rows)
        self.assertIn("replay: at most 3 completed tasks; unfinished: unknown", rows)

    def test_reconstructs_sixteen_productive_handoffs_from_published_records(self):
        self.files.pop(self.head)
        self.files.pop(self.completed)
        self.files[self.pending].update({"tasks.md": tasks_text(0, 18), "plan.md": SESSION_BOUNDS})
        research = "## Checks\n"
        for n in range(1, 18):
            head = f"{n:040x}"
            self.pr["head"]["sha"] = head
            research += self.check.replace("T001", f"T{n:03d}")
            self.files[head] = {"tasks.md": tasks_text(n, 18), "research.md": research}
            evidence = self.snapshot()
            self.assertEqual(evidence["usage"].consumed(), (n - 1, n))
            self.assertEqual(evidence["progress"], "verified")
            state = evidence["state"]
            reason = state.capacity.blocker(state.scope, state.writer, restart=True)
            self.assertEqual(reason, "automatic restart limit reached" if n == 17 else "time capacity requirement unknown")
            runtime = {}
            for name in ("time", "context", "cost"):
                bound = getattr(state.capacity, name).bound
                spent = policy.Reading(bound.unit, 0, int(NOW.timestamp()), state.writer.session, True, state.scope)
                runtime[name] = policy.Resource(bound.unit, 10, spent=spent,
                                                remaining=replace(spent, value=bound.total - (n - 1) * bound.per_session))
            funded = self.snapshot(runtime)["state"]
            self.assertEqual(funded.capacity.blocker(funded.scope, funded.writer, restart=True),
                             "automatic restart limit reached" if n == 17 else "")
            if n < 17:
                body = (f"<!-- sdd-auto-continue:relay after={6+n} approval=1 session={n} "
                        f"tasks={n} passes=0 approved={self.approved} head={head} -->")
                self.comments.append(dict(self.comments[0], body=body, id=12 + n,
                                          created_at=f"2026-12-10T11:{2*n+1:02d}:00Z"))
                self.runs.append(dict(agent_run(7 + n, at=f"2026-12-10T11:{2*n+2:02d}:00Z"),
                                      head_sha=head, head_branch="copilot/x"))


class RecordedFixture(unittest.TestCase):
    """Recorded responses are independent of the local caller and the approved Git objects."""

    def setUp(self):
        self.repo = repo = Replay(Path(self.enterContext(tempfile.TemporaryDirectory())))
        self.feature = repo.work / "specs/042-x"
        self.feature.mkdir(parents=True)
        self.write("plan.md", "For #42 the approved dependency paths are `lib/` and `lockfile`. Read them.\n")
        self.write("spec.md", "FR-001: Order results\n")
        self.write("tasks.md", tasks_text(0, 2))
        self.write("gates.md", ledger_text(approval="pending"))
        self.write("research.md", "## Checks\n")
        (repo.work / "lockfile").write_text("dependency\n")
        repo.commit("docs(x): request approval Refs #42")
        parent = repo.git("rev-parse", "HEAD")
        repo.git("push", "origin", "HEAD:main")
        self.write("gates.md", ledger_text().replace("approval: approved", "approval: approved\n"
                   "approved_by: owner\nanalyze: passed\nclarify: passed\nplan: done\ntasks: done\n"
                   "clarify_rounds: 2\nanalyze_passes: 3\naccepted_risks: 0"))
        repo.commit("docs(x): record approval Refs #42")
        repo.publish()
        self.head = head = repo.git("rev-parse", "HEAD")
        self.caller = dict(repo="o/r", pr=14, branch="feature", actor="Copilot", run=7, attempt=1, job=9)
        self.required = {"Harness": "ci.yml", "SDD gates": "sdd-gates.yml"}
        self.data = dict(
            prs=[dict(number=14, state="open", labels=[],
                      head=dict(repo=dict(full_name="o/r"), ref="feature", sha=head),
                      base=dict(repo=dict(full_name="o/r"), ref="main", sha=parent))],
            runs=[dict(agent_run(7, status="in_progress", at="2023-11-14T22:12:00Z"),
                       head_sha=parent, head_branch="feature", run_attempt=1, actor="Copilot",
                       repo="o/r", pr=14)],
            jobs=[dict(run=7, attempt=1, id=9, status="in_progress")],
            comments=[dict(id=12, user=dict(login="owner", type="User"), body="@copilot approve " + parent,
                           created_at="2023-11-14T22:13:00Z")],
            latest={path: dict(run=i, attempt=1, suite=i+10) for i, path in enumerate(self.required.values(), 1)},
            checks=[dict(name=name, workflow=path, repo="o/r", pr=14, head=head, tested=head,
                         event="pull_request", branch="feature", run=i, attempt=1, suite=i+10,
                         job=dict(id=i+20, run=i, attempt=1, name=name, check=i+30, status="completed",
                                  conclusion="success"),
                         check=dict(id=i+30, job=i+20, suite=i+10, app="github-actions", sha=head,
                                    name=name, status="completed", conclusion="success"))
                    for i, (name, path) in enumerate(self.required.items(), 1)],
            local_checks=[], require_fresh=False, final=False, next_page=None)

    def write(self, name, text):
        (self.feature / name).write_text(text, encoding="utf-8")

    def commit_tested_task(self):
        self.write("tasks.md", tasks_text(1, 2))
        self.write("research.md", "## Checks\n| T001 | verify | ordered | in order | pass |\n")
        (self.repo.work / "lockfile").write_text("tested")
        self.repo.commit("feat(x): order result (T001) Refs #42")
        tip = self.repo.git("rev-parse", "HEAD")
        self.data["local_checks"] = [dict(sha=tip, task="T001", check="verify", result="pass")]
        return tip


class CommandTest(RecordedFixture):
    def setUp(self):
        super().setUp()
        root = self.repo.work.parent
        self.recording = root / "observation.json"
        self.marker = root / "checkpoint-fixture.json"
        self.marker.write_text(json.dumps(dict(feature="specs/042-x", caller=self.caller, required=self.required,
                                               trusted=["owner"], now=int(NOW.timestamp()),
                                               start=int(NOW.timestamp()) - 60)))

    def command(self, *args, code=1, fmt="json", record=True, cwd=None):
        if record:
            self.recording.write_text(json.dumps(self.data))
        cli = Path(__file__).with_name("checkpoint_cli.py").resolve()
        options = [] if fmt == "hook" else ["--feature-dir", str(self.feature)]
        result = subprocess.run([sys.executable, "-I", "-B", str(cli), *args, *options, "--format", fmt],
                                cwd=cwd or self.repo.work, capture_output=True, text=True, timeout=30,
                                env={"PATH": os.defpath if fmt != "hook" else ""})
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if fmt == "text" else json.loads(result.stdout)

    def test_progress_crosses_phase_and_ten_task_boundaries_without_admission(self):
        self.write("tasks.md", tasks_text(1, 12) + "## Convergence\n- [ ] T013 gap\n")
        result = self.command("progress", code=0)
        self.assertEqual((result["done"], result["phase_open"], result["next"]), (1, 11, "T002"))
        self.assertEqual(result["scope"], [f"T{i:03d}" for i in range(2, 14)])

    def test_resume_and_before_require_evidence_and_hook_uses_only_local_timer(self):
        for event in ("resume", "before"):
            result = self.command("budget", "--event", event, "--duration-seconds", "60")
            self.assertEqual((result["publish"], result["next"], result["actor"]), ("none", "human", "human"))
            self.assertIn("time capacity reading unavailable", result["reason"])
            self.assertIn("#228", result["reason"])
            self.assertEqual(result["checkpoint"]["open"], ["T001", "T002"])
        self.recording.unlink()
        self.repo.remote.rename(self.repo.remote.with_name("offline"))
        hook = self.command("budget", fmt="hook", code=0, record=False)
        self.assertIn("next=human", hook["additionalContext"])

    def test_save_only_the_exact_tested_tip_and_reconcile_lost_acknowledgement(self):
        tip = self.commit_tested_task()
        save = ("budget", "--event", "commit", "--event", "handoff", "--pending")
        for wrong in ((self.head,), (self.head, "--pending", tip)):
            self.assertEqual(self.command(*save, *wrong)["publish"], "none")
        for _ in range(2):
            decision = self.command(*save, tip)
            self.assertEqual((decision["publish"], decision["next"]), ("due", "human"))
            self.assertEqual(decision["recovery"]["action"], "publish")
            self.assertEqual(decision["checkpoint"]["completed"], [])
            self.assertEqual(self.repo.git("--git-dir=" + str(self.repo.remote), "rev-parse", "HEAD"), self.head)
        self.assertNotEqual(self.command("budget", "--event", "confirmed")["publish"], "due")
        self.repo.publish()
        self.assertEqual(self.command(*save, tip)["publish"], "none")  # Stale recorded head.
        self.data["prs"][0]["head"]["sha"] = tip
        for row in self.data["checks"]:
            row["head"] = row["tested"] = row["check"]["sha"] = tip
        confirmed = self.command("budget", "--event", "confirmed")
        self.assertEqual((confirmed["publish"], confirmed["next"], confirmed["pending"]), ("none", "human", 0))
        self.assertEqual(confirmed["checkpoint"]["completed"], ["T001"])
        self.assertEqual(confirmed["recovery"]["action"], "confirmed")
        self.assertEqual(self.command(*save, tip)["publish"], "none")
        self.assertEqual(self.command("budget", "--event", "resume")["next"], "human")

    def fund_session(self):
        scope = policy.ApprovalScope("o/r", 14, "042-x", "owner", self.data["prs"][0]["base"]["sha"], self.head)
        readings = self.data["readings"] = {}
        for name, unit in (("time", "seconds"), ("context", "tokens"), ("cost", "credits")):
            live = policy.Reading(unit, 1000, int(NOW.timestamp()), "7:1", True, scope)
            readings[name] = dict(unit=unit, needed=10, live=asdict(live))
        return readings

    def test_approval_must_name_only_the_reviewed_revision(self):
        self.fund_session()
        comment = self.data["comments"][0]
        parent = self.data["prs"][0]["base"]["sha"]
        wrong = "a" * 40
        self.commit_tested_task()
        for argument in (f"{wrong} instead of {parent}", f"{parent} or {wrong}", f"see {parent}", f"\n{parent}"):
            with self.subTest(argument=argument):
                comment["body"] = "@copilot approve " + argument
                for result in (self.command("budget", "--event", "before", "--duration-seconds", "60"),
                               self.command("budget", "--event", "commit", "--event", "handoff"),
                               self.command("status", code=0)):
                    self.assertEqual((result["publish"], result["next"]), ("none", "human"))
                    self.assertEqual(result["reason"], "unverified human approval")
                    self.assertEqual(result["checkpoint"]["sha"], self.head)

    def test_recorded_session_readings_are_not_reused_after_a_change(self):
        readings = self.fund_session()
        self.assertEqual(self.command("budget", "--event", "resume", code=0)["next"], "work")
        status = self.command("status", code=0)
        self.assertTrue(status["stop"])
        self.assertNotEqual(status["next"], "work")
        self.assertIn("context: 1000 tokens", status["details"]["capacity"])
        live = readings["context"]["live"]
        for changes, reason in ((dict(trusted=False), "unverified"), (dict(value=0), "exhausted"),
                                (dict(observed_at=live["observed_at"] - 61), "stale"),
                                (dict(session="7:2"), "unverified")):
            readings["context"]["live"] = dict(live, **changes)
            result = self.command("budget", "--event", "before", "--duration-seconds", "60")
            self.assertEqual((result["publish"], result["next"]), ("none", "human"))
            self.assertIn("context capacity", result["reason"])
            self.assertIn(reason, result["reason"])
            status = self.command("status", code=0)
            self.assertEqual(status["reason"], result["reason"])
            self.assertIn("context: " + ("0 tokens" if reason == "exhausted" else "unknown"),
                          status["details"]["capacity"])

    def test_funded_notifications_never_grant_work(self):
        self.fund_session()
        self.assertEqual(self.command("budget", "--event", "resume", code=0)["next"], "work")
        for event in ("handoff", "reserve", "completion", "phase"):
            with self.subTest(event=event):
                for extra in ((), ("--event", "before")):
                    result = self.command("budget", "--event", event, *extra)
                    self.assertEqual((result["publish"], result["next"], result["actor"]),
                                     ("none", "handoff", "agent"))
                    reason = "shutdown reserve" if event == "reserve" else "work preflight required"
                    self.assertEqual(result["reason"], reason)

        tip = self.commit_tested_task()
        with self.subTest(event="commit"):
            result = self.command("budget", "--event", "commit", "--pending", tip)
            self.assertEqual((result["publish"], result["next"], result["pending"]), ("none", "handoff", 1))
            self.assertEqual(result["seconds_left"], policy.CHECKPOINT_SECONDS)
        mixed = self.command("budget", "--event", "commit", "--event", "before", "--duration-seconds", "60")
        self.assertEqual((mixed["publish"], mixed["next"]), ("none", "handoff"))
        before = self.command("budget", "--event", "before", "--duration-seconds", "60", code=0)
        self.assertEqual((before["publish"], before["next"], before["pending"]), ("none", "work", 1))
        save = self.command("budget", "--event", "phase")
        self.assertEqual((save["publish"], save["next"], save["recovery"]["action"]), ("due", "handoff", "publish"))

    def test_rejected_publication_and_stale_checks_cannot_admit_or_retry(self):
        tip = self.commit_tested_task()
        args = ("budget", "--event", "handoff", "--pending", tip)
        failed = self.command(*args, "--outcome", "failed")
        self.assertEqual((failed["publish"], failed["next"]), ("reconcile", "human"))
        status = self.command("status", code=0)
        self.assertEqual((status["reason"], status["publish"]), (failed["reason"], "none"))
        self.assertEqual(self.command(*args)["publish"], "reconcile")
        self.data["latest"]["ci.yml"]["attempt"] += 1
        stale = self.command(*args)
        self.assertEqual((stale["publish"], stale["reason"]), ("none", "check evidence unknown"))
        self.data["comments"][0]["user"]["login"] = "other"
        self.assertEqual(self.command(*args)["reason"], "unverified human approval")

    def test_missing_authority_failed_checks_or_dirty_checkout_forbid_a_save(self):
        tip = self.commit_tested_task()
        save = ("budget", "--event", "commit", "--event", "handoff", "--pending", tip)
        original = self.data
        for field, value in (("jobs", []), ("next_page", 2), ("local_checks", []),
                             ("comments", []), ("checks", [])):
            self.data = dict(original, **{field: value})
            self.assertEqual(self.command(*save)["publish"], "none")
        for key, value in (("actor", "other"), ("run_attempt", 2)):
            self.data = deepcopy(original)
            self.data["runs"][0][key] = value
            self.assertEqual(self.command(*save)["publish"], "none")
        self.data = deepcopy(original)
        self.data["checks"][0]["check"]["conclusion"] = self.data["checks"][0]["job"]["conclusion"] = "failure"
        self.assertEqual(self.command(*save)["reason"], "validation failed")
        self.data = deepcopy(original)
        self.data["prs"][0]["labels"] = [{"name": "sdd:needs-input"}]
        self.assertEqual(self.command(*save)["publish"], "none")
        self.data = deepcopy(original)
        self.data["comments"].append(dict(original["comments"][0], body="@copilot continue",
                                          created_at="2023-11-14T22:15:00Z"))
        self.assertEqual(self.command(*save)["publish"], "none")
        self.data = original
        self.write("notes", "unfinished")
        self.assertEqual(self.command(*save)["publish"], "none")

    def test_non_fixture_and_external_targets_are_rejected(self):
        self.assertTrue(self.command("progress", cwd=self.repo.work.parent)["stop"])
        self.repo.git("remote", "set-url", "--push", "origin", "https://invalid.example/repo")
        self.assertTrue(self.command("progress")["stop"])
        self.repo.git("remote", "set-url", "origin", "https://invalid.example/repo")
        self.assertEqual(self.command("budget", "--event", "resume")["publish"], "none")
        self.marker.unlink()
        self.assertTrue(self.command("progress")["stop"])

    def test_read_only_status_and_simulated_pr_match_the_confirmed_checkpoint(self):
        tip = self.commit_tested_task()
        self.data["prs"][0]["body"] = "Author text\n<!-- sdd-status:start -->\nold\n<!-- sdd-status:end -->\nFooter"
        save = self.command("budget", "--event", "handoff", "--pending", tip)
        self.assertEqual(save["publish"], "due")

        def snapshot():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.repo.work.parent.rglob("*") if p.is_file()}

        before = snapshot()
        status = self.command("status", code=0, record=False)
        markdown = self.command("status", code=0, fmt="text", record=False).strip()
        self.assertEqual(snapshot(), before)
        self.assertEqual((status["publish"], status["next"], status["stop"]), ("none", "human", True))
        for field in ("checkpoint", "reason", "actor", "details"):
            self.assertEqual(status[field], save[field])
        self.assertEqual((status["details"]["replay_bound"], status["details"]["restart_limit"]), (3, 16))
        self.assertEqual(status["pr_body"], "Author text\n" + markdown + "\nFooter")
        self.assertLess(markdown.index("| Field | Status |"), markdown.index("| Gate | State | Notes |"))
        self.assertIn(f'| **Next** | {status["actor"]}: {status["reason"]} |', markdown)
        self.assertIn("| **Tasks** | 0/2 |", markdown)
        self.assertIn("| **Changes** | Feature artifacts only (1) |", markdown)
        self.assertNotIn("1/2 tasks", markdown)
        self.assertIn("✅ passed | 2 round(s)", markdown)
        self.assertIn("3 pass(es)", markdown)
        self.assertIn("Last published: none; remaining tasks: 2", markdown)
        self.assertIn("at most 3 completed tasks; unfinished: no", markdown)
        self.assertIn("Automatic restarts: 0/16", markdown)
        self.assertIn("context: unknown", markdown)
        self.assertIn(f"/blob/{self.head}/specs/042-x/tasks.md", markdown)
        self.assertNotIn("continue`", markdown)

    def test_status_does_not_store_a_merge_preview_on_unrelated_base_drift(self):
        repo = self.repo
        repo.git("switch", "-qc", "main", "origin/main")
        (repo.work / "notes").write_text("unrelated")
        repo.commit("docs(x): unrelated Refs #42")
        repo.git("push", "origin", "main")
        repo.git("switch", "-q", "feature")
        self.data["prs"][0]["base"]["sha"] = repo.git("rev-parse", "main")
        objects = repo.git("count-objects", "-v")
        status = self.command("status", code=0)
        self.assertIn("time capacity", status["reason"])
        self.assertEqual(repo.git("count-objects", "-v"), objects)

    def test_status_distinguishes_unknown_history_dirty_work_and_unverified_writer(self):
        self.recording.unlink(missing_ok=True)
        unknown = self.command("status", code=0, record=False)
        self.assertIsNone(unknown["checkpoint"])
        self.assertEqual(unknown["details"]["remaining"], "unknown")
        self.data["jobs"] = []
        result = self.command("status", code=0)
        self.assertEqual(result["reason"], "writer not verified")
        self.assertEqual(result["checkpoint"]["sha"], self.head)
        self.assertEqual(result["details"]["published"], "none")
        self.data["prs"][0]["head"]["sha"] = "0" * 40
        self.write("unfinished", "local")
        text = self.command("status", fmt="text", code=0)
        self.assertIn("Last published: unknown; remaining tasks: unknown", text)
        self.assertIn("unfinished: yes", text)
        self.assertNotIn("0/2 tasks", text)
        self.assertNotIn("/blob/", text)

    def test_status_after_takeover_or_confirmation_never_admits_or_publishes(self):
        tip = self.commit_tested_task()
        self.repo.publish()
        self.data["prs"][0]["head"]["sha"] = tip
        for row in self.data["checks"]:
            row["head"] = row["tested"] = row["check"]["sha"] = tip
        self.data["comments"].append(dict(self.data["comments"][0], body="@copilot continue",
                                          created_at="2023-11-14T22:15:00Z"))
        status = self.command("status", code=0)
        self.assertEqual((status["publish"], status["next"], status["stop"]), ("none", "human", True))
        self.assertEqual(status["details"]["published"], "T001")
        self.assertEqual(status["details"]["remaining"], "1")
        self.assertNotIn("capacity", status["reason"])
        self.assertEqual(list(self.repo.work.parent.glob("checkpoint-*.json")), [self.marker])

    def test_untrusted_ledger_values_cannot_inject_a_status_marker(self):
        path = self.feature / "gates.md"
        self.write("gates.md", path.read_text().replace("approved_by: owner",
                   "approved_by: other | @someone <!-- sdd-status:end -->").replace("clarify_rounds: 2", "clarify_rounds: 9"))
        text = self.command("status", fmt="text", code=0)
        self.assertIn("2 round(s)", text)
        self.assertEqual(text.count("<!-- sdd-status:end -->"), 1)
        self.assertNotIn("@someone", text)
        self.assertIn("unfinished: yes", text)


class ObservationTest(RecordedFixture):
    def observe(self, data=None, *, reread=None):
        records = iter((data or self.data, reread or data or self.data))
        return candidate.observe(self.feature, lambda: next(records), caller=self.caller,
                                 trusted=lambda c: c["user"]["login"] == "owner",
                                 required=self.required, now=NOW)

    def test_confirmed_checkpoint_and_corroborated_writer(self):
        evidence = self.observe()
        state = evidence["state"]
        self.assertEqual(state.approval.revision, self.head)
        self.assertTrue(state.owns() and state.validated and state.dependencies_ready)
        self.assertEqual(state.writer.actor, "Copilot")
        self.assertEqual(state.writer.session, "7:1")
        self.assertIn((state.writer.session, None), evidence["usage"].runs)
        self.assertEqual(self.observe()["handoff"], evidence["handoff"])
        self.caller["attempt"] = self.data["runs"][0]["run_attempt"] = self.data["jobs"][0]["attempt"] = 2
        self.assertNotEqual(self.observe()["handoff"], evidence["handoff"])
        self.assertEqual(evidence["checkpoint"].open, ("T001", "T002"))
        self.assertEqual(evidence["base"].action, "skip")
        self.assertFalse(policy.decide(state).can_work)  # No capacity in this recording.

    def test_partial_or_mixed_observation_never_authorizes(self):
        for key, value in (("next_page", 2), ("runs", []), ("prs", self.data["prs"] * 2),
                           ("jobs", []), ("comments", []), ("require_fresh", None)):
            with self.subTest(key=key):
                result = self.observe(dict(self.data, **{key: value}))
                self.assertIsNone(result["state"])
                self.assertTrue(result["reason"])
        for key in ("head", "base"):
            changed = deepcopy(self.data)
            changed["prs"][0][key]["sha"] = "a" * 40
            self.assertIsNone(self.observe(changed)["state"])
            self.assertIsNone(self.observe(reread=changed)["state"])
        changed = deepcopy(self.data)
        changed["checks"][0]["attempt"] += 1
        self.assertIsNone(self.observe(reread=changed)["state"])

    def test_attempt_actor_or_owner_mismatch_keeps_confirmed_facts_only(self):
        for change in (dict(run_attempt=2), dict(actor="other"), dict(status="completed"), dict(pr=15)):
            data = deepcopy(self.data)
            data["runs"][0].update(change)
            with self.subTest(change=change):
                result = self.observe(data)
                self.assertIsNone(result["state"])
                self.assertEqual(result["checkpoint"].sha, self.head)
        data = deepcopy(self.data)
        data["runs"].append(dict(data["runs"][0], id=8, head_sha=self.head))
        self.assertIsNone(self.observe(data)["state"])
        data = deepcopy(self.data)
        data["comments"].append(dict(data["comments"][0], user={"login": "other"},
                                     body="<!-- sdd-auto-continue:relay after=7 approval=1 session=1 -->"))
        self.assertIsNone(self.observe(data)["state"])

    def test_check_identity_latest_attempt_and_result(self):
        for part, change in ((None, {"workflow": "other.yml"}), (None, {"pr": 3}), (None, {"attempt": 2}),
                             ("job", {"run": 99}), ("job", {"check": 0}), ("check", {"suite": 3}),
                             ("check", {"sha": "a"*40}), ("check", {"app": "untrusted"}),
                             ("check", {"status": "queued"})):
            data = deepcopy(self.data)
            row = data["checks"][0]
            (row[part] if part else row).update(change)
            with self.subTest(change=change):
                self.assertIsNone(self.observe(data)["state"])
        self.assertIsNone(self.observe(dict(self.data, checks=self.data["checks"][:1]))["state"])
        self.assertIsNone(self.observe(dict(self.data, checks=self.data["checks"] * 2))["state"])
        data = deepcopy(self.data)
        data["latest"]["ci.yml"]["attempt"] = 2
        self.assertIsNone(self.observe(data)["state"])
        row = self.data["checks"][0]
        row["job"]["conclusion"] = row["check"]["conclusion"] = "failure"
        self.assertEqual(self.observe()["reason"], "validation failed")

    def test_merge_parents_must_be_current_base_then_head(self):
        base = self.data["prs"][0]["base"]["sha"]
        for parents in ((self.head, base), (base, self.head)):
            merge = self.repo.git("commit-tree", "HEAD^{tree}", "-p", parents[0], "-p", parents[1], "-m", "CI")
            row = self.data["checks"][0]
            row["tested"] = row["check"]["sha"] = merge
            self.assertEqual(self.observe()["state"] is not None, parents[0] == base)

    def test_approved_dependencies_include_both_sides_of_rename(self):
        repo = self.repo
        repo.git("switch", "-qc", "main", "origin/main")
        (repo.work / "notes").write_text("unrelated")
        repo.commit("docs(x): unrelated Refs #42")
        repo.git("push", "origin", "main")
        repo.git("switch", "-q", "feature")
        base = self.data["prs"][0]["base"]
        base["sha"] = repo.git("rev-parse", "main")
        self.assertTrue(self.observe()["state"].dependencies_ready)
        repo.git("switch", "-q", "main")
        repo.git("mv", "lockfile", "other")
        repo.commit("feat(x): move dependency Refs #42")
        repo.git("push", "origin", "main")
        repo.git("switch", "-q", "feature")
        base["sha"] = repo.git("rev-parse", "main")
        self.assertEqual(self.observe()["base"].reason, "affected dependency")
        self.assertIsNone(self.observe()["state"])
        for text in ("", "approved dependency paths are `../lib`. ", "approved dependency paths are `lib/`, ???. "):
            with self.assertRaises(ValueError):
                candidate.dependency_paths(text)

    def test_pending_task_needs_its_own_result_not_post_push_ci(self):
        self.write("tasks.md", tasks_text(1, 2))
        self.write("research.md", "## Checks\n| T001 | verify | ordered | in order | pass |\n")
        (self.repo.work / "lib").mkdir()
        (self.repo.work / "lib/result").write_text("first")
        self.repo.commit("feat(x): add result (T001) Refs #42")
        tip = self.repo.git("rev-parse", "HEAD")
        for checks in ([], [dict(sha=self.head, task="T001", check="verify", result="pass")],
                       [dict(sha=tip, task="T001", check="verify", result="fail")]):
            self.assertIsNone(self.observe(dict(self.data, local_checks=checks))["state"])
        self.data["local_checks"] = [dict(sha=tip, task="T001", check="verify", result="pass")]
        observed = self.observe()
        self.assertEqual(observed["checkpoint"].sha, self.head)
        self.assertEqual(observed["state"].session.intended_tip, tip)
        self.assertEqual(observed["pending"], (tip,))

    def test_task_order_and_plan_drift_are_not_local_validation(self):
        self.write("tasks.md", tasks_text(0, 2).replace("[ ] T002", "[X] T002"))
        self.write("research.md", "## Checks\n| T002 | verify | ordered | in order | pass |\n")
        (self.repo.work / "lockfile").write_text("changed")
        self.repo.commit("feat(x): skip prerequisite (T002) Refs #42")
        tip = self.repo.git("rev-parse", "HEAD")
        self.data["local_checks"] = [dict(sha=tip, task="T002", check="verify", result="pass")]
        self.assertEqual(self.observe()["reason"], "task prerequisites unknown")
        self.write("plan.md", "For #42 the approved dependency paths are `unrelated`.\n")
        self.repo.commit("docs(x): change scope Refs #42")
        self.assertEqual(self.observe()["reason"], "approved scope changed")

    def test_rejects_non_fixture_before_reading_remote(self):
        self.repo.git("remote", "set-url", "origin", str(self.repo.work))
        with patch.object(candidate, "_remote_tip") as fetch:
            self.assertIsNone(self.observe()["state"])
            fetch.assert_not_called()

    def test_published_result_requires_corroboration_for_progress(self):
        tip = self.commit_tested_task()
        checks, self.data["local_checks"] = self.data["local_checks"], []
        self.repo.publish()
        self.data["prs"][0]["head"]["sha"] = tip
        for row in self.data["checks"]:
            row["head"] = row["tested"] = row["check"]["sha"] = tip
        result = self.observe()
        self.assertEqual(result["checkpoint"].completed, ("T001",))
        self.assertIsNone(result["state"])
        self.data["local_checks"] = checks
        self.assertEqual(self.observe()["progress"], "verified")

    def test_every_attempt_of_a_run_consumes_its_own_session(self):
        self.assertEqual(self.observe()["usage"].consumed(), (0, 1))
        self.caller["attempt"] = self.data["runs"][0]["run_attempt"] = self.data["jobs"][0]["attempt"] = 2
        usage = self.observe()["usage"]
        self.assertEqual([run for run, _ in usage.runs], ["7:1", "7:2"])
        self.assertEqual(usage.consumed(), (0, 2))

    def test_closed_gap_keeps_the_next_tested_task_verifiable(self):
        def step(done, rows, subject, extra=""):
            self.write("tasks.md", tasks_text(done, 2) + extra)
            self.write("research.md", "## Checks\n" + "".join(f"| {row} |\n" for row in rows))
            (self.repo.work / "result.txt").write_text(subject)
            self.repo.commit(subject)
            return self.repo.git("rev-parse", "HEAD")

        rows, local = [], []
        for task in ("T001", "T002"):
            rows.append(f"{task} | verify | ordered | in order | pass")
            sha = step(int(task[-1]), rows, f"feat(x): add result ({task}) Refs #42")
            local.append(dict(sha=sha, task=task, check="verify", result="pass"))
        follow = "- [{}] T003 fix order per FR-001\n- [{}] T004 task\n"
        rows.append("T003 | run | ordered | reversed | fail | FR-001")
        sha = step(2, rows, "test(x): reproduce reversed order Refs #42", follow.format(" ", " "))
        local.append(dict(sha=sha, task="T003", check="run", result="fail"))
        rows.append("T003 | run | ordered | reversed | pass | FR-001")
        head = step(2, rows, "fix(x): restore order (T003) Refs #42", follow.format("X", " "))
        local.append(dict(sha=head, task="T003", check="run", result="pass"))
        self.repo.publish()
        self.data["prs"][0]["head"]["sha"] = head
        for row in self.data["checks"]:
            row["head"] = row["tested"] = row["check"]["sha"] = head
        rows.append("T004 | verify | ordered | in order | pass")
        tip = step(2, rows, "feat(x): add follow-up (T004) Refs #42", follow.format("X", "X"))
        self.data["local_checks"] = local + [dict(sha=tip, task="T004", check="verify", result="pass")]
        result = self.observe()
        self.assertEqual(result["reason"], "")
        self.assertEqual(result["pending"], (tip,))

    def test_malformed_capacity_reading_is_unverified_without_blocking_a_save(self):
        tip = self.commit_tested_task()
        self.data["readings"] = dict(time=dict(unit="seconds", needed=10, live=dict(unit="seconds", value=500)),
                                     context="malformed")
        result = self.observe()
        self.assertEqual((result["reason"], result["pending"]), ("", (tip,)))
        self.assertEqual(result["state"].capacity.blocker(result["state"].scope, result["state"].writer,
                                                          restart=False), "time capacity reading unverified")
        self.assertFalse(policy.decide(result["state"]).can_work)
