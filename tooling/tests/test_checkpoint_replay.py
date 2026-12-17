"""Offline replay of the implementation and convergence wrappers at b6155ec."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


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
        self.git("config", "user.name", "Replay")
        self.git("config", "user.email", "replay@example.com")
        self.git("remote", "add", "origin", str(self.remote))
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
