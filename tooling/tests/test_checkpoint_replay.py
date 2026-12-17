"""Offline replay of the original wrappers and the checkpoint policy."""

import json
import os
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from tooling.ci import execution_policy as policy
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
        return gates.inspect_checkpoint(self.run_git.work, state, batch)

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
        with patch.object(gates, "RUNTIME_DIR", run.work.parent / ".runtime"), \
                patch.dict(os.environ, env, clear=True):
            _, out = gate("budget", "--feature-dir", str(run.work), "--format", "json",
                          "--event", *args, execution=state)
        return json.loads(out)

    def add_ledger(self):
        run = self.run_git
        feature = ("--feature-dir", str(run.work))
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
                                      spent=replace(resource.spent, scope=scope))
        capacity = replace(capacity, usage=replace(capacity.usage, scope=scope), **resources)
        base = policy.BasePolicy("main", ("lib", "lockfile"), False, False, self.session.expected_head)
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
                             (False, "skip", first))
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
        self.assertFalse(self.preflight("handoff")["stop"])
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
            code, output = gate("budget", "--format", "hook")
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
        self.assertFalse(self.preflight("commit", "--pending", batch.commits[0])["stop"])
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
