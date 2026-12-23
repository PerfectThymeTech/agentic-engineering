"""Installed ordinary recovery against a disposable Git remote, never a live writer."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import chdir
from copy import deepcopy
from functools import partial
from pathlib import Path
from unittest.mock import Mock, call, patch

from tooling.ci import ordinary_host
from tooling.speckit.extensions.agentic.scripts.python import gates
from tooling.tests.test_checkpoint_replay import FOLLOW_UP, Replay


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tooling/speckit/extensions/agentic"
EXTENSION = Path(".specify/extensions/agentic")
CLI = EXTENSION / "scripts/python/ordinary.py"
FEATURE = Path("specs/042-example")
REPO = "example/project"
DECISION = f"https://github.com/{REPO}/pull/43#issuecomment-101"
PRESENTED = ("## Q5: Implementation approval\n\n| Option | Description |\n| --- | --- |\n"
             "| A | Approve: start implementation |\n| B | Request changes (describe them) |\n")
BRANCH = "copilot/example"
APPENDED = "## Phase 9: Convergence\n- [ ] T003 Third\n  Check: third result\n"


def comparison_report(*, states, starts, requests, jobs, last_confirmed, expected):
    """One synthetic approval window: verified remote states, writer starts, trusted relays and job records."""
    unavailable = {}
    coverage = {}

    def records(group, rows, key_size):
        unique = {}
        for row in rows:
            key, value = row[:key_size], row[key_size:]
            if None in key or (key in unique and unique[key] != value):
                unique[key] = None
            else:
                unique[key] = value
        coverage[group] = (len(unique), expected[group])
        return unique

    writers = records("starts", starts, 2)
    attempts = records("jobs", jobs, 3)
    coverage["tasks"] = (len(states), expected["tasks"])
    coverage["requests"] = (len(set(requests)), expected["requests"])

    def measured(name, group, value, valid=True):
        covered, total = coverage[group]
        if total is None or covered != total:
            unavailable[name] = f"Incomplete {group} coverage"
        elif not valid:
            unavailable[name] = "Missing or conflicting attribution or timing"
        else:
            return value
        return None

    closed = [task for task, done in states.items() if done is True]
    known = all(type(done) is bool for done in states.values())
    starts_known = bool(writers) and all(None not in key for key in writers)
    kinds = [row[0] for row in writers.values() if row is not None]
    classified = (starts_known and len(kinds) == len(writers) and kinds.count("initial") == 1
                  and set(kinds) <= {"initial", "automatic", "manual"})
    initial = [row[1] for row in writers.values() if row and row[0] == "initial"]
    first = initial[0] if len(initial) == 1 else None
    elapsed = last_confirmed - first if first is not None and last_confirmed is not None else None

    groups = {}
    seconds = 0
    complete = True
    for job in attempts.values():
        if job == ("skipped", None, None):
            continue
        if job is None or job[0] not in ("writer", "validation"):
            complete = False
            continue
        group, start, end = job
        groups[group] = groups.get(group, 0) + 1
        if start is None or end is None or end < start:
            complete = False
        else:
            seconds += end - start
    return dict(origin="synthetic", boundaries=(first, last_confirmed), coverage=coverage,
                confirmed=closed, completed=measured("completed", "tasks", len(closed), known),
                requests=measured("requests", "requests", len(set(requests)), None not in requests),
                restarts=measured("restarts", "starts", len(writers) - 1, starts_known),
                automatic=measured("automatic", "starts", kinds.count("automatic"), classified),
                manual=measured("manual", "starts", kinds.count("manual"), classified),
                elapsed_seconds=measured("elapsed_seconds", "starts", elapsed, elapsed is not None and elapsed >= 0),
                runner_seconds=measured("runner_seconds", "jobs", seconds, complete),
                job_groups=groups, unavailable=unavailable)


class OrdinaryComparisonTest(unittest.TestCase):
    def replay(self, interrupt):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run = Replay(Path(tmp.name))
        approved = [task for phase in run.phases for task in phase] + [FOLLOW_UP]
        starts, requests, jobs, sizes = [], [], [], []
        while scope := gates.task_progress(run.work)["scope"]:
            session = len(starts) + 1
            if starts:
                requests.append(session)
                run.seconds += 15  # Synthetic handoff wait, not runner use.
            start = run.seconds
            starts.append((session, 1, "initial" if session == 1 else "automatic", start))
            for count, task in enumerate(scope, 1):
                run.complete(task)
                run.publish()
                self.assertEqual(run.git("rev-parse", "HEAD"),
                                 run.git(f"--git-dir={run.remote}", "rev-parse", "HEAD"))
                # The last ten seconds of each synthetic minute overlap a validation job.
                jobs.append((session, 1, count, "validation", run.seconds - 10, run.seconds))
                if interrupt and task == approved[0]:
                    run.fresh_checkout()
                    break
            sizes.append(count)
            jobs.append((session, 1, 0, "writer", start, run.seconds))
            if task == run.phases[-1][-1]:
                run.append_phase("Phase 4: Convergence", [FOLLOW_UP])
                run.ledger("append follow-up")

        run.verify_history(self, len(approved))
        self.assertEqual(run.pushes, [(task,) for task in approved[:-1]] + [(), (FOLLOW_UP,)])
        remote = run.git(f"--git-dir={run.remote}", "show", "HEAD:tasks.md")
        states = {match[2]: match[1] != " " for line in remote.splitlines() if (match := gates.TASK_RE.match(line))}
        self.assertEqual(approved, list(states))
        report = comparison_report(states=states, starts=starts, requests=requests, jobs=jobs,
                                   last_confirmed=run.seconds,
                                   expected=dict(tasks=len(approved), starts=len(sizes), requests=len(sizes) - 1,
                                                 jobs=len(approved) + len(sizes)))
        return dict(report, approval=run.approval, session_sizes=sizes, interrupted=interrupt)

    def test_interruption_changes_restarts_not_confirmed_work(self):
        baseline = self.replay(interrupt=False)
        recovered = self.replay(interrupt=True)
        self.assertEqual(baseline["approval"], recovered["approval"])
        self.assertEqual(baseline["confirmed"], recovered["confirmed"])
        for report, sizes in ((baseline, [4, 10, 1, 2, 1]), (recovered, [1, 3, 10, 1, 2, 1])):
            self.assertEqual("synthetic", report["origin"])
            self.assertEqual(sizes, report["session_sizes"])
            self.assertEqual(18, report["completed"])
            self.assertEqual(len(sizes) - 1, report["restarts"])
            self.assertEqual(report["restarts"], report["automatic"])
            self.assertEqual(report["automatic"], report["requests"])
            self.assertEqual(0, report["manual"])
            self.assertEqual(18 * 60 + (len(sizes) - 1) * 15, report["elapsed_seconds"])
            self.assertEqual(18 * (60 + 10), report["runner_seconds"])
            self.assertEqual({"writer": len(sizes), "validation": 18}, report["job_groups"])
            self.assertEqual({}, report["unavailable"])

    def test_attempts_requests_and_job_identity(self):
        report = comparison_report(
            states={"T001": True, "T002": False}, last_confirmed=10,
            starts=[(1, 1, "initial", 0), (1, 2, "automatic", 4), (1, 2, "automatic", 4),
                    (2, 1, "manual", 7)],
            requests=[11, 11, 12],  # One duplicate notice and one request without a start.
            jobs=[(1, 1, 3, "writer", 0, 4), (1, 2, 3, "writer", 4, 7),
                  (2, 1, 3, "writer", 7, 10), (2, 1, 4, "validation", 0, 10),
                  (2, 1, 4, "validation", 0, 10), (2, 1, 5, "skipped", None, None)],
            expected=dict(tasks=2, starts=3, requests=2, jobs=5))
        self.assertEqual(1, report["completed"])
        self.assertEqual((2, 1, 1, 2), tuple(report[k] for k in ("restarts", "automatic", "manual", "requests")))
        self.assertEqual((10, 20), (report["elapsed_seconds"], report["runner_seconds"]))
        self.assertEqual({"writer": 3, "validation": 1}, report["job_groups"])
        self.assertEqual((5, 5), report["coverage"]["jobs"])

    def test_overlapping_jobs_and_missing_observations(self):
        window = dict(states={"T001": True}, starts=[(1, 1, "initial", 5)], requests=[], last_confirmed=15,
                      jobs=[(1, 1, 1, "writer", 5, 15), (2, 1, 1, "validation", 5, 15)],
                      expected=dict(tasks=1, starts=1, requests=0, jobs=2))
        report = comparison_report(**window)
        self.assertEqual((5, 15), report["boundaries"])
        self.assertEqual((10, 20), (report["elapsed_seconds"], report["runner_seconds"]))
        for change, missing in ((dict(jobs=window["jobs"][:1]), "runner_seconds"),
                                (dict(jobs=[window["jobs"][0], (2, 1, 1, "validation", 5, None)]), "runner_seconds"),
                                (dict(jobs=[window["jobs"][0], (2, 1, 1, None, 5, 15)]), "runner_seconds"),
                                (dict(last_confirmed=None), "elapsed_seconds"),
                                (dict(states={}), "completed"), (dict(starts=[]), "restarts"),
                                (dict(expected=dict(window["expected"], requests=1)), "requests")):
            with self.subTest(change=change):
                report = comparison_report(**{**window, **change})
                self.assertIsNone(report[missing])
                self.assertTrue(report["unavailable"][missing])
                if missing != "runner_seconds":
                    self.assertEqual(20, report["runner_seconds"])
                if missing not in ("elapsed_seconds", "restarts"):
                    self.assertEqual(10, report["elapsed_seconds"])

    def test_complete_zeros_are_not_missing(self):
        report = comparison_report(states={}, starts=[(1, 1, "initial", 0)], requests=[], last_confirmed=0,
                                   jobs=[(1, 1, 1, "writer", 0, 0)],
                                   expected=dict(tasks=0, starts=1, requests=0, jobs=1))
        for key in ("completed", "requests", "restarts", "elapsed_seconds", "runner_seconds"):
            self.assertEqual(0, report[key])
        self.assertFalse(report["unavailable"])

    def test_missing_boundaries_and_conflicting_duplicates_keep_independent_counts(self):
        report = comparison_report(
            states={"T001": True, "T002": None}, last_confirmed=10,
            starts=[(1, 1, "initial", None), (2, 1, "manual", 5)], requests=[],
            jobs=[(1, 1, 7, "writer", 0, 5), (1, 1, 7, "writer", 0, 4), (2, 1, 7, "writer", 5, 10)],
            expected=dict(tasks=2, starts=2, requests=0, jobs=2))
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual(1, report["restarts"])
        self.assertEqual(1, report["manual"])
        self.assertEqual({"completed", "elapsed_seconds", "runner_seconds"}, set(report["unavailable"]))


class OrdinaryHostImportTest(unittest.TestCase):
    """The host executes its verifier dependencies only from its own distribution, even ahead of a hostile checkout."""

    HOSTILE = ("tooling/__init__.py", "tooling/ci/auto_continue.py", "tooling/ci/sdd_gates.py",
               "tooling/speckit/__init__.py", "tooling/speckit/extensions/agentic/scripts/python/gates.py",
               "tooling/speckit/extensions/agentic/scripts/python/ordinary.py")
    LOADERS = dict(
        package="import tooling.ci.ordinary_host as host",
        file=("import importlib.util\n"
              "spec = importlib.util.spec_from_file_location('tooling.ci.ordinary_host', root + "
              "'/tooling/ci/ordinary_host.py')\n"
              "host = importlib.util.module_from_spec(spec)\n"
              "sys.modules[spec.name] = host\n"
              "spec.loader.exec_module(host)"),
        unguarded="from tooling.ci import auto_continue")

    def load(self, loader, *, packaged, prelude="", after=""):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        checkout, marker = Path(temp.name) / "checkout", Path(temp.name) / "executed"
        for name in self.HOSTILE:
            if packaged or name != "tooling/__init__.py":
                (checkout / name).parent.mkdir(parents=True, exist_ok=True)
                (checkout / name).write_text(f"open({str(marker)!r}, 'a').write(__file__ + '\\n')\n")
        script = (f"import importlib.util, json, sys\nroot, checkout, marker = {str(ROOT)!r}, {str(checkout)!r}, "
                  f"{str(marker)!r}\nsys.path[:0] = [checkout, root]\n" + prelude + "try:\n"
                  + "".join("    " + line + "\n" for line in self.LOADERS[loader].splitlines())
                  + "except ImportError as exc:\n    print(json.dumps([exc.name, str(exc)]))\n    raise SystemExit(3)\n")
        if loader != "unguarded":
            script += ("print(json.dumps([host.auto_continue.__file__, host.sdd_gates.__file__, host.gates.__file__,"
                       " host.ordinary.__file__, host.ordinary.gates is host.gates]))\n")
        child = subprocess.run([sys.executable, "-I", "-B", "-c", script + after], cwd=checkout,
                               capture_output=True, text=True, timeout=30, env=dict(PATH=os.environ["PATH"]))
        executed = marker.read_text().splitlines() if marker.exists() else []
        return child, executed, checkout

    def test_host_never_executes_checkout_dependencies_while_loading(self):
        # Negative control: an ordinary package import runs the checkout's copy first.
        child, executed, checkout = self.load("unguarded", packaged=False)
        self.assertEqual(0, child.returncode, child.stderr)
        self.assertEqual([str(checkout / "tooling/ci/auto_continue.py")], executed)
        for loader, packaged in (("package", False), ("file", True)):
            with self.subTest(loader=loader):
                child, executed, _ = self.load(loader, packaged=packaged)
                self.assertEqual(0, child.returncode, child.stderr)
                self.assertEqual([], executed)
                *files, shared = json.loads(child.stdout)
                self.assertEqual([str(ROOT / name) for name in self.HOSTILE[1:3] + self.HOSTILE[4:]], files)
                self.assertTrue(shared)

    def test_host_reuses_only_preloaded_dependencies_from_its_trusted_distribution(self):
        names = ["tooling.ci.auto_continue", "tooling.ci.sdd_gates",
                 "tooling.speckit.extensions.agentic.scripts.python.gates",
                 "tooling.speckit.extensions.agentic.scripts.python.ordinary"]
        # Positive control: the distribution's own modules, imported earlier without the checkout, are reused.
        prelude = (f"names = {names!r}\nsys.path.remove(checkout)\n"
                   + "".join(f"import {name}\n" for name in names)
                   + "preloaded = [sys.modules[name] for name in names]\nsys.path.insert(0, checkout)\n")
        after = ("print(json.dumps([module is sys.modules[name] for module, name in zip(preloaded, names)]"
                 " + [host.auto_continue is preloaded[0], host.ordinary is preloaded[3]]))\n")
        child, executed, _ = self.load("package", packaged=False, prelude=prelude, after=after)
        self.assertEqual(0, child.returncode, child.stderr)
        self.assertEqual([], executed)
        loaded, reused = map(json.loads, child.stdout.splitlines())
        self.assertEqual([str(ROOT / name) for name in self.HOSTILE[1:3] + self.HOSTILE[4:]] + [True], loaded)
        self.assertEqual([True] * 6, reused)

        preload = ("def preload(name):\n"
                   "    spec = importlib.util.spec_from_file_location(name, checkout + '/' + name.replace('.', '/')"
                   " + '.py')\n"
                   "    sys.modules[name] = module = importlib.util.module_from_spec(spec)\n"
                   "    spec.loader.exec_module(module)\n")
        probe = ("class Probe:\n    def __getattribute__(self, name):\n"
                 "        open(marker, 'a').write('touched ' + name + '\\n')\n        raise AttributeError(name)\n")
        cases = {name: (preload + f"preload({name!r})\n", "package", False, name, [name.replace(".", "/") + ".py"])
                 for name in names}
        cases["object"] = (probe + f"sys.modules[{names[1]!r}] = Probe()\n", "package", False, names[1], [])
        # A plain module whose own path is a str subclass: reading that value must not run its methods either.
        text = ("class Text(str):\n    def __getattribute__(self, name):\n"
                "        open(marker, 'a').write('touched ' + name + '\\n')\n"
                "        return super().__getattribute__(name)\n")
        cases["path"] = (text + f"sys.modules[{names[1]!r}] = module = type(sys)({names[1]!r})\n"
                         f"module.__file__ = Text(root + '/' + {names[1].replace('.', '/') + '.py'!r})\n",
                         "package", False, names[1], [])
        cases["parent"] = ("import tooling\n", "file", True, "tooling", ["tooling/__init__.py"])
        for case, (prelude, loader, packaged, refused, ran) in cases.items():
            with self.subTest(preloaded=case):
                child, executed, checkout = self.load(loader, packaged=packaged, prelude=prelude)
                self.assertEqual(3, child.returncode, child.stderr)
                self.assertEqual([refused, ordinary_host.UNTRUSTED], json.loads(child.stdout))
                # Only the caller's own earlier execution ran; the host neither undid it nor ran or read anything more.
                self.assertEqual([str(checkout / path) for path in ran], executed)


class OrdinaryResumeTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.work, env=self.env, check=True,
                              text=True, capture_output=True).stdout.strip()

    def commit(self, subject):
        self.git("add", "-A")
        self.git("commit", "-qm", subject)
        return self.git("rev-parse", "HEAD")

    def checkout(self):
        self.work.mkdir()
        self.git("init", "-q", "-b", BRANCH)
        self.git("config", "user.name", "Replay")
        self.git("config", "user.email", "replay@example.com")
        self.git("remote", "add", "origin", str(self.remote))

    def setUp(self):
        self.prepare()

    def prepare(self, extra_tasks="", unreviewed=None, approval_reference=DECISION):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name) / "work"
        self.remote = Path(temp.name) / "remote.git"
        self.feature = self.work / FEATURE
        self.trusted = Path(temp.name).resolve() / "trusted"
        shutil.copytree(SOURCE, self.trusted / EXTENSION, ignore=shutil.ignore_patterns("__pycache__"))
        self.env = dict(PATH=os.environ["PATH"], GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.checkout()
        self.git("init", "--bare", "-q", "-b", BRANCH, str(self.remote))
        shutil.copytree(SOURCE, self.work / EXTENSION, ignore=shutil.ignore_patterns("__pycache__"))
        (self.work / "input.txt").write_text("approved input\n")
        base = self.commit("chore(example): install extension Refs #42")
        self.git("push", "origin", "HEAD:refs/heads/main")
        self.feature.mkdir(parents=True)
        for name in ("spec.md", "plan.md"):
            (self.feature / name).write_text("Deliver both results in order.\n")
        tasks = self.feature / "tasks.md"
        tasks.write_text("## Phase 1\n- [ ] T001 First\n  Check: first result\n- [ ] T002 Second\n" + extra_tasks)
        ledger = self.feature / "gates.md"
        pending = (f"---\nfeature: {FEATURE.name}\nissue: 42\nclarify: passed\nplan: done\n"
                   "tasks: done\nanalyze: passed\napproval: pending\nawaiting: human\n"
                   "implement: pending\nconverge: pending\nconverge_gap_passes: 0\n---\n## History\n")
        ledger.write_text(pending)
        reviewed = self.commit("docs(example): request approval Refs #42")
        prompt = self.feature / "questions.md"
        prompt.write_text(f"---\ngate: analyze\nstatus: open\npresentation_id: P42a\nrevision: {reviewed}\n---\n"
                          + PRESENTED)
        if unreviewed == "presentation":
            tasks.write_text(tasks.read_text() + APPENDED)
        self.commit("docs(example): present approval Refs #42")
        prompt.write_text(prompt.read_text().replace("status: open", "status: answered"))
        if unreviewed == "approval":
            tasks.write_text(tasks.read_text() + APPENDED)
        if unreviewed:
            pending = pending.replace("converge: pending", "converge: in-progress")
        ledger.write_text(pending.replace("approval: pending", "approval: approved\napproved_by: reviewer")
                          .replace("human", "agent").replace("implement: pending", "implement: in-progress")
                          + f"- 2026-12-21 — approved for implementation by @reviewer: {approval_reference}\n")
        approval = self.commit("docs(example): record approval Refs #42")
        self.git("push", "origin", "HEAD")
        tasks.write_text(tasks.read_text().replace("[ ] T001", "[X] T001"))
        (self.work / "first.txt").write_text("first result\n")
        head = self.commit("feat(example): deliver first result (T001) Refs #42")
        self.assertEqual("first result", self.git("show", f"{head}:first.txt"))
        # Lose both the acknowledgement and the original checkout.
        subprocess.run(["git", "push", "origin", "HEAD"], cwd=self.work, env=self.env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(self.work)
        self.checkout()
        self.git("fetch", "-q", "origin")
        self.git("checkout", "-q", "-B", BRANCH, f"origin/{BRANCH}")
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.assertEqual("", self.git("status", "--porcelain"))
        self.start = int(time.time()) - 60
        self.env["SDD_SESSION_START"] = str(self.start)
        writer = dict(session="session-2", run=10, attempt=1, job=20, runner=30, launch=head,
                      repository=REPO, pr=43, ref=f"refs/heads/{BRANCH}", start=self.start)
        check = dict(origin="github-actions", workflow=11, run=12, attempt=1, job=13, check=14, sha=head)
        refs = self.git("ls-remote", "--heads", "origin").splitlines()
        advertised = {ref: sha for sha, ref in (line.split() for line in refs)}
        self.evidence = {
            "version": 1, "complete": True, "advertised": advertised,
            "approval": dict(repository=REPO, pr=43, feature=str(FEATURE), source=DECISION,
                             author="reviewer", role="write", edited=False, reviewed=reviewed,
                             transition=approval, round=1),
            "session": dict(caller=writer, active=[writer.copy()], latest_attempt=1,
                            workflow="dynamic/copilot-swe-agent/copilot", status="in_progress",
                            scope=["T002"], holds=[], triage=[], takeover=[]),
            "action": dict(event="resume", task="T002", head=dict(repository=REPO, ref=writer["ref"], sha=head),
                           base=dict(repository=REPO, ref="refs/heads/main", sha=base), local=head,
                           prerequisites=["T001"], required=[check],
                           validation=[dict(check, latest_attempt=1, result="success")]),
            "checkpoint": dict(tip=head, transitions=[dict(task="T001", commit=head, result="success",
                                                          validation=self.introduced(head, base))]),
            "policy": dict(refusals=[], exhausted=[], relays=[], automatic=False, conflicts=[]),
        }

    def introduced(self, commit, base=None):
        """The publisher's validation results on a task's introducing commit."""
        base = base or self.evidence["action"]["base"]["sha"]
        return [dict(origin="github-actions", workflow=11, run=12, attempt=1, latest_attempt=1, job=13, check=14,
                     sha=commit, base=base, result="success")]

    def resume(self, evidence, cli=None, *args):
        return subprocess.run([sys.executable, "-B", cli or self.work / CLI, "resume",
                               "--feature-dir", self.feature, "--format", "json", *args],
                              input=json.dumps(evidence), cwd=self.work, env=self.env,
                              text=True, capture_output=True, timeout=15)

    def before(self, task="T002", code=0):
        data = deepcopy(self.evidence)
        data["action"]["event"] = "before"
        args = ["--task", task] if task else []
        result = subprocess.run([sys.executable, "-B", self.work / CLI, "before",
                                 "--feature-dir", self.feature, "--format", "json", *args],
                                input=json.dumps(data), cwd=self.work, env=self.env,
                                text=True, capture_output=True, timeout=15)
        self.assertEqual(code, result.returncode, result.stderr or result.stdout)
        if code == 2:
            return
        report = json.loads(result.stdout)
        self.assertEqual("before", report["event"])
        self.assertEqual("stop" if code else "consistent", report["result"])
        self.assertEqual(None if code else task, report["task"])
        self.assertNotIn("next", report)
        return report

    def test_before_is_fresh_and_bound_to_requested_task(self):
        self.assertEqual(0, self.resume(self.evidence).returncode)
        self.assertEqual(["T002"], self.before()["scope"])
        self.before(None, code=2)
        self.before("T001", code=1)
        self.assertEqual(2, self.resume(self.evidence, None, "--task", "T002").returncode)
        for observed in (1, int(time.time())):
            self.evidence["readings"] = dict(context=500, usage=0, observed=observed)
            self.assertEqual(["T002"], self.before()["scope"])
        for key in ("refusals", "exhausted"):
            self.evidence["policy"][key] = ["platform"]
            self.before(code=1)
            self.evidence["policy"][key] = []
        self.evidence["action"]["validation"][0]["result"] = "failure"
        self.before(code=1)

    def test_before_timer_and_convergence_boundaries(self):
        self.env.pop("SDD_SESSION_START")
        self.env["TMPDIR"] = str(self.work.parent)
        self.before(code=1)
        for elapsed, code in ((46 * 60 + 15, 0), (47 * 60 + 1, 1), (60, 0)):
            start = int(time.time()) - elapsed
            self.env["SDD_SESSION_START"] = str(start)
            for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
                writer["start"] = start
            self.before(code=code)
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text().replace("gap_passes: 0", "gap_passes: 5"))
        self.advance()
        self.before(code=1)

    def finish_task(self, index):
        task = f"T{index:03d}"
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace(f"[ ] {task}", f"[X] {task}"))
        (self.work / f"{task}.txt").write_text("result\n")
        self.advance()
        checkpoint = self.evidence["checkpoint"]
        checkpoint["transitions"].append(dict(task=task, commit=checkpoint["tip"], result="success",
                                              validation=self.introduced(checkpoint["tip"])))
        self.evidence["action"]["prerequisites"].append(task)
        self.evidence["action"]["task"] = f"T{index + 1:03d}"

    def test_before_does_not_refill_the_launch_scope(self):
        self.prepare("".join(f"- [ ] T{i:03d} Task\n" for i in range(3, 12)))
        session = self.evidence["session"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = self.evidence["approval"]["transition"]
        session["scope"] = [f"T{i:03d}" for i in range(1, 11)]
        for index in range(2, 10):
            self.finish_task(index)
        self.assertEqual(["T010"], self.before("T010")["scope"])
        self.finish_task(10)
        self.before("T011", code=1)
        session["scope"] = ["T011"]
        self.before("T011", code=1)

    def test_before_stops_at_phase_end(self):
        self.prepare("## Phase 2\n- [ ] T003 Third\n")
        self.before()
        self.finish_task(2)
        self.before("T003", code=1)

    def status(self, raw="", fmt="json", code=0):
        result = subprocess.run([sys.executable, "-B", self.work / CLI, "status",
                                 "--feature-dir", self.feature, "--format", fmt],
                                input=raw, cwd=self.work, env=self.env, text=True, capture_output=True, timeout=15)
        self.assertEqual(code, result.returncode, result.stderr or result.stdout)
        self.assertNotIn("sensitive-value", result.stderr + result.stdout)
        if fmt == "text":
            return result.stdout
        report = json.loads(result.stdout)
        self.assertEqual("report" if not code else "stop", report["result"])
        self.assertEqual("status", report["event"])
        self.assertIsNone(report["task"])
        self.assertNotIn("next", report)
        return report

    def test_status_without_usable_observations_is_not_zero_progress(self):
        self.evidence["action"].update(event="status", task=None)
        raw = json.dumps(self.evidence)
        for data in ("", "{", "null", '{"complete":false,' + raw[1:],
                     json.dumps(dict(self.evidence, complete=False)),
                     json.dumps(dict(self.evidence, command="touch sensitive-value"))):
            with self.subTest(data=data[:10]):
                report = self.status(data)
                self.assertEqual(self.evidence["checkpoint"]["tip"], report["local"])
                self.assertIsNone(report["confirmed"])
                self.assertIn("confirmed", report["unknown"])
                self.assertTrue(report["reason"])
        text = self.status(fmt="text")
        self.assertIn("result=report", text)
        self.assertIn("unknown", text)
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_status_preserves_remote_facts_without_granting_work(self):
        action = self.evidence["action"]
        action.update(event="status", task=None)
        raw = json.dumps(self.evidence)
        self.assertIn("T001", self.status(raw, "text"))
        report = self.status(raw)
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual(action["head"]["sha"], report["head"])
        self.assertEqual(action["base"]["sha"], report["base"])
        self.assertFalse(report["unfinished"])
        self.assertEqual([], report["pending"])
        self.assertNotIn("confirmed", report["unknown"])
        self.assert_stop(self.evidence)
        self.evidence["session"]["holds"] = ["hold"]
        report = self.status(raw=json.dumps(self.evidence))
        self.assertEqual(["T001"], report["confirmed"])
        self.assertIn("holds", report["reason"])
        self.evidence["session"]["holds"] = []
        action["validation"][0]["result"] = "failure"
        self.assertEqual(["T001"], self.status(json.dumps(self.evidence))["confirmed"])
        (self.work / "second.txt").write_text("not published\n")
        report = self.status(json.dumps(self.evidence))
        self.assertTrue(report["unfinished"])
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual("?? second.txt", self.git("status", "--porcelain"))

    def test_status_reports_fact_sources_times_and_unavailable_reasons(self):
        self.evidence["action"].update(event="status", task=None)
        facts = {"local", "head", "base", "confirmed", "unproven", "pending", "unfinished"}
        before = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        partial = dict(self.evidence, complete=False)
        for data, retained in (("", {"local", "unfinished"}), (json.dumps(partial), {"local", "unfinished"}),
                               (json.dumps(self.evidence), facts)):
            with self.subTest(retained=sorted(retained), size=len(data)):
                report = self.status(data)
                self.assertEqual(retained, set(report["observed"]))
                for key, seen in report["observed"].items():
                    self.assertEqual({"source", "at"}, set(seen))
                    self.assertTrue(seen["source"])
                    self.assertLessEqual(before, seen["at"])
                    self.assertIsNotNone(report[key])
                missing = facts - retained
                self.assertEqual(missing, set(report["unknown"]))
                self.assertEqual(missing, set(report["unavailable"]))
                for reason in report["unavailable"].values():
                    self.assertEqual("Not observed: " + report["reason"], reason)
                text = self.status(data, "text")
                self.assertIn("observed={", text)
                self.assertIn('"at":"' if retained else "observed={}", text)
                for key in missing:
                    self.assertIn(f'"{key}":"Not observed: ', text)
                self.assertEqual("unavailable={}" in text, not missing)
        self.evidence["session"]["holds"] = ["hold"]
        report = self.status(json.dumps(self.evidence))
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual("first-parent history to the observed head with introducing-commit validation",
                         report["observed"]["confirmed"]["source"])
        self.assertEqual({}, report["unavailable"])

    def test_completion_requires_tests_on_the_introducing_commit(self):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"].append("T003")
        self.finish_task(2)
        transition = self.evidence["checkpoint"]["transitions"][-1]
        tip, first = transition["commit"], self.evidence["checkpoint"]["transitions"][0]["commit"]
        self.assertEqual("T003", json.loads(self.resume(self.evidence).stdout)["task"])
        current = self.evidence["action"]["validation"][0]
        cases = dict(missing=None, empty=[], parent=[dict(self.introduced(tip)[0], sha=self.git("rev-parse", "HEAD^"))],
                     failed=[dict(self.introduced(tip)[0], result="failure")],
                     superseded=[dict(self.introduced(tip)[0], latest_attempt=2)],
                     earlier=self.introduced(first), unrelated_base=self.introduced(tip, tip))
        for name, records in cases.items():
            with self.subTest(case=name):
                data = deepcopy(self.evidence)
                data["checkpoint"]["transitions"][-1]["validation"] = records
                self.assertEqual(dict(current, result="success"), data["action"]["validation"][0])
                result = self.resume(data)
                self.assertEqual(1, result.returncode, result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual("stop", report["result"])
                self.assertEqual(["T001"], report["confirmed"])
                self.assertEqual(["T002"], report["unproven"])
                self.assertIn("introducing commit", report["reason"])
                data["action"].update(event="status", task=None)
                report = self.status(json.dumps(data))
                self.assertEqual((["T001"], ["T002"]), (report["confirmed"], report["unproven"]))
                self.assertIn("introducing commit", report["reason"])
        data = deepcopy(self.evidence)
        data["checkpoint"]["transitions"][-1]["validation"] = [dict(self.introduced(tip)[0], run="12")]
        self.assertIsNone(json.loads(self.resume(data).stdout)["confirmed"])

    def test_direct_introducing_result_must_descend_from_its_tested_base(self):
        action, first = self.evidence["action"], self.evidence["checkpoint"]["transitions"][0]
        introducing = first["commit"]
        checkout = str(self.work.parent / "base")
        self.git("worktree", "add", "--detach", checkout, "origin/main")
        (Path(checkout) / "later.txt").write_text("later\n")
        self.git("-C", checkout, "add", "later.txt")
        self.git("-C", checkout, "commit", "-qm", "later base")
        self.git("-C", checkout, "push", "origin", "HEAD:refs/heads/main")
        later = self.git("rev-parse", "origin/main")
        self.evidence["advertised"]["refs/heads/main"] = action["base"]["sha"] = later
        self.git("merge", "--no-edit", "origin/main")
        self.git("push", "origin", "HEAD")
        head = self.git("rev-parse", "HEAD")
        self.observe_head(head)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = head
        self.assertEqual(["T001"], json.loads(self.resume(self.evidence).stdout)["confirmed"])
        self.assertNotEqual(later, self.git("merge-base", later, introducing))
        cases = dict(later_base=self.introduced(introducing, later),
                     merge_order=[dict(self.introduced(introducing, later)[0],
                                       sha=self.git("commit-tree", "HEAD^{tree}", "-p", introducing,
                                                    "-p", later, "-m", "test merge"))])
        # Correct ordered parents don't prove content: neither side's own tree nor an extra edit is the merge.
        (self.work / "extra.txt").write_text("never part of either side\n")
        self.git("add", "extra.txt")
        for name, tree in dict(without_base=introducing + "^{tree}", without_task=later + "^{tree}",
                               extra=self.git("write-tree")).items():
            cases[name] = [dict(self.introduced(introducing, later)[0],
                                sha=self.git("commit-tree", tree, "-p", later, "-p", introducing, "-m", "test merge"))]
        self.git("rm", "-qf", "extra.txt")
        for name, records in cases.items():
            with self.subTest(case=name):
                data = deepcopy(self.evidence)
                data["checkpoint"]["transitions"][0]["validation"] = records
                result = self.resume(data)
                self.assertEqual(1, result.returncode, result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual(([], ["T001"]), (report["confirmed"], report["unproven"]))
                self.assertIn("introducing commit", report["reason"])
        data = deepcopy(self.evidence)
        data["checkpoint"]["transitions"][0]["validation"] = [dict(
            self.introduced(introducing, later)[0],
            sha=self.git("commit-tree", "HEAD^{tree}", "-p", later, "-p", introducing, "-m", "test merge"))]
        self.assertEqual(["T001"], json.loads(self.resume(data).stdout)["confirmed"])

    def integrate(self, path, content, resolve=None):
        """Advance main with one file, then record a base integration on the branch after confirmed T001."""
        checkout = str(self.work.parent / f"base-{path}")
        self.git("worktree", "add", "--detach", checkout, "origin/main")
        (Path(checkout) / path).write_text(content)
        self.git("-C", checkout, "add", path)
        self.git("-C", checkout, "commit", "-qm", "later base")
        self.git("-C", checkout, "push", "origin", "HEAD:refs/heads/main")
        later = self.git("rev-parse", "origin/main")
        self.evidence["advertised"]["refs/heads/main"] = self.evidence["action"]["base"]["sha"] = later
        merged = subprocess.run(["git", "merge", "--no-edit", "origin/main"], cwd=self.work, env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(resolve is not None, merged.returncode != 0, merged.stdout)
        if resolve is not None:
            (self.work / path).write_text(resolve)
            self.git("add", path)
            self.git("commit", "-q", "--no-edit")
        self.git("push", "origin", "HEAD")
        head = self.git("rev-parse", "HEAD")
        self.observe_head(head)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = head
        return head

    def test_base_integration_requires_its_exact_clean_merge(self):
        paths = [self.work / CLI] + ([ROOT / CLI] if (ROOT / CLI).exists() else [])

        def check(code, reason=None):
            for path in paths:
                with self.subTest(cli=path):
                    result = self.resume(self.evidence, path)
                    self.assertEqual(code, result.returncode, result.stderr or result.stdout)
                    report = json.loads(result.stdout)
                    # Work confirmed before the integration stays confirmed; nothing from it onward is credited.
                    self.assertEqual((["T001"], []), (report["confirmed"], report["unproven"]))
                    if code:
                        self.assertEqual(("stop", "maintainer", None, reason),
                                         (report["result"], report["actor"], report["task"], report["reason"]))
                    else:
                        self.assertEqual(("consistent", "T002"), (report["result"], report["task"]))

        clean = self.integrate("later.txt", "later\n")
        check(0)
        extra = "Reconcile a base integration that differs from its clean merge"
        (self.work / "unrelated.txt").write_text("never part of either side\n")
        self.git("add", "unrelated.txt")
        forged = self.git("commit-tree", self.git("write-tree"), "-p", f"{clean}^1", "-p", f"{clean}^2",
                          "-m", "integrate main")
        self.git("reset", "-q", "--hard", forged)
        self.git("push", "-q", "-f", "origin", "HEAD")
        self.observe_head(forged)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = forged
        check(1, extra)
        # A later task tick does not make the unverified integration creditable.
        self.finish_task(2)
        check(1, extra)

        self.prepare()
        self.integrate("first.txt", "base result\n", resolve="both results\n")
        check(1, "Await maintainer reconciliation of the conflicted base integration")

    def forge_integration(self, clean, change):
        """Replace a clean base integration with one carrying an extra change on the same ordered parents."""
        change()
        self.git("add", "-A")
        forged = self.git("commit-tree", self.git("write-tree"), "-p", f"{clean}^1", "-p", f"{clean}^2",
                          "-m", "integrate main")
        self.git("reset", "-q", "--hard", forged)
        self.git("push", "-q", "-f", "origin", "HEAD")
        self.observe_head(forged)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = forged
        return forged

    def rejected_integrations(self):
        """Rejected base integrations after tested T001, each followed by a tested T002 tick."""
        def edit(name, old, new):
            path = self.feature / name
            return lambda: path.write_text(path.read_text().replace(old, new))

        return dict(
            spec=(lambda: edit("spec.md", "order.\n", "order.\nAlso deliver more.\n")(),
                  "Reapprove changed design artifacts"),
            task_intent=(lambda: edit("tasks.md", "first result", "weaker check")(),
                         "Reconcile changed task wording or verification lines"),
            ledger=(lambda: edit("gates.md", "approved_by: reviewer", "approved_by: someone")(),
                    "Reconcile the approved ledger, round and human decision"),
            extra=(lambda: (self.work / "unrelated.txt").write_text("never part of either side\n"),
                   "Reconcile a base integration that differs from its clean merge"),
            conflict=(None, "Await maintainer reconciliation of the conflicted base integration"))

    def integrate_then_tick(self, change=None):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"] = ["T002", "T003"]
        if change is None:
            self.integrate("first.txt", "base result\n", resolve="both results\n")
        else:
            clean = self.integrate("later.txt", "later\n")
            if change:
                self.forge_integration(clean, change)
        self.finish_task(2)

    def published_reads(self):
        """Host reads whose assignment lists every commit published since launch."""
        reads = self.host_reads()
        launch = self.evidence["session"]["caller"]["launch"]
        reads[0]["published"] = self.git("rev-list", "--first-parent", "--reverse",
                                         f"{launch}..{self.evidence['action']['head']['sha']}").split()
        return reads

    def test_rejected_base_integration_keeps_only_the_verified_prefix(self):
        paths = [self.work / CLI] + ([ROOT / CLI] if (ROOT / CLI).exists() else [])

        def check(code, reason, confirmed, unproven, evidence=None):
            for path in paths:
                with self.subTest(cli=path):
                    result = self.resume(evidence or self.evidence, path)
                    self.assertEqual(code, result.returncode, result.stderr or result.stdout)
                    report = json.loads(result.stdout)
                    self.assertEqual((confirmed, unproven), (report["confirmed"], report["unproven"]))
                    if code:
                        self.assertEqual(("stop", "maintainer", None, reason),
                                         (report["result"], report["actor"], report["task"], report["reason"]))
                    else:
                        self.assertEqual(("consistent", "T003"), (report["result"], report["task"]))

        # Clean control: a clean integration credits tested ticks on both sides of it.
        self.integrate_then_tick(False)
        check(0, None, ["T001", "T002"], [])
        # Every refusal of the integration keeps tested T001 from before it and never credits T002 after it.
        for case, (change, reason) in self.rejected_integrations().items():
            with self.subTest(case=case):
                self.integrate_then_tick(change)
                check(1, reason, ["T001"], [])
                # Unavailable evidence for the earlier tick leaves it unproven; malformed evidence credits nothing.
                first = self.evidence["checkpoint"]["transitions"][0]
                for records, confirmed, unproven in ((None, [], ["T001"]),
                                                     ([dict(self.introduced(first["commit"])[0], run="12")],
                                                      None, None)):
                    data = deepcopy(self.evidence)
                    data["checkpoint"]["transitions"][0]["validation"] = records
                    check(1, reason, confirmed, unproven, data)

    def reapprove(self, source=None):
        """A second approval of a design whose T001 was ticked and tested under the first, then a tested T002."""
        source = source or DECISION.replace("101", "102")
        ledger, prompt = self.feature / "gates.md", self.feature / "questions.md"
        approved = ledger.read_text()
        ledger.write_text(approved.replace("approval: approved\napproved_by: reviewer\n", "approval: pending\n")
                          .replace("awaiting: agent", "awaiting: human"))
        reviewed = self.commit("docs(example): request reapproval Refs #42")
        prompt.write_text(f"---\ngate: analyze\nstatus: open\npresentation_id: P42b\nrevision: {reviewed}\n---\n"
                          + PRESENTED)
        self.commit("docs(example): present reapproval Refs #42")
        prompt.write_text(prompt.read_text().replace("status: open", "status: answered"))
        ledger.write_text(approved + f"- 2026-12-22 — approved for implementation by @reviewer: {source}\n")
        transition = self.commit("docs(example): record reapproval Refs #42")
        self.git("push", "origin", "HEAD")
        self.observe_head(transition)
        session = self.evidence["session"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = transition
        self.evidence["approval"].update(source=source, reviewed=reviewed, transition=transition, round=2)
        first = self.evidence["checkpoint"]["transitions"][0]
        self.evidence["checkpoint"]["transitions"] = []
        self.finish_task(2)
        return first

    def reapproved_reads(self):
        reads = self.published_reads()
        reads[0]["round"] = 2
        reads[1]["approval"].update(id=102, html_url=self.evidence["approval"]["source"])
        return reads

    def test_reapproval_never_credits_a_tick_from_before_it(self):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"] = ["T002", "T003"]
        first = self.reapprove()
        paths = [self.work / CLI] + ([ROOT / CLI] if (ROOT / CLI).exists() else [])
        unproven = "Verify tests on the introducing commit of each completed task"
        # T001 has no transition under this approval to test, so it stays unproven; T002 was tested under it.
        for path in paths:
            with self.subTest(path=str(path)):
                result = self.resume(self.evidence, path)
                self.assertEqual(1, result.returncode, result.stderr or result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual((unproven, [], ["T002"], ["T001"]),
                                 (report["reason"], report["scope"], report["confirmed"], report["unproven"]))
        result, _ = self.host_resume(self.reapproved_reads(), self.reapproved_reads())
        self.assert_inspection(result)
        self.assertEqual(unproven, result["reason"])
        self.assert_facts(result, **self.tips(), confirmed=["T002"], unproven=["T001"], pending=[])
        # Host and child must agree; neither copies the other's claims.
        good = json.loads(self.resume(self.evidence).stdout)
        for claims in (dict(confirmed=["T001", "T002"], unproven=[]), dict(confirmed=["T002"], unproven=[])):
            with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                    [], 1, json.dumps(dict(good, **claims)), "")):
                result, _ = self.host_resume(self.reapproved_reads(), self.reapproved_reads())
            self.assertEqual(unproven, result["reason"])
            self.assert_facts(result, **self.tips(), pending=[])
        # The first approval's T001 record can't stand in for a transition under this one.
        self.evidence["checkpoint"]["transitions"].insert(0, first)
        for path in paths:
            with self.subTest(path=str(path), stale=True):
                report = json.loads(self.resume(self.evidence, path).stdout)
                self.assertEqual(("stop", None), (report["result"], report["confirmed"]))
        result, _ = self.host_resume(self.reapproved_reads(), self.reapproved_reads())
        self.assert_inspection(result)
        self.assertIsNone(result["confirmed"])

    def test_reapproval_with_a_named_reply_keeps_only_the_proven_prefix(self):
        self.prepare("- [ ] T003 Third\n- [ ] T004 Fourth\n")
        self.evidence["session"]["scope"] = ["T002", "T003", "T004"]
        self.reapprove()
        clean = self.integrate("later.txt", "later\n")
        self.forge_integration(clean, self.rejected_integrations()["extra"][0])
        self.evidence["session"]["scope"] = ["T003", "T004"]
        self.finish_task(3)
        reason = self.rejected_integrations()["extra"][1]

        def reads(body):
            first = self.reapproved_reads()
            first[1]["approval"]["body"] = body
            return first, deepcopy(first)

        # The reapproval's named reply: the refused integration keeps T002 and the earlier, untested T001.
        result, _ = self.host_resume(*reads("@copilot+claude-opus-5.5:high P42b Q5: A"))
        self.assert_inspection(result)
        self.assertEqual(reason, result["reason"])
        self.assert_facts(result, **self.tips(), confirmed=["T002"], unproven=["T001"], pending=[])
        # A reply naming the first approval's presentation is stale for this one.
        result, _ = self.host_resume(*reads("@copilot P42a Q5: A"))
        self.assertEqual("Verify the original unedited human approval and current write access", result["reason"])
        self.assert_facts(result, **self.tips(), pending=[])
        # Unavailable host reads of the integration credit nothing.
        with patch.object(ordinary_host.ordinary, "merged_tree", side_effect=subprocess.CalledProcessError(
                128, "git")):
            result, _ = self.host_resume(*reads("@copilot P42b Q5: A"))
        self.assertEqual(reason, result["reason"])
        self.assert_facts(result, **self.tips(), pending=[])

    def test_host_rejects_an_approval_consumed_by_an_earlier_round(self):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"] = ["T002", "T003"]
        self.reapprove(DECISION)
        reason = "Verify the reviewed revision, approval round and decision source"
        # The first round's reply, simple or named, can't approve the second round's presentation.
        for body in ("@copilot approve", "@copilot P42b Q5: A"):
            with self.subTest(body=body):
                first = self.reapproved_reads()
                first[1]["approval"].update(id=101, html_url=DECISION, body=body)
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)
                self.assertEqual(([], reason), (result["scope"], result["reason"]))
                self.assertIsNone(result["confirmed"])

    def test_host_credits_a_current_round_approval(self):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"] = ["T002", "T003"]
        self.reapprove()
        unproven = "Verify tests on the introducing commit of each completed task"
        # Control: the second round's own reply, simple or named, still verifies its approval and progress.
        for body in ("@copilot approve", "@copilot P42b Q5: A"):
            with self.subTest(body=body):
                first = self.reapproved_reads()
                first[1]["approval"]["body"] = body
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)
                self.assertEqual(unproven, result["reason"])
                self.assert_facts(result, **self.tips(), confirmed=["T002"], unproven=["T001"], pending=[])

    def test_host_keeps_the_prefix_before_a_rejected_base_integration(self):
        tips = self.tips

        # Clean control: the host credits tested ticks on both sides of a clean integration.
        self.integrate_then_tick(False)
        result, _ = self.host_resume(self.published_reads(), self.published_reads())
        self.assertEqual(("consistent", "T003"), (result["result"], result["task"]), result)
        self.assert_facts(result, **tips(), confirmed=["T001", "T002"], unproven=[], pending=[])
        for case, (change, reason) in self.rejected_integrations().items():
            if case in ("spec", "task_intent"):
                # Approval drift stops the host before it acts; the child still runs to prove the prefix.
                reason = "Resolve approval transition, scope or design drift"
            with self.subTest(case=case):
                self.integrate_then_tick(change)
                result, _ = self.host_resume(self.published_reads(), self.published_reads())
                self.assert_inspection(result)
                self.assertEqual(("maintainer", reason), (result["actor"], result["reason"]))
                # The host's own history agrees on the prefix before the integration, never the later tick.
                self.assert_facts(result, **tips(), confirmed=["T001"], unproven=[], pending=[])
                child = json.loads(self.resume(self.evidence).stdout)
                for claims in (dict(confirmed=["T001", "T002"], unproven=[]), dict(confirmed=[], unproven=["T001"])):
                    with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                            [], 1, json.dumps(dict(child, **claims)), "")):
                        result, _ = self.host_resume(self.published_reads(), self.published_reads())
                    self.assertEqual(reason, result["reason"])
                    self.assert_facts(result, **tips(), pending=[])
                # Without its own verdict on the integration the host credits nothing; a changed feature
                # directory is its own verdict and needs no merge evidence.
                with patch.object(ordinary_host.ordinary, "merged_tree", side_effect=subprocess.CalledProcessError(
                        128, "git")):
                    result, _ = self.host_resume(self.published_reads(), self.published_reads())
                self.assertEqual(reason, result["reason"])
                verdict = {} if case in ("extra", "conflict") else dict(confirmed=["T001"], unproven=[])
                self.assert_facts(result, **tips(), **verdict, pending=[])
                # The drift refusal keeps an empty action scope and never credits the later tick.
                self.assertEqual([], result["scope"])

    def test_host_verifies_every_base_integration_after_a_successful_child(self):
        tips = self.tips

        def integrate(change, tick):
            self.prepare("- [ ] T003 Third\n")
            self.evidence["session"]["scope"] = ["T002", "T003"]
            if change is None:
                self.integrate("first.txt", "base result\n", resolve="both results\n")
            else:
                clean = self.integrate("later.txt", "later\n")
                if change:
                    self.forge_integration(clean, change)
            if tick:
                self.finish_task(2)
            # What an installed check that skipped the integration rule would claim: success on every tick.
            ticked = ["T001", "T002"] if tick else ["T001"]
            remaining = [task for task in ("T002", "T003") if task not in ticked]
            child = json.loads(self.resume(self.evidence).stdout)
            return dict(child, result="consistent", actor="agent", reason="Ordinary checks agree", confirmed=ticked,
                        unproven=[], task=remaining[0], scope=remaining, pending=[], unfinished=False)

        def succeed(claims):
            with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                    [], 0, json.dumps(claims), "")):
                return self.host_resume(self.published_reads(), self.published_reads())[0]

        def progress(prefix):
            with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
                return ordinary_host.host_progress(FEATURE, self.evidence, prefix=prefix)

        cases = self.rejected_integrations()
        for tick in (True, False):
            # Clean control, with and without a later tick: every merge is the exact clean base integration.
            with self.subTest(case="clean", tick=tick):
                claims = integrate(False, tick)
                for result in (self.host_resume(self.published_reads(), self.published_reads())[0], succeed(claims)):
                    self.assertEqual(("consistent", claims["task"], claims["scope"]),
                                     (result["result"], result["task"], result["scope"]), result)
                    self.assert_facts(result, **tips(), confirmed=claims["confirmed"], unproven=[], pending=[])
            for case in ("extra", "conflict"):
                change, reason = cases[case]
                with self.subTest(case=case, tick=tick):
                    claims = integrate(change, tick)
                    # The host's own history ends at the rejected integration on every path, not only on refusal.
                    with self.assertRaises(ordinary_host.Rejected) as refused:
                        progress(False)
                    self.assertEqual((reason, dict(confirmed=["T001"], unproven=[])),
                                     (str(refused.exception), refused.exception.progress))
                    self.assertEqual(dict(confirmed=["T001"], unproven=[]), progress(True))
                    result = succeed(claims)
                    self.assert_inspection(result)
                    self.assertEqual(("maintainer", reason, []), (result["actor"], result["reason"], result["scope"]))
                    # Only the prefix both checks verify is kept; a claimed later tick leaves nothing creditable.
                    verdict = {} if tick else dict(confirmed=["T001"], unproven=[])
                    self.assert_facts(result, **tips(), **verdict, pending=[])
                    with patch.object(ordinary_host.ordinary, "merged_tree", side_effect=subprocess.CalledProcessError(
                            128, "git")):
                        result = succeed(claims)
                    self.assert_inspection(result)
                    self.assertEqual(("maintainer", []), (result["actor"], result["scope"]))
                    self.assert_facts(result, **tips(), pending=[])

    def merged_transition(self, tick):
        """Rewrite the approval transition as a merge of its parent and a side commit, then retick tested T001.

        The side commit is the base, or with tick a T002 tick that the merge carries but no first-parent commit made.
        """
        transition = self.evidence["approval"]["transition"]
        parent, side = self.git("rev-parse", f"{transition}^"), self.evidence["action"]["base"]["sha"]
        tasks = self.feature / "tasks.md"

        def tick_second():
            tasks.write_text(tasks.read_text().replace("[ ] T002", "[X] T002"))
            (self.work / "T002.txt").write_text("result\n")
            self.git("add", "-A")

        if tick:
            self.git("checkout", "-q", "--detach", parent)
            tick_second()
            side = self.commit("feat(example): deliver second result (T002) Refs #42")
        self.git("checkout", "-q", "--detach", transition)
        if tick:
            tick_second()
        merge = self.git("commit-tree", self.git("write-tree"), "-p", parent, "-p", side, "-m", "record approval")
        self.git("checkout", "-q", "-B", BRANCH, merge)
        tasks.write_text(tasks.read_text().replace("[ ] T001", "[X] T001"))
        (self.work / "first.txt").write_text("first result\n")
        head = self.commit("feat(example): deliver first result (T001) Refs #42")
        self.git("push", "-q", "-f", "origin", "HEAD")
        self.evidence["approval"]["transition"] = merge
        self.observe_head(head)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = head
        self.evidence["checkpoint"]["transitions"] = [dict(task="T001", commit=head, result="success",
                                                           validation=self.introduced(head))]
        return merge

    def test_host_verifies_the_approval_transition_before_counting_its_task_state(self):
        tips = self.tips
        reason = "Reconcile a merge outside the observed base history"

        def progress(prefix):
            with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
                return ordinary_host.host_progress(FEATURE, self.evidence, prefix=prefix)

        def succeed():
            # What an installed check that skipped the transition's own merge rule would claim.
            claims = dict(json.loads(self.resume(self.evidence).stdout), result="consistent", actor="agent",
                          reason="Ordinary checks agree", confirmed=["T001"], unproven=[], task="T002",
                          scope=["T002"], pending=[], unfinished=False)
            with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                    [], 0, json.dumps(claims), "")):
                return self.host_resume(self.published_reads(), self.published_reads())[0]

        # Controls: a single-parent transition, alone or before a later clean base integration, keeps its progress.
        for later in (False, True):
            with self.subTest(case="single-parent", later=later):
                self.prepare()
                if later:
                    self.integrate("later.txt", "later\n")
                transition = self.evidence["approval"]["transition"]
                self.assertEqual(1, len(self.git("show", "-s", "--format=%P", transition).split()))
                self.assertEqual(dict(confirmed=["T001"], unproven=[]), progress(False))
                for result in (self.host_resume(self.published_reads(), self.published_reads())[0], succeed()):
                    self.assertEqual(("consistent", "T002"), (result["result"], result["task"]), result)
                    self.assert_facts(result, **tips(), confirmed=["T001"], unproven=[], pending=[])
        for tick in (False, True):
            with self.subTest(case="merge", tick=tick):
                self.prepare()
                merge = self.merged_transition(tick)
                self.assertEqual(2, len(self.git("show", "-s", "--format=%P", merge).split()))
                # The host refuses the unchecked merge itself and counts none of its task state, on every path.
                with self.assertRaises(ordinary_host.Rejected) as refused:
                    progress(False)
                self.assertEqual((reason, None), (str(refused.exception), refused.exception.progress))
                self.assertIsNone(progress(True))
                if tick:
                    continue
                result = succeed()
                self.assert_inspection(result)
                self.assertEqual(("maintainer", reason, []), (result["actor"], result["reason"], result["scope"]))
                self.assert_facts(result, **tips(), pending=[])
                # The installed check refuses the same merge; nothing is credited from it either.
                result = self.host_resume(self.published_reads(), self.published_reads())[0]
                self.assert_inspection(result)
                self.assertEqual(("maintainer", []), (result["actor"], result["scope"]))
                self.assert_facts(result, **tips(), pending=[])

    def publish_rewrite(self, head, transition, introducing):
        """Publish a rewritten branch at head with its approval transition and tested T001 tick."""
        self.git("checkout", "-q", "-B", BRANCH, head)
        self.git("push", "-q", "-f", "origin", "HEAD")
        self.evidence["approval"]["transition"] = transition
        self.observe_head(head)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = head
        self.evidence["checkpoint"]["transitions"] = [dict(task="T001", commit=introducing, result="success",
                                                           validation=self.introduced(introducing))]

    def unrelated_review(self):
        """Replay the branch so the presentation names a reviewed sibling, never an ancestor of the approval parent."""
        approval = self.evidence["approval"]
        reviewed, transition = approval["reviewed"], approval["transition"]
        sibling = self.git("commit-tree", f"{reviewed}^{{tree}}", "-p", f"{reviewed}^",
                           "-m", "docs(example): request approval elsewhere Refs #42")
        prompt = self.feature / "questions.md"
        self.git("checkout", "-q", "--detach", reviewed)
        for sha in self.git("rev-list", "--reverse", f"{reviewed}..{self.evidence['action']['head']['sha']}").split():
            self.git("checkout", sha, "--", ".")
            if prompt.exists():
                prompt.write_text(prompt.read_text().replace(reviewed, sibling))
            head = self.commit(self.git("show", "-s", "--format=%s", sha))
            transition = head if sha == approval["transition"] else transition
        approval["reviewed"] = sibling
        self.publish_rewrite(head, transition, head)

    def side_transition(self):
        """Leave the approval transition reachable only through a merge's side parent.

        A newer first-parent T001 tick from its parent, with another ledger line, and a merge with a third ledger keep
        the newest approved ledger stretch starting at the original transition.
        """
        transition, head = self.evidence["approval"]["transition"], self.evidence["action"]["head"]["sha"]
        ledger = self.feature / "gates.md"
        self.git("checkout", "-q", "--detach", f"{transition}^")
        self.git("checkout", head, "--", ".")
        later = int(time.time()) + 600
        try:
            for index, line in enumerate(("progress noted", "merged")):
                stamp = f"{later + 600 * index} +0000"
                self.env.update(GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
                ledger.write_text(ledger.read_text() + f"- 2026-12-22 — {line}\n")
                if index == 0:
                    side = self.commit("feat(example): deliver first result (T001) Refs #42")
                else:
                    self.git("add", "-A")
                    merge = self.git("commit-tree", self.git("write-tree"), "-p", side, "-p", head,
                                     "-m", "merge the approved history")
        finally:
            for key in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
                self.env.pop(key, None)
        self.publish_rewrite(merge, transition, side)
        with chdir(self.work):
            self.assertEqual(transition, ordinary_host.sdd_gates.approved_commit(str(FEATURE), merge))
        self.assertNotIn(transition, self.git("rev-list", "--first-parent", merge).split())

    def test_host_matches_installed_approval_ancestry_and_first_parent_chain(self):
        tips = self.tips

        def approval():
            reads = self.published_reads()
            with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
                ordinary_host.verify_approval(FEATURE, reads[1], reads[2])

        def progress(prefix):
            with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
                return ordinary_host.host_progress(FEATURE, self.evidence, prefix=prefix)

        def succeed():
            # What an installed check that skipped the reviewed ancestry and first-parent rules would claim.
            claims = dict(json.loads(self.resume(self.evidence).stdout), result="consistent", actor="agent",
                          reason="Ordinary checks agree", confirmed=["T001"], unproven=[], task="T002",
                          scope=["T002"], pending=[], unfinished=False, head=self.evidence["action"]["head"]["sha"],
                          local=self.evidence["action"]["local"])
            with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                    [], 0, json.dumps(claims), "")):
                return self.host_resume(self.published_reads(), self.published_reads())[0]

        # Control: a linear history whose reviewed revision precedes the approval keeps its checks and progress.
        with self.subTest(case="linear"):
            approval()
            for prefix in (False, True):
                self.assertEqual(dict(confirmed=["T001"], unproven=[]), progress(prefix))
            for result in (self.host_resume(self.published_reads(), self.published_reads())[0], succeed()):
                self.assertEqual(("consistent", "T002"), (result["result"], result["task"]), result)
                self.assert_facts(result, **tips(), confirmed=["T001"], unproven=[], pending=[])
        cases = dict(reviewed=(self.unrelated_review, "Verify the reviewed revision, approval round and decision source",
                               "Locate the actual approval transition after review"),
                     side=(self.side_transition, "Reconcile complete approval and launch history",
                           "Reconcile complete approval and launch history"))
        for case, (change, reason, installed) in cases.items():
            with self.subTest(case=case):
                self.prepare()
                change()
                # The installed verifier refuses the same history.
                child = self.resume(self.evidence)
                self.assertEqual((1, installed), (child.returncode, json.loads(child.stdout)["reason"]), child.stdout)
                with self.assertRaises(ordinary_host.Stop) as stopped:
                    approval()
                self.assertEqual(reason, str(stopped.exception))
                if case == "side":
                    # No prefix of a history the installed check rejects is credited.
                    for prefix in (False, True):
                        self.assertIsNone(progress(prefix))
                for result in (succeed(), self.host_resume(self.published_reads(), self.published_reads())[0]):
                    self.assert_inspection(result)
                    self.assertEqual(("maintainer", []), (result["actor"], result["scope"]), result)
                    self.assertIsNone(result["confirmed"], result)
                    self.assertIsNone(result["unproven"], result)

    def test_later_unavailable_evidence_keeps_the_prefix_before_a_rejected_integration(self):
        tips = self.tips
        genuine = self.introducing_reads

        def reads_for(commit, state):
            def introducing(*args, head_sha, **kwargs):
                page = genuine(*args, head_sha=head_sha, **kwargs)
                if head_sha == commit and state == "unavailable":
                    page.update(total_count=0, workflow_runs=[])
                elif head_sha == commit:
                    page["workflow_runs"][0].update(status="in_progress", conclusion=None)
                return page
            return introducing

        # Clean control: with all evidence available, the host credits tested ticks on both sides.
        self.integrate_then_tick(False)
        result, _ = self.host_resume(self.published_reads(), self.published_reads())
        self.assertEqual(("consistent", "T003"), (result["result"], result["task"]), result)
        self.assert_facts(result, **tips(), confirmed=["T001", "T002"], unproven=[], pending=[])
        for case, (change, reason) in self.rejected_integrations().items():
            if case in ("spec", "task_intent"):
                reason = "Resolve approval transition, scope or design drift"
            self.integrate_then_tick(change)
            earlier, later = (item["commit"] for item in self.evidence["checkpoint"]["transitions"])
            for state in ("unavailable", "changed"):
                with self.subTest(case=case, state=state):
                    # Evidence for T002, after the refused integration, can neither erase T001 nor earn credit.
                    with patch.object(self, "introducing_reads", reads_for(later, state)):
                        result, _ = self.host_resume(self.published_reads(), self.published_reads())
                    self.assert_inspection(result)
                    self.assertEqual(("maintainer", reason, []), (result["actor"], result["reason"], result["scope"]))
                    self.assert_facts(result, **tips(), confirmed=["T001"], unproven=[], pending=[])
                    # The same change to T001's own evidence still credits nothing.
                    with patch.object(self, "introducing_reads", reads_for(earlier, state)):
                        result, _ = self.host_resume(self.published_reads(), self.published_reads())
                    self.assert_inspection(result)
                    self.assertEqual(("maintainer", []), (result["actor"], result["scope"]))
                    self.assert_facts(result, **tips(), pending=[])

    def test_malformed_later_transitions_keep_the_prefix_before_a_rejected_integration(self):
        tips = self.tips

        def progress():
            with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
                return ordinary_host.host_progress(FEATURE, self.evidence, prefix=True)

        def drop(index, field):
            def change(transitions):
                del transitions[index][field]
            return change

        prefix = dict(confirmed=["T001"], unproven=[])
        for case, (change, reason) in self.rejected_integrations().items():
            if case in ("spec", "task_intent"):
                reason = "Resolve approval transition, scope or design drift"
            self.integrate_then_tick(change)
            good = deepcopy(self.evidence)
            # A record known to follow the refused integration is never read: malformed, it can't erase T001.
            # A malformed prefix record, or one whose position is unclear, can't earn credit.
            for name, edit, verdict in (("unchanged", lambda transitions: None, prefix),
                                        ("later task", drop(1, "task"), prefix),
                                        ("later validation", drop(1, "validation"), prefix),
                                        ("unclear later commit", drop(1, "commit"), None),
                                        ("prefix task", drop(0, "task"), None)):
                with self.subTest(case=case, record=name):
                    self.evidence = deepcopy(good)
                    edit(self.evidence["checkpoint"]["transitions"])
                    self.assertEqual(verdict, progress())
                    result, _ = self.host_resume(self.published_reads(), self.published_reads())
                    self.assert_inspection(result)
                    self.assertEqual(("maintainer", []), (result["actor"], result["scope"]))
                    if verdict is not None:
                        self.assertEqual(reason, result["reason"])
                    self.assert_facts(result, **tips(), **(verdict or {}), pending=[])

    def test_host_progress_requires_a_successful_transition(self):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"] = ["T002", "T003"]
        self.finish_task(2)
        good = deepcopy(self.evidence)

        def progress(prefix):
            with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
                return ordinary_host.host_progress(FEATURE, self.evidence, prefix=prefix)

        # Success control: both tested transitions are confirmed, and the host credits what the child agrees on.
        for prefix in (False, True):
            self.assertEqual(dict(confirmed=["T001", "T002"], unproven=[]), progress(prefix))
        result, _ = self.host_resume(self.published_reads(), self.published_reads())
        self.assertEqual(("consistent", "T003"), (result["result"], result["task"]), result)
        self.assert_facts(result, **self.tips(), confirmed=["T001", "T002"], unproven=[], pending=[])
        child = json.loads(self.resume(self.evidence).stdout)
        # A passing check never stands in for a transition that wasn't itself a success; T002 keeps its proof.
        mismatch = "Verify the tested commit for every task transition"
        missing = "Refresh missing or unexpected transition fields"
        for case, state, reason in (("failure", "failure", mismatch), ("missing", None, missing),
                                    ("reopened", "reopened", mismatch)):
            with self.subTest(case=case):
                self.evidence = deepcopy(good)
                first = self.evidence["checkpoint"]["transitions"][0]
                if state is None:
                    del first["result"]
                else:
                    first["result"] = state
                for prefix in (False, True):
                    self.assertEqual(dict(confirmed=["T002"], unproven=["T001"]), progress(prefix))
                result, _ = self.host_resume(self.published_reads(), self.published_reads())
                self.assert_inspection(result)
                self.assertEqual(("maintainer", reason, []), (result["actor"], result["reason"], result["scope"]))
                self.assert_facts(result, **self.tips(), pending=[])
                # Even a child that claims the earlier proof can't make the host credit the failed transition.
                with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                        [], 0, json.dumps(child), "")):
                    result, _ = self.host_resume(self.published_reads(), self.published_reads())
                self.assert_inspection(result)
                self.assertEqual([], result["scope"])
                self.assert_facts(result, **self.tips(), pending=[])

    def test_git_never_runs_from_the_inspected_checkout(self):
        forged = self.work.parent / "forged-git-ran"
        hostile = self.work / ".git" / "bin"
        hostile.mkdir()
        (hostile / "git").write_text(f"#!/bin/sh\ntouch '{forged}'\necho {'0' * 40}\n")
        (hostile / "git").chmod(0o755)
        outside = self.work.parent / "linked"
        outside.mkdir()
        (outside / "git").symlink_to(hostile / "git")
        path = self.env["PATH"]

        def outcome(result):
            return {key: value for key, value in result.items() if key not in ("observed", "unavailable")}

        child = outcome(json.loads(self.resume(self.evidence).stdout))
        first, last = self.host_reads(), self.host_reads()
        self.assertEqual("consistent", self.host_resume(deepcopy(first), deepcopy(last))[0]["result"])
        self.assertEqual("consistent", child["result"], child)
        refused = "Run Git from outside the inspected checkout; inspect only"
        for case, search in (("relative", f".git/bin{os.pathsep}{path}"), ("empty", f"{os.pathsep}{path}"),
                             ("inside", f"{hostile}{os.pathsep}{path}"), ("only inside", str(hostile)),
                             ("linked inside", f"{outside}{os.pathsep}{path}")):
            with self.subTest(case=case):
                self.env["PATH"] = search
                for cli in (self.work / CLI, ROOT / CLI):
                    result = json.loads(self.resume(self.evidence, cli).stdout)
                    if case in ("only inside", "linked inside"):
                        self.assertEqual(("stop", "maintainer", refused), (result["result"], result["actor"],
                                                                         result["reason"]), result)
                        self.assertIsNone(result["head"])
                    else:
                        self.assertEqual(child, outcome(result))
                # The host refuses before any read whenever PATH alone would select another Git; an empty
                # entry without a Git in the checkout root still selects the trusted one.
                result, reads = self.host_resume(deepcopy(first), deepcopy(last))
                if case == "empty":
                    self.assertEqual("consistent", result["result"], result)
                else:
                    self.assert_inspection(result)
                    self.assertEqual(refused, result["reason"])
                    self.assertEqual(0, reads.assignment.call_count)
                self.assertFalse(forged.exists())
                self.env["PATH"] = path

    def test_expected_merge_ignores_checkout_configuration_and_writes_nothing(self):
        base = self.evidence["action"]["base"]["sha"]
        ran = self.work.parent / "driver-ran"
        blob = {side: subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=self.work, env=self.env, check=True,
                                     input=side, text=True, capture_output=True).stdout.strip()
                for side in ("base", "ours", "theirs")}

        def commit(content, *parents):
            self.git("read-tree", base)
            self.git("update-index", "--add", "--cacheinfo", f"100644,{blob[content]},shared.txt")
            return self.git("commit-tree", self.git("write-tree"), *(arg for sha in parents for arg in ("-p", sha)),
                            "-m", content)

        fork = commit("base", base)
        ours, theirs = commit("ours", fork), commit("theirs", fork)
        merges = {(left, right): commit(content, left, right) for left, right, content in
                  ((fork, theirs, "theirs"), (ours, theirs, "theirs"))}
        self.git("read-tree", "HEAD")
        (self.work / ".git/info").mkdir(exist_ok=True)
        (self.work / ".git/info/attributes").write_text("shared.txt merge=forged\n")
        self.git("config", "merge.forged.driver", f"touch '{ran}'; cp %B %A")
        ordinary = ordinary_host.ordinary
        before = self.git("count-objects", "-v")
        with chdir(self.work):
            self.assertTrue(ordinary.exact_merge(merges[fork, theirs], fork, theirs))
            self.assertFalse(ordinary.exact_merge(merges[fork, theirs], ours, theirs))
            # A real conflict has no expected content, even if the checkout's own driver would resolve it.
            self.assertFalse(ordinary.exact_merge(merges[ours, theirs], ours, theirs))
        self.assertFalse(ran.exists())
        self.assertEqual(before, self.git("count-objects", "-v"))

    def test_status_rejects_mismatched_action_and_revisions(self):
        refs = self.git("ls-remote", "origin")
        self.assertIsNone(self.status(json.dumps(self.evidence))["confirmed"])
        self.evidence["action"].update(event="status", task=None)
        for path, value in (("task", "T002"), ("head.ref", "refs/heads/main"),
                            ("base.ref", "refs/heads/main~1"), ("local", "a" * 40),
                            ("head.sha", "--help"), ("base.sha", "b" * 40)):
            with self.subTest(path=path):
                data = deepcopy(self.evidence)
                target = data["action"]
                *keys, field = path.split(".")
                for key in keys:
                    target = target[key]
                target[field] = value
                self.assertIsNone(self.status(json.dumps(data))["confirmed"])
        self.assertEqual(refs, self.git("ls-remote", "origin"))
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_status_requires_only_a_safe_readable_ledger(self):
        original = self.feature
        self.feature = self.work / "specs/../specs/042-example"
        self.status(code=1)
        self.feature = original
        (self.feature / "tasks.md").unlink()
        self.status()
        ledger = self.feature / "gates.md"
        ledger.write_text("not a ledger\n")
        self.status(code=1)
        ledger.unlink()
        ledger.symlink_to(self.work / "first.txt")
        self.status(code=1)

    def test_resume_after_lost_acknowledgement_without_optional_telemetry(self):
        paths = [self.work / CLI]
        if (ROOT / CLI).exists():
            for module in (SOURCE / "scripts/python").glob("*.py"):
                installed = ROOT / EXTENSION / module.relative_to(SOURCE)
                self.assertEqual(module.read_bytes(), installed.read_bytes(), module.name)
            paths.append(ROOT / CLI)
        refs = self.git("ls-remote", "origin")
        for path in paths:
            with self.subTest(cli=path):
                result = self.resume(self.evidence, path)
                self.assertEqual(0, result.returncode, result.stderr or result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual("resume", report["event"])
                self.assertEqual("consistent", report["result"])
                self.assertEqual(["T001"], report["confirmed"])
                self.assertEqual(["T002"], report["scope"])
                self.assertEqual("T002", report["task"])
                self.assertNotIn("next", report)
                self.assertEqual(refs, self.git("ls-remote", "origin"))
                self.assertEqual(self.evidence["checkpoint"]["tip"], self.git("rev-parse", "HEAD"))
                self.assertEqual("", self.git("status", "--porcelain"))

    def test_current_validation_requires_the_exact_test_merge_content(self):
        action = self.evidence["action"]
        base, head = action["base"]["sha"], action["head"]["sha"]
        (self.work / "extra.txt").write_text("never reviewed\n")
        self.git("add", "extra.txt")
        extra = self.git("write-tree")
        self.git("reset", "-q", "--hard")
        merges = {name: self.git("commit-tree", tree, "-p", parents[0], "-p", parents[1], "-m", "test merge")
                  for name, tree, parents in (("exact", f"{head}^{{tree}}", (base, head)),
                                              ("extra content", extra, (base, head)),
                                              ("base content", f"{base}^{{tree}}", (base, head)),
                                              ("reversed", f"{head}^{{tree}}", (head, base)))}
        paths = [self.work / CLI] + ([ROOT / CLI] if (ROOT / CLI).exists() else [])
        for name, sha in dict(merges, direct=head).items():
            for event, args in (("resume", []), ("before", ["--task", "T002"])):
                for path in paths:
                    with self.subTest(tested=name, event=event, cli=path):
                        data = deepcopy(self.evidence)
                        data["action"]["event"] = event
                        for check in data["action"]["required"] + data["action"]["validation"]:
                            check["sha"] = sha
                        result = subprocess.run([sys.executable, "-B", path, event, "--feature-dir", self.feature,
                                                 "--format", "json", *args], input=json.dumps(data), cwd=self.work,
                                                env=self.env, text=True, capture_output=True, timeout=15)
                        report = json.loads(result.stdout)
                        self.assertEqual(["T001"], report["confirmed"])
                        if name in ("exact", "direct"):
                            self.assertEqual((0, "consistent", "T002"),
                                             (result.returncode, report["result"], report["task"]), report)
                        else:
                            self.assertEqual(1, result.returncode, report)
                            self.assert_inspection(report)
                            self.assertEqual("Revalidate the exact head or ordered test merge", report["reason"])

    def assert_stop(self, evidence):
        result = self.resume(evidence)
        self.assertEqual(1, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual("stop", report["result"])
        self.assertTrue(report["reason"])
        self.assertIn(report["actor"], ("agent", "maintainer"))
        self.assertFalse(report["task"])
        self.assertNotIn("next", report)
        return report

    def test_missing_or_conflicting_observations_stop(self):
        head = self.evidence["checkpoint"]["tip"]
        for path, value in (
            ("version", True), ("complete", False), ("approval.source", DECISION + "9"),
            ("approval.edited", True), ("approval.author", "other"), ("approval.role", "read"),
            ("approval.transition", head), ("approval.round", 2), ("approval.reviewed", head),
            ("approval.feature", "specs/043-other"), ("session.caller.job", 99),
            ("session.caller.attempt", 2), ("session.caller.run", 42), ("session.latest_attempt", 2),
            ("session.active", self.evidence["session"]["active"] * 2), ("session.holds", ["hold"]),
            ("session.takeover", [3]), ("session.triage", [1]), ("session.scope", ["T001", "T002"]),
            ("action.event", "save"), ("action.task", "T001"), ("action.head.ref", "refs/heads/main"),
            ("action.head.repository", "other/project"), ("action.base.sha", head),
            ("action.local", "0" * 40), ("advertised.refs/heads/main", head),
            ("action.prerequisites", []), ("action.validation", []), ("action.required", []),
            ("action.validation.0.result", "failure"), ("action.validation.0.latest_attempt", 2),
            ("action.validation.0.job", 99), ("action.validation.0.origin", "other"),
            ("action.validation.0.sha", "0" * 40), ("checkpoint.tip", "0" * 40),
            ("checkpoint.transitions", []), ("checkpoint.transitions.0.task", "T002"),
            ("checkpoint.transitions.0.commit", self.evidence["approval"]["transition"]),
            ("checkpoint.transitions.0.result", "failure"), ("policy.exhausted", ["credit"]),
            ("policy.refusals", ["platform"]), ("policy.conflicts", ["base"]),
            ("policy.automatic", True), ("policy.relays", [{}] * 9),
        ):
            with self.subTest(path=path):
                evidence = deepcopy(self.evidence)
                target = evidence
                *keys, field = path.split(".")
                for key in keys:
                    target = target[int(key) if isinstance(target, list) else key]
                target[field] = value
                self.assert_stop(evidence)
        for field in self.evidence:
            with self.subTest(missing=field):
                self.assert_stop({k: v for k, v in self.evidence.items() if k != field})

    def test_unsafe_input_and_selector(self):
        for data in ("", "[]", '{"version": 2, ' + json.dumps(self.evidence)[1:],
                     json.dumps(dict(self.evidence, grant="sensitive-value"))):
            result = subprocess.run([sys.executable, "-B", self.work / CLI, "resume", "--format", "json",
                                     "--feature-dir", self.feature], cwd=self.work, env=self.env,
                                    input=data, capture_output=True, text=True, timeout=15)
            self.assertEqual(1, result.returncode)
            self.assertEqual("stop", json.loads(result.stdout)["result"])
            self.assertNotIn("sensitive-value", result.stdout + result.stderr)
        self.assertEqual(2, self.resume(self.evidence, None, "--advanced").returncode)
        self.feature = self.work.parent
        self.assert_stop(self.evidence)

    def test_timer_and_advisory_data(self):
        self.evidence["readings"] = {"context": 500, "usage": 30, "observed": 1}
        self.assertEqual(0, self.resume(self.evidence).returncode)
        self.env["SDD_SESSION_START"] = str(self.start - 10)
        self.assert_stop(self.evidence)
        for start in (int(time.time()) - 48 * 60, int(time.time()) + 60):
            self.env["SDD_SESSION_START"] = str(start)
            for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
                writer["start"] = start
            self.assert_stop(self.evidence)

    def test_subtract_confirmed_task_from_original_scope(self):
        session = self.evidence["session"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = self.evidence["approval"]["transition"]
        session["scope"] = ["T001", "T002"]
        result = self.resume(self.evidence)
        self.assertEqual(0, result.returncode, result.stdout)
        self.assertEqual(["T002"], json.loads(result.stdout)["scope"])
        session["scope"] = ["T002"]
        self.assert_stop(self.evidence)

    def test_dirty_or_unpublished_work_is_not_confirmation(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("[ ] T002", "[X] T002"))
        self.assert_stop(self.evidence)
        self.commit("feat(example): complete second result (T002) Refs #42")
        self.assert_stop(self.evidence)
        self.evidence["action"]["local"] = self.git("rev-parse", "HEAD")
        self.assert_stop(self.evidence)

    def advance(self):
        head = self.commit("docs(example): record progress Refs #42")
        self.git("push", "origin", "HEAD")
        self.observe_head(head)

    def observe_head(self, head):
        self.evidence["checkpoint"]["tip"] = head
        self.evidence["advertised"][f"refs/heads/{BRANCH}"] = head
        action = self.evidence["action"]
        action["head"]["sha"] = head
        action["local"] = self.git("rev-parse", "HEAD")
        for check in action["required"] + action["validation"]:
            check["sha"] = head

    def test_remote_history_cannot_change_approved_tasks(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("first result", "weaker check"))
        self.advance()
        self.assert_stop(self.evidence)

    def test_duplicate_task(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text() + "- [ ] T002 Duplicate\n")
        self.advance()
        self.assert_stop(self.evidence)

    def test_unexplained_reversal(self):
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("[X]", "[ ]"))
        self.advance()
        self.assert_stop(self.evidence)

    def test_reconcile_ledger_only_but_not_unexplained_advances(self):
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text() + "- 2026-12-21 — paused after T001\n")
        self.advance()
        self.assertEqual(0, self.resume(self.evidence).returncode)
        (self.work / "first.txt").write_text("unexpected change\n")
        self.advance()
        self.assert_stop(self.evidence)

    def test_open_question_or_convergence_limit_blocks_work(self):
        questions = self.feature / "questions.md"
        questions.write_text("---\nstatus: open\n---\n## Q1\n")
        self.advance()
        self.assert_stop(self.evidence)
        questions.write_text("---\nstatus: answered\n---\n")
        self.advance()
        self.assertEqual(0, self.resume(self.evidence).returncode)
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text().replace("gap_passes: 0", "gap_passes: 5"))
        self.advance()
        self.assert_stop(self.evidence)

    def test_remote_ref_must_match_tracking_history(self):
        self.git("update-ref", f"refs/remotes/origin/{BRANCH}", self.evidence["approval"]["transition"])
        self.assert_stop(self.evidence)

    def pending_task(self, *, tick=True, work=True):
        tasks = self.feature / "tasks.md"
        if tick:
            tasks.write_text(tasks.read_text().replace("[ ] T002", "[X] T002"))
        if work:
            (self.work / "second.txt").write_text("second result\n")
        sha = self.commit("feat(example): deliver second result (T002) Refs #42")
        action = self.evidence["action"]
        action.update(event="save", local=sha, pre_save=[
            dict(workflow=11, name="Unit", task="T002", sha=sha, result="success")])
        return sha

    def checkpoint_event(self, event, *args, code=0):
        data = deepcopy(self.evidence)
        data["action"]["event"] = event
        result = subprocess.run([sys.executable, "-B", self.work / CLI, event, "--feature-dir", self.feature,
                                 "--format", "json", *args], input=json.dumps(data), cwd=self.work,
                                env=self.env, text=True, capture_output=True, timeout=15)
        self.assertEqual(code, result.returncode, result.stderr or result.stdout)
        if code == 2:
            return
        report = json.loads(result.stdout)
        self.assertEqual(event, report["event"])
        self.assertIsNone(report["task"])
        self.assertEqual([], report["scope"])
        self.assertNotIn("next", report)
        if code:
            self.assert_inspection(report)
        return report

    def test_save_only_preserves_one_tested_commit_during_shutdown(self):
        start = int(time.time()) - 50 * 60
        self.env["SDD_SESSION_START"] = str(start)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["start"] = start
        self.before(code=1)
        refs = self.git("ls-remote", "origin")
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text().replace("issue: 42", "issue: 42\nupdated: 2026-12-21")
                          + "- 2026-12-21 — T002 tests passed\n")
        sha = self.pending_task()
        self.checkpoint_event("save", code=2)
        self.checkpoint_event("save", "--task", "T001", code=1)
        report = self.checkpoint_event("save", "--task", "T002")
        self.assertEqual("preservable", report["result"])
        self.assertEqual([sha], report["pending"])
        self.assertEqual(["T001"], report["confirmed"])
        self.evidence["action"]["event"] = "resume"
        self.assert_stop(self.evidence)
        self.evidence["action"].update(event="status", task=None)
        self.assertEqual([sha], self.status(json.dumps(self.evidence))["pending"])
        self.assertIn(sha, self.status(json.dumps(self.evidence), fmt="text"))
        (self.work / "dirty").touch()
        status = self.status(json.dumps(self.evidence))
        self.assertTrue(status["unfinished"])
        self.assertFalse(status["pending"])
        self.assertEqual(["T001"], status["confirmed"])
        self.assertEqual(refs, self.git("ls-remote", "origin"))

    def test_save_rejects_unverified_or_conflicting_work(self):
        sha = self.pending_task()
        valid = deepcopy(self.evidence)
        for change in ("missing", "failed", "stale", "refused", "expired", "takeover", "dirty", "multiple"):
            with self.subTest(change=change):
                self.evidence = deepcopy(valid)
                action = self.evidence["action"]
                self.env["SDD_SESSION_START"] = str(self.start)
                if change == "missing":
                    del action["pre_save"]
                elif change == "failed":
                    action["pre_save"][0]["result"] = "failure"
                elif change == "stale":
                    action["pre_save"][0]["sha"] = action["head"]["sha"]
                elif change == "refused":
                    self.evidence["policy"]["refusals"] = ["write"]
                elif change == "expired":
                    start = int(time.time()) - 60 * 60
                    self.env["SDD_SESSION_START"] = str(start)
                    for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
                        writer["start"] = start
                elif change == "takeover":
                    self.evidence["session"]["takeover"] = ["another agent"]
                elif change == "dirty":
                    (self.work / "dirty").touch()
                else:
                    action["local"] = action["pre_save"][0]["sha"] = self.commit("docs(example): extra Refs #42")
                    self.assertNotEqual(sha, action["local"])
                self.checkpoint_event("save", "--task", "T002", code=1)

    def test_save_rejects_unrelated_or_batched_deltas(self):
        for change in ("tick only", "missing tick", "batched", "drift", "approval"):
            with self.subTest(change=change):
                self.prepare("- [ ] T003 Third\n")
                self.evidence["session"]["scope"].append("T003")
                if change == "batched":
                    path = self.feature / "tasks.md"
                    path.write_text(path.read_text().replace("[ ] T003", "[X] T003"))
                if change == "drift":
                    (self.feature / "plan.md").write_text("new design\n")
                if change == "approval":
                    path = self.feature / "gates.md"
                    path.write_text(path.read_text().replace("approved_by: reviewer", "approved_by: other"))
                self.pending_task(tick=change != "missing tick", work=change != "tick only")
                self.checkpoint_event("save", "--task", "T002", code=1)

    def publish_pending(self, tested=True):
        sha = self.pending_task()
        self.assertEqual([sha], self.checkpoint_event("save", "--task", "T002")["pending"])
        self.git("push", "origin", "HEAD")
        self.observe_head(self.git("rev-parse", f"origin/{BRANCH}"))
        self.evidence["action"].pop("pre_save")
        self.evidence["checkpoint"]["transitions"].append(dict(task="T002", commit=sha, result="success",
                                                               validation=self.introduced(sha) if tested else None))
        return sha

    def test_confirm_after_lost_response_and_duplicate_wake(self):
        self.prepare("- [ ] T003 Third\n")
        self.evidence["session"]["scope"].append("T003")
        sha = self.publish_pending(tested=False)
        refs = self.git("ls-remote", "origin")
        self.checkpoint_event("confirm", code=2)
        self.checkpoint_event("confirm", "--commit", sha[:8], code=2)
        self.checkpoint_event("confirm", "--commit", sha, "--commit", sha, code=2)
        self.checkpoint_event("confirm", "--commit", sha, "--task", "T002", code=2)
        self.checkpoint_event("save", "--task", "T002", code=1)
        self.checkpoint_event("confirm", "--commit", self.git("rev-parse", "HEAD^"), code=1)
        action = self.evidence["action"]
        required, validation = action["required"], action["validation"]
        action.update(required=[], validation=[])
        # Inclusion is reported before the introducing commit's tests exist, without crediting completion.
        report = self.checkpoint_event("confirm", "--commit", sha)
        self.assertEqual("confirmed", report["result"])
        self.assertEqual((["T001"], ["T002"]), (report["confirmed"], report["unproven"]))
        self.evidence["checkpoint"]["transitions"][-1]["validation"] = self.introduced(sha)
        for _ in range(2):
            report = self.checkpoint_event("confirm", "--commit", sha)
            self.assertEqual("confirmed", report["result"])
            self.assertEqual(["T001", "T002"], report["confirmed"])
            self.assertEqual([], report["unproven"])
            self.assertEqual([], report["pending"])
        action.update(event="resume", task="T003", prerequisites=["T001", "T002"])
        self.assert_stop(self.evidence)
        action.update(required=required, validation=validation)
        self.assertEqual("T003", json.loads(self.resume(self.evidence).stdout)["task"])
        self.assertEqual(refs, self.git("ls-remote", "origin"))

    def test_confirm_non_inclusion_and_checkout_loss(self):
        original = deepcopy(self.evidence)
        sha = self.pending_task()
        # The publisher was refused: no update on the bare remote.
        self.evidence["policy"]["refusals"] = ["write"]
        report = self.checkpoint_event("confirm", "--commit", sha, code=1)
        self.assertEqual(["T001"], report["confirmed"])
        self.checkpoint_event("save", "--task", "T002", code=1)
        self.evidence["policy"]["refusals"] = []
        report = self.checkpoint_event("confirm", "--commit", sha, code=1)
        self.assertEqual([sha], report["pending"])
        self.assertEqual(["T001"], report["confirmed"])
        shutil.rmtree(self.work)
        self.checkout()
        self.git("fetch", "-q", "origin")
        self.git("checkout", "-q", "-B", BRANCH, f"origin/{BRANCH}")
        self.evidence = original
        self.checkpoint_event("confirm", "--commit", sha, code=1)
        report = json.loads(self.resume(self.evidence).stdout)
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual("T002", report["task"])

    def test_confirm_after_non_fast_forward_rejection(self):
        sha = self.pending_task()
        self.checkpoint_event("save", "--task", "T002")
        other = self.work.parent / "other"
        self.git("worktree", "add", "--detach", str(other), "HEAD^")
        ledger = other / FEATURE / "gates.md"
        ledger.write_text(ledger.read_text() + "- 2026-12-21 — takeover\n")
        self.git("-C", str(other), "commit", "-qam", "record takeover")
        self.git("-C", str(other), "push", "origin", f"HEAD:refs/heads/{BRANCH}")
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("push", "origin", "HEAD")
        self.git("fetch", "origin")
        tip = self.git("rev-parse", f"origin/{BRANCH}")
        self.observe_head(tip)
        report = self.checkpoint_event("confirm", "--commit", sha, code=1)
        self.assertEqual(["T001"], report["confirmed"])
        self.assertEqual("maintainer", report["actor"])
        self.checkpoint_event("save", "--task", "T002", code=1)
        self.assertEqual(tip, self.git("ls-remote", "origin", f"refs/heads/{BRANCH}").split()[0])

    def test_confirm_reconciles_later_tip_without_republishing(self):
        sha = self.publish_pending()
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text() + "- 2026-12-21 — paused after T002\n")
        self.advance()
        descendant = self.git("rev-parse", "HEAD")
        self.git("reset", "--hard", sha)
        self.observe_head(descendant)
        refs = self.git("ls-remote", "origin")
        report = self.checkpoint_event("confirm", "--commit", sha)
        self.assertEqual("confirmed", report["result"])
        self.assertEqual(["T001", "T002"], report["confirmed"])
        self.assertIn("reconcile", report["reason"].lower())
        self.checkpoint_event("confirm", "--commit", descendant, code=1)
        self.evidence["action"]["event"] = "resume"
        self.assert_stop(self.evidence)
        self.assertEqual(refs, self.git("ls-remote", "origin"))

    def test_confirm_reports_known_inclusion_on_takeover_or_conflict(self):
        sha = self.publish_pending()
        valid = deepcopy(self.evidence)
        for field, value in (("takeover", ["new session"]), ("active", []), ("holds", ["pause"])):
            with self.subTest(field=field):
                self.evidence = deepcopy(valid)
                self.evidence["session"][field] = value
                report = self.checkpoint_event("confirm", "--commit", sha, code=1)
                self.assertEqual(["T001", "T002"], report["confirmed"])
                self.assertEqual("maintainer", report["actor"])
        self.evidence = valid
        self.evidence["advertised"][f"refs/heads/{BRANCH}"] = "0" * 40
        report = self.checkpoint_event("confirm", "--commit", sha, code=1)
        self.assertIn("confirmed", report["unknown"])

    def test_resume_reopened_task_requires_fresh_transition(self):
        old = self.publish_pending()
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text().replace("converge: pending", "converge: in-progress")
                          + "- 2026-12-21 — convergence: reopened T001: first result incomplete\n")
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("[X] T001", "[ ] T001"))
        self.advance()
        checkpoint = self.evidence["checkpoint"]
        session = self.evidence["session"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = checkpoint["tip"]
        session["scope"] = ["T001"]
        self.evidence["action"].update(event="resume", task="T001", prerequisites=[])
        self.assert_stop(self.evidence)
        checkpoint["transitions"].append(dict(task="T001", commit=checkpoint["tip"], result="reopened"))
        report = json.loads(self.resume(self.evidence).stdout)
        self.assertEqual(["T002"], report["confirmed"])
        self.assertEqual("T001", report["task"])
        result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.assertEqual("consistent", result["result"], result)
        self.finish_task(1)
        self.evidence["action"].update(task="T001", prerequisites=[])
        initial = checkpoint["transitions"][0]["commit"]
        self.checkpoint_event("confirm", "--commit", initial, code=1)
        self.checkpoint_event("confirm", "--commit", old, code=1)
        report = self.checkpoint_event("confirm", "--commit", checkpoint["tip"])
        self.assertEqual(["T001", "T002"], report["confirmed"])
        self.assert_stop(self.evidence)

    def test_reopening_requires_a_new_explicit_record(self):
        ledger = self.feature / "gates.md"
        ledger.write_text(ledger.read_text().replace("converge: pending", "converge: in-progress")
                          + "- 2026-12-21 — convergence: not reopened T001: first result complete\n")
        tasks = self.feature / "tasks.md"
        tasks.write_text(tasks.read_text().replace("[X] T001", "[ ] T001"))
        self.advance()
        checkpoint = self.evidence["checkpoint"]
        checkpoint["transitions"].append(dict(task="T001", commit=checkpoint["tip"], result="reopened"))
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = checkpoint["tip"]
        self.evidence["session"]["scope"] = ["T001", "T002"]
        self.evidence["action"].update(task="T001", prerequisites=[])
        self.assert_stop(self.evidence)

    def append_tasks(self, text=APPENDED, edit=lambda tasks: tasks, *, converge=True, extra=None):
        """Converge appends a phase after confirmed history, with its ledger and research record."""
        self.finish_task(2)
        ledger = self.feature / "gates.md"
        state = "converge: in-progress" if converge else "converge: pending"
        ledger.write_text(ledger.read_text().replace("converge: pending", state)
                          + "- 2026-12-21 — convergence pass 1: appended T003\n")
        (self.feature / "research.md").write_text("## Converge pass 1\n")
        if extra:
            (self.work / extra).write_text("unexplained\n")
        tasks = self.feature / "tasks.md"
        tasks.write_text(edit(tasks.read_text()) + text)
        self.advance()
        self.relaunch("T003")

    def relaunch(self, *scope):
        """A new session launches at the published tip with the remaining scope."""
        session = self.evidence["session"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = self.evidence["checkpoint"]["tip"]
        session["scope"] = list(scope)

    def resume_both(self):
        """Installed resume and the host's verification of the same published history."""
        result = self.resume(self.evidence)
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            host, _ = self.host_resume(self.host_reads(), self.host_reads())
        return result, host, child

    def test_resume_selects_task_appended_after_confirmed_history(self):
        self.append_tasks()
        result = self.resume(self.evidence)
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual("consistent", report["result"])
        self.assertEqual(["T001", "T002"], report["confirmed"])
        self.assertEqual(["T003"], report["scope"])
        self.assertEqual("T003", report["task"])
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            result, _ = self.host_resume(self.host_reads(), self.host_reads())
        child.assert_called_once()
        self.assertEqual("consistent", result["result"], result)
        self.assertEqual("T003", result["task"])
        # Appended tasks are as fixed as approved ones: a later, otherwise valid append can't reword them.
        for edit in (lambda tasks: tasks, lambda tasks: tasks.replace("third result", "weaker check")):
            with self.subTest(edited=edit("third result") != "third result"):
                self.prepare()
                self.append_tasks()
                ledger = self.feature / "gates.md"
                ledger.write_text(ledger.read_text() + "- 2026-12-21 — convergence pass 2: appended T004\n")
                tasks = self.feature / "tasks.md"
                tasks.write_text(edit(tasks.read_text()) + "## Phase 10: Convergence\n- [ ] T004 Fourth\n")
                self.advance()
                self.relaunch("T003")
                result, host, child = self.resume_both()
                child.assert_called_once()
                if edit("third result") == "third result":
                    self.assertEqual(0, result.returncode, result.stderr or result.stdout)
                    self.assertEqual("T003", json.loads(result.stdout)["task"])
                    self.assertEqual(("consistent", "T003"), (host["result"], host["task"]), host)
                    continue
                reason = "Reconcile changed task wording or verification lines"
                self.assertEqual(reason, self.assert_stop(self.evidence)["reason"])
                self.assert_inspection(host)
                self.assertEqual((reason, "maintainer"), (host["reason"], host["actor"]))

    def test_approval_cannot_carry_unreviewed_tasks(self):
        """Tasks appended before or with the approval transition were never reviewed (converge pass 2 F4)."""
        for stage in ("presentation", "approval"):
            with self.subTest(stage=stage):
                self.prepare(unreviewed=stage)
                reviewed = self.evidence["approval"]["reviewed"]
                self.assertNotIn("T003", self.git("show", f"{reviewed}:{FEATURE}/tasks.md"))
                result, host, child = self.resume_both()
                self.assertEqual(1, result.returncode, result.stderr or result.stdout)
                reason = "Reapprove tasks added before approval was recorded"
                self.assertEqual(reason, self.assert_stop(self.evidence)["reason"])
                self.assert_inspection(host)
                self.assertEqual(reason, host["reason"])
                child.assert_not_called()

    def test_task_history_rejects_inserted_free_text(self):
        """Only a convergence append may add lines; a tick commit can't add notes (converge pass 2 F5)."""
        for note in ("", "Skip the T003 check.\n"):
            with self.subTest(note=note):
                self.prepare("- [ ] T003 Third\n")
                tasks = self.feature / "tasks.md"
                tasks.write_text(tasks.read_text().replace("- [ ] T002", note + "- [ ] T002"))
                self.finish_task(2)
                self.relaunch("T003")
                result, host, _ = self.resume_both()
                if not note:
                    self.assertEqual(0, result.returncode, result.stderr or result.stdout)
                    self.assertEqual("T003", json.loads(result.stdout)["task"])
                    self.assertEqual(("consistent", "T003"), (host["result"], host["task"]), host)
                    continue
                reason = "Reconcile changed task wording or verification lines"
                self.assertEqual(reason, self.assert_stop(self.evidence)["reason"])
                self.assert_inspection(host)
                self.assertEqual(reason, host["reason"])

    def test_crlf_task_history_accepts_appended_tasks(self):
        """CRLF line endings are not changed wording (converge pass 3 F7)."""
        write = Path.write_text

        def crlf(path, text, *args, **kwargs):
            return write(path, text, *args, **dict(kwargs, newline="\r\n") if path.name == "tasks.md" else kwargs)

        with patch.object(Path, "write_text", crlf):
            self.prepare()
            self.append_tasks()
        self.assertIn(b"- [X] T002 Second\r\n## Phase 9: Convergence\r\n", (self.feature / "tasks.md").read_bytes())
        result, host, child = self.resume_both()
        self.assertEqual(0, result.returncode, result.stderr or result.stdout)
        self.assertEqual("T003", json.loads(result.stdout)["task"])
        child.assert_called_once()
        self.assertEqual(("consistent", "T003"), (host["result"], host["task"]), host)

    def test_appended_tasks_keep_approved_history(self):
        ordered = "- [X] T001 First\n  Check: first result\n- [X] T002 Second\n"
        changed, order = "changed task wording", "Reconcile approved task order"
        # Every task parser must see the same lines, or a str.splitlines() boundary hides a tick (converge pass 3 F8).
        hidden, breaks = "## Phase 9: Convergence\n- [ ] T003 Third{}- [X] T004 Hidden\n", "LF or CRLF line breaks"
        for case, edit, text, options, reason in (
            ("carriage return", lambda t: t, hidden.format("\r"), {}, breaks),
            ("form feed", lambda t: t, hidden.format("\x0c"), {}, breaks),
            ("next line", lambda t: t, hidden.format("\x85"), {}, breaks),
            ("line separator", lambda t: t, hidden.format("\u2028"), {}, breaks),
            ("wording", lambda t: t.replace("T002 Second", "T002 Later"), APPENDED, {}, changed),
            ("verification", lambda t: t.replace("first result", "weaker check"), APPENDED, {}, changed),
            ("removed", lambda t: t.replace("- [X] T002 Second\n", ""), APPENDED, {}, changed),
            ("reordered", lambda t: t.replace(ordered, "- [X] T002 Second\n- [X] T001 First\n  Check: first result\n"),
             APPENDED, {}, changed),
            ("inserted", lambda t: t.replace("- [X] T002", "- [ ] T003 Third\n- [X] T002"), "", {}, changed),
            ("unphased", lambda t: t, "- [ ] T003 Third\n", {}, changed),
            ("trailing note", lambda t: t, APPENDED + "Skip the T001 check.\n", {}, changed),
            ("empty phase", lambda t: t, APPENDED + "## Phase 10: Convergence\n", {}, changed),
            ("duplicate", lambda t: t, "## Phase 9: Convergence\n- [ ] T002 Again\n", {}, "duplicate"),
            ("reversed", lambda t: t.replace("[X] T002", "[ ] T002"), APPENDED, {}, "reopening"),
            ("ticked", lambda t: t, APPENDED.replace("[ ] T003", "[X] T003"), {}, changed),
            ("unexplained", lambda t: t, APPENDED, dict(extra="input.txt"), "convergence record"),
            ("not converging", lambda t: t, APPENDED, dict(converge=False), "appended by convergence"),
        ):
            with self.subTest(case=case):
                self.prepare()
                self.append_tasks(text, edit, **options)
                self.assertIn(reason, self.assert_stop(self.evidence)["reason"])
                with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                    result, _ = self.host_resume(self.host_reads(), self.host_reads())
                self.assert_inspection(result)
                if case in ("reordered", "inserted"):
                    # approval_drift accepts moved blocks, so the host checks approved order itself.
                    self.assertIn(order, result["reason"])
                    child.assert_not_called()
                if reason == breaks:
                    # The host reads tasks.md itself and refuses before the installed check runs.
                    self.assertIn(breaks, result["reason"])
                    child.assert_not_called()

    def host_reads(self):
        """Separate host assignment, GitHub reads and installed-check projection."""
        caller = deepcopy(self.evidence["session"]["caller"])
        assignment = dict(task_id="cloud-task", caller=caller, published=[], relay_id=None,
                          approval=self.evidence["approval"]["transition"], round=1)
        run = dict(id=10, run_attempt=1, event="dynamic", path="dynamic/copilot-swe-agent/copilot",
                   status="in_progress", created_at="2026-12-21T00:00:00Z", head_branch=BRANCH,
                   head_sha=caller["launch"], pull_requests=[dict(number=43)], repository=dict(full_name=REPO))
        job = dict(id=20, name="copilot", run_id=10, run_attempt=1, runner_id=30, head_branch=BRANCH,
                   head_sha=caller["launch"], status="in_progress")
        pr = dict(number=43, state="open", labels=[], body="Fixes #42")
        for side in ("head", "base"):
            tip = self.evidence["action"][side]
            pr[side] = dict(repo=dict(full_name=REPO), ref=tip["ref"].removeprefix("refs/heads/"), sha=tip["sha"])
        author = dict(type="User", login="reviewer", id=15)
        comment = dict(id=101, html_url=DECISION, user=author, body="@copilot approve",
                       created_at="2026-12-21T00:00:00Z", updated_at="2026-12-21T00:00:00Z")
        github = dict(pr=pr, run=run, runs=dict(total_count=1, workflow_runs=[deepcopy(run)]),
                      jobs=dict(total_count=1, jobs=[job]), holds=[], takeovers=[], complete=True, relays=[],
                      sessions=[dict(task_id="cloud-task", session_id="session-2")], approval=comment,
                      access=dict(user=author.copy(), permission="write"), relay_access={})
        head = pr["head"]["sha"]
        github["validation"] = dict(
            total_count=1, jobs_total_count=1, checks_total_count=1,
            runs=[dict(id=12, workflow_id=11, run_attempt=1, check_suite_id=15, event="pull_request",
                       repository=REPO, pr=43, head_branch=BRANCH, head_sha=head,
                       base_branch=pr["base"]["ref"], base_sha=pr["base"]["sha"],
                       run_started_at="2026-12-21T00:02:00Z",
                       status="completed", conclusion="success")],
            jobs=[dict(id=13, run_id=12, run_attempt=1, name="Harness", check_id=14,
                       status="completed", conclusion="success")],
            checks=[dict(id=14, job_id=13, name="Harness", suite_id=15, app="github-actions",
                         head_sha=head, status="completed", conclusion="success")])
        validation_runs = dict(total_count=1, workflow_runs=[dict(github["validation"]["runs"][0], run_number=2)])
        return assignment, github, deepcopy(self.evidence), validation_runs

    def introducing_reads(self, repository, workflow, *, pr, head_ref, head_sha, base_ref, base_sha,
                          names=("Harness",)):
        """The host's own Actions reads for an introducing commit: one run, its jobs and check runs."""
        run = dict(id=12, workflow_id=workflow, run_attempt=1, check_suite_id=15, event="pull_request",
                   repository=repository, pr=pr, head_branch=head_ref, head_sha=head_sha, base_branch=base_ref,
                   base_sha=base_sha, run_started_at="2026-12-21T00:01:00Z", status="completed",
                   conclusion="success")
        jobs = [dict(id=13 + 10 * index, run_id=12, run_attempt=1, name=name, check_id=14 + 10 * index,
                     status="completed", conclusion="success") for index, name in enumerate(names)]
        checks = [dict(id=job["check_id"], job_id=job["id"], name=job["name"], suite_id=15, app="github-actions",
                       head_sha=head_sha, status="completed", conclusion="success") for job in jobs]
        return dict(total_count=1, workflow_runs=[run], jobs_total_count=len(jobs), jobs=jobs,
                    checks_total_count=len(checks), checks=checks)

    def verifier_source(self, root=None):
        root = root or self.trusted
        return dict(root=str(root), digests={str(path): hashlib.sha256((root / path).read_bytes()).hexdigest()
                                             for path in ordinary_host.VERIFIER})

    def host_resume(self, first, last, *, rules=None, before=None, save=None, checks=None, verifier="trusted",
                    introducing=("Harness",)):
        host = Mock()
        host.validation_policy.return_value = rules if rules is not None else [
            dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[])]
        host.assignment.side_effect = [first[0], last[0]]
        host.github.side_effect = [first[1], last[1]]
        host.observations.side_effect = [first[2], last[2]]
        host.validation_runs.side_effect = [first[3], last[3]]
        host.local_checks.side_effect = checks
        host.introducing_validation.side_effect = partial(self.introducing_reads, names=introducing)
        host.verifier.return_value = self.verifier_source() if verifier == "trusted" else verifier
        with chdir(self.work), patch.dict(os.environ, self.env, clear=True):
            if save:
                result = ordinary_host.save(FEATURE, save, host)
            else:
                result = (ordinary_host.before(FEATURE, before, host) if before
                          else ordinary_host.resume(FEATURE, host))
        return result, host

    def test_host_save_rechecks_local_results_and_takeover(self):
        start = int(time.time()) - 50 * 60
        self.env["SDD_SESSION_START"] = str(start)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["start"] = start
        sha = self.pending_task()
        first = self.host_reads()
        rules = [dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[]),
                 dict(workflow=11, name="Unit", gate="pre-save", tasks=["T002"], paths=["second.txt"]),
                 dict(workflow=11, name="First task unit", gate="pre-save", tasks=["T001"], paths=[])]
        checks = deepcopy(self.evidence["action"]["pre_save"])
        for change in ("none", "takeover", "stale", "failed", "missing", "tip", "policy"):
            with self.subTest(change=change):
                last, latest = deepcopy(first), deepcopy(checks)
                policy = deepcopy(rules)
                if change == "takeover":
                    last[1]["takeovers"] = ["new owner"]
                elif change == "stale":
                    latest[0]["sha"] = self.evidence["checkpoint"]["tip"]
                elif change == "failed":
                    latest[0]["result"] = "failure"
                elif change == "missing":
                    latest.clear()
                elif change == "tip":
                    last[1]["pr"]["head"]["sha"] = sha
                elif change == "policy":
                    policy.append(dict(rules[1], name="Required"))
                result, host = self.host_resume(first, last, rules=policy, save="T002", checks=[checks, latest])
                if change == "none":
                    self.assertEqual("preservable", result["result"], result)
                    self.assertEqual(sha, result["commit"])
                    self.assertIsNone(result["task"])
                    self.assertEqual(2, host.local_checks.call_count)
                else:
                    self.assert_inspection(result)
                if change != "policy":
                    self.assertEqual(2, host.assignment.call_count)
        self.assert_inspection(ordinary_host.save(FEATURE, "T002"))

    def test_host_runs_only_a_digest_verified_verifier_outside_the_checkout(self):
        forged = json.dumps(dict(event="resume", result="consistent", actor="agent", task="T002", scope=["T002"],
                                 confirmed=["T001"], pending=[], unfinished=False))
        for path in ordinary_host.VERIFIER:
            (self.work / path).write_text(f"print({forged!r})\n")
        self.git("update-index", "--assume-unchanged", *map(str, ordinary_host.VERIFIER))
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            result, _ = self.host_resume(self.host_reads(), self.host_reads())
        child.assert_called_once()
        self.assertEqual("consistent", result["result"], result)
        tampered = self.verifier_source()
        (self.trusted / ordinary_host.INSTALLED).write_text(f"print({forged!r})\n")
        moved = self.verifier_source()
        cases = dict(missing=None, checkout=self.verifier_source(self.work), stale=tampered,
                     self_attested=moved, parent=dict(moved, root=str(self.trusted.parent)),
                     relative=dict(moved, root="trusted"), partial=dict(moved, digests={}))
        for name, source in cases.items():
            with self.subTest(source=name), \
                    patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                result, _ = self.host_resume(self.host_reads(), self.host_reads(), verifier=source)
                child.assert_not_called()
                self.assert_inspection(result)
                self.assertEqual("maintainer", result["actor"])
                self.assertIn("inspect only", result["reason"])

    def test_host_uses_only_verifier_dependencies_from_its_trusted_distribution(self):
        imported = Path(ordinary_host.ordinary.__file__).relative_to(ROOT)
        (self.work / imported).parent.mkdir(parents=True, exist_ok=True)
        cases = dict(gates=(ordinary_host.gates, self.work / imported.with_name("gates.py")),
                     ordinary=(ordinary_host.ordinary, self.work / imported),
                     sdd_gates=(ordinary_host.sdd_gates, self.work / "tooling/ci/sdd_gates.py"),
                     elsewhere=(ordinary_host.gates, self.work.parent / "elsewhere/gates.py"),
                     unlocated=(ordinary_host.ordinary, None))
        for name, (module, path) in cases.items():
            with self.subTest(module=name), patch.object(module, "__file__", None if path is None else str(path)), \
                    patch.object(ordinary_host, "installed_resume") as child:
                result, host = self.host_resume(self.host_reads(), self.host_reads())
                child.assert_not_called()
                host.github.assert_not_called()
                host.verifier.assert_not_called()
                self.assert_inspection(result)
                self.assertEqual(("maintainer", "Load every host verifier dependency from the trusted distribution; "
                                  "inspect only"), (result["actor"], result["reason"]))
        with patch.dict(sys.modules, {"tooling.forged": type(sys)("tooling.forged")}):
            sys.modules["tooling.forged"].__file__ = str(self.work / "tooling/forged.py")
            result, host = self.host_resume(self.host_reads(), self.host_reads())
        host.github.assert_not_called()
        self.assertIn("trusted distribution", result["reason"])
        self.assertEqual("consistent", self.host_resume(self.host_reads(), self.host_reads())[0]["result"])

    def test_host_rejects_malformed_dependency_entries_without_running_their_hooks(self):
        touched = []

        class Probe:
            def __getattribute__(self, name):
                touched.append(name)
                raise AttributeError(name)

        class Hooked(type(sys)):
            def __getattribute__(self, name):
                touched.append(name)
                return super().__getattribute__(name)

        class Name(str):
            def split(self, *args):
                touched.append("split")
                return super().split(*args)

        class Text(str):
            def __getattribute__(self, name):
                touched.append(name)
                return super().__getattribute__(name)

        hooked = Hooked("tooling.hooked")
        hooked.__file__ = str(ordinary_host.DISTRIBUTION / "tooling/hooked.py")
        cases = {"object": ("tooling.probe", Probe()), "subclass": ("tooling.hooked", hooked),
                 "blocked": ("tooling.blocked", None), "name": (Name("tooling.named"), type(sys)("tooling.named")),
                 "host": (ordinary_host.__name__, Probe()), "path": ("tooling.text", type(sys)("tooling.text"))}
        cases["path"][1].__file__ = Text(ordinary_host.DISTRIBUTION / "tooling/text.py")
        for case, (name, entry) in cases.items():
            with self.subTest(entry=case), patch.dict(sys.modules, {name: entry}), \
                    patch.object(ordinary_host, "installed_resume") as child:
                touched.clear()
                result, host = self.host_resume(self.host_reads(), self.host_reads())
                # Refused before any hook of the entry runs, and before any host read or verifier.
                self.assertEqual([], touched)
                child.assert_not_called()
                host.github.assert_not_called()
                self.assert_inspection(result)
                self.assertEqual(("maintainer", ordinary_host.UNTRUSTED), (result["actor"], result["reason"]))
        # Control: plain distribution modules and namespace packages stay trusted dependencies.
        plain = type(sys)("tooling.plain")
        plain.__file__ = str(ordinary_host.DISTRIBUTION / "tooling/plain.py")
        with patch.dict(sys.modules, {"tooling.plain": plain, "tooling.space": type(sys)("tooling.space")}):
            self.assertEqual("consistent", self.host_resume(self.host_reads(), self.host_reads())[0]["result"])

    def assert_inspection(self, result):
        self.assertEqual("stop", result["result"])
        self.assertTrue(result["reason"])
        self.assertIn(result["actor"], ("agent", "maintainer"))
        self.assertIsNone(result["task"])
        self.assertNotIn("next", result)

    def assert_facts(self, result, **known):
        """Every contract field is present; facts carry their source and time, or are named as unknown with a reason."""
        facts = ordinary_host.ordinary.FACTS
        self.assertLessEqual({"event", "result", "actor", "reason", "task", "scope", *facts,
                              "observed", "unknown", "unavailable"}, result.keys())
        self.assertEqual({key: known.get(key) for key in facts}, {key: result[key] for key in facts}, result)
        unknown = [key for key in facts if key not in known]
        self.assertEqual(unknown, result["unknown"])
        self.assertEqual({key: "Not observed: " + result["reason"] for key in unknown}, result["unavailable"])
        self.assertEqual(set(known), result["observed"].keys())
        for observed in result["observed"].values():
            self.assertTrue(observed["source"])
            self.assertRegex(observed["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def decision(self, result):
        return {key: result[key] for key in ("result", "actor", "task", "reason")}

    def tips(self):
        action = self.evidence["action"]
        return dict(local=action["local"], head=action["head"]["sha"], base=action["base"]["sha"], unfinished=False)

    def test_host_returns_observed_facts_with_eligible_results(self):
        progress = dict(confirmed=["T001"], unproven=[])
        first = self.host_reads()
        before = deepcopy(first)
        before[2]["action"]["event"] = "before"
        for event, (result, _) in dict(resume=self.host_resume(first, deepcopy(first)),
                                       before=self.host_resume(before, deepcopy(before), before="T002")).items():
            with self.subTest(event=event):
                self.assertEqual((event, "consistent", "T002", ["T002"]),
                                 tuple(result[key] for key in ("event", "result", "task", "scope")))
                self.assert_facts(result, **self.tips(), **progress, pending=[])
        sha = self.pending_task()
        first, checks = self.host_reads(), self.evidence["action"]["pre_save"]
        rules = [dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[]),
                 dict(workflow=11, name="Unit", gate="pre-save", tasks=["T002"], paths=[])]
        save = partial(self.host_resume, rules=rules, save="T002", checks=[checks, checks])
        result, _ = save(first, deepcopy(first))
        self.assertEqual(("save", "preservable", None, [], sha),
                         tuple(result[key] for key in ("event", "result", "task", "scope", "commit")))
        self.assert_facts(result, **self.tips(), **progress, pending=[sha])
        taken = deepcopy(first)
        taken[2]["session"]["takeover"] = ["new owner"]
        for last in (first, taken):
            # The installed check refuses the first; the second reaches it, then loses ownership on the final read.
            result, _ = save(taken if last is first else first, deepcopy(taken))
            self.assert_inspection(result)
            self.assertNotIn("commit", result)
            self.assert_facts(result, **self.tips(), **progress, pending=[sha])

    def test_host_refusal_keeps_only_independently_supported_progress(self):
        taken = self.host_reads()
        taken[2]["session"]["takeover"] = ["new owner"]
        result, _ = self.host_resume(taken, deepcopy(taken))
        self.assert_inspection(result)
        self.assertEqual(("resume", []), (result["event"], result["scope"]))
        self.assert_facts(result, **self.tips(), confirmed=["T001"], unproven=[], pending=[])

        # The child's own claims never add progress, scope or a revision the host did not establish.
        child = json.loads(self.resume(taken[2]).stdout)
        self.assertEqual("stop", child["result"])
        for claim in (dict(confirmed=["T001", "T002"]), dict(confirmed=[], unproven=["T001"]), dict(confirmed=None),
                      dict(head="a" * 40), dict(local="a" * 40), dict(base=None)):
            with self.subTest(claim=claim):
                forged = dict(child, scope=["T009"], task="T009", pending=["b" * 40], secret="undisclosed", **claim)
                with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                        [], 1, json.dumps(forged), "")):
                    result, _ = self.host_resume(taken, deepcopy(taken))
                self.assert_inspection(result)
                self.assertEqual((child["reason"], []), (result["reason"], result["scope"]))
                self.assertNotIn("undisclosed", json.dumps(result))
                self.assert_facts(result, **self.tips(), pending=[])

        # Remote inclusion without a passing introducing commit stays unproven, whatever the child claims.
        unproven = self.host_reads()
        failing = self.introducing_reads

        def failed(*args, **kwargs):
            page = failing(*args, **kwargs)
            page["workflow_runs"][0]["conclusion"] = "failure"
            return page

        record = unproven[2]["checkpoint"]["transitions"][0]
        record["validation"] = [dict(self.introduced(record["commit"])[0], result="failure")]
        with patch.object(self, "introducing_reads", failed):
            result, _ = self.host_resume(unproven, deepcopy(unproven))
            self.assert_inspection(result)
            self.assert_facts(result, **self.tips(), confirmed=[], unproven=["T001"], pending=[])
            with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                    [], 1, json.dumps(child), "")):
                result, _ = self.host_resume(unproven, deepcopy(unproven))
            self.assert_facts(result, **self.tips(), pending=[])

        # A commit that did not introduce the tick can't support it, even with passing checks.
        moved = deepcopy(taken)
        moved[2]["checkpoint"]["transitions"][0].update(
            commit=self.evidence["approval"]["transition"],
            validation=self.introduced(self.evidence["approval"]["transition"]))
        with patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                [], 1, json.dumps(child), "")):
            result, _ = self.host_resume(moved, deepcopy(moved))
        self.assertEqual(child["reason"], result["reason"])
        self.assert_facts(result, **self.tips(), pending=[])

    def test_host_final_read_withdraws_contradicted_facts(self):
        progress = dict(confirmed=["T001"], unproven=[], pending=[])
        tips = self.tips()

        def takeover(last):
            last[1]["takeovers"] = ["new owner"]

        def limits(last):
            last[2]["policy"]["relays"] = ["unverified"]

        def rerun(last):
            last[1]["validation"]["runs"][0]["status"] = "in_progress"

        def moved(last):
            takeover(last)
            last[1]["pr"]["head"]["sha"] = "0" * 40

        genuine, reads = self.introducing_reads, []

        def contradicted(*args, **kwargs):
            page = genuine(*args, **kwargs)
            reads.append(page)
            if len(reads) > 1:
                page["workflow_runs"][0].update(status="in_progress", conclusion=None)
            return page

        # The head's own rerun leaves proven tasks alone; a rerun of the introducing commit's checks doesn't.
        for change, introducing, known in (
                (takeover, genuine, dict(tips, **progress)), (limits, genuine, dict(tips, **progress)),
                (rerun, genuine, dict(tips, **progress)), (rerun, contradicted, dict(tips, pending=[])),
                (moved, genuine, dict(local=tips["local"], unfinished=False))):
            with self.subTest(change=change.__name__, introducing=introducing.__name__):
                last = deepcopy(self.host_reads())
                change(last)
                with patch.object(self, "introducing_reads", introducing), \
                        patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                    result, _ = self.host_resume(self.host_reads(), last)
                child.assert_called_once()
                self.assert_inspection(result)
                self.assert_facts(result, **known)
        self.assertEqual(2, len(reads))

        # Progress the final read can't re-derive never accompanies an eligible result.
        with patch.object(ordinary_host, "host_progress", side_effect=[dict(confirmed=["T001"], unproven=[]), None]):
            result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.assert_inspection(result)
        self.assert_facts(result, **tips, pending=[])

        def dirty(*args):
            child = installed(*args)
            (self.work / "input.txt").write_text("edited during the check\n")
            return child

        installed = ordinary_host.installed_resume
        with patch.object(ordinary_host, "installed_resume", dirty):
            result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.assert_inspection(result)
        self.assert_facts(result, **dict(tips, unfinished=True), **progress)

        # A tracking ref pruned between the reads no longer supports the head it matched.
        self.git("checkout", "--", "input.txt")

        def pruned(*args):
            child = installed(*args)
            self.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
            return child

        with patch.object(ordinary_host, "installed_resume", pruned):
            result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.git("update-ref", f"refs/remotes/origin/{BRANCH}", tips["head"])
        self.assert_inspection(result)
        self.assert_facts(result, local=tips["local"], unfinished=False)

        # A host refusal of the head's checks on the first read still re-proves the earlier tested progress.
        first = self.host_reads()
        rerun(first)
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            result, _ = self.host_resume(first, deepcopy(first))
        child.assert_called_once()
        self.assert_inspection(result)
        self.assert_facts(result, **tips, **progress)

    def test_host_final_read_withdraws_unsupported_pending_work(self):
        sha = self.pending_task()
        first, checks = self.host_reads(), self.evidence["action"]["pre_save"]
        rules = [dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[]),
                 dict(workflow=11, name="Unit", gate="pre-save", tasks=["T002"], paths=[])]
        progress = dict(confirmed=["T001"], unproven=[])
        installed = ordinary_host.installed_resume

        def dirty(*args):
            child = installed(*args)
            (self.work / "second.txt").write_text("edited during the check\n")
            return child

        def failed(last, latest):
            latest[0]["result"] = "failure"

        def missing(last, latest):
            latest.clear()

        def stale(last, latest):
            latest[0]["sha"] = self.tips()["head"]

        def unreadable(last, latest):
            latest[0] = None

        def contradictory(last, latest):
            last[2]["action"]["pre_save"][0]["result"] = "failure"

        def absent(last, latest):
            del last[2]["action"]

        def takeover(last, latest):
            last[1]["takeovers"] = ["new owner"]

        def takeover_and_failed(last, latest):
            takeover(last, latest)
            failed(last, latest)

        def takeover_and_contradictory(last, latest):
            takeover(last, latest)
            contradictory(last, latest)

        def rerun(last, latest):
            last[1]["validation"]["runs"][0]["status"] = "in_progress"

        def rerun_and_failed(last, latest):
            rerun(last, latest)
            failed(last, latest)

        def relays(last, latest):
            last[2]["policy"]["relays"] = ["unverified"]

        def unapproved(last, latest):
            last[1]["access"]["permission"] = "read"

        def unchanged(last, latest):
            pass

        def unbound(last, latest):
            last[0] = None

        def unreachable(last, latest):
            last[1] = OSError("GitHub unavailable")

        def unobserved(last, latest):
            last[2] = OSError("Observations unavailable")

        kept = dict(self.tips(), **progress, pending=[sha])
        withdrawn = dict(self.tips(), **progress)
        for change, child, known in (
                (unchanged, dirty, dict(withdrawn, unfinished=True)), (takeover, dirty, dict(withdrawn, unfinished=True)),
                (failed, installed, withdrawn), (missing, installed, withdrawn), (stale, installed, withdrawn),
                (unreadable, installed, withdrawn), (contradictory, installed, withdrawn),
                (absent, installed, self.tips()),
                (takeover_and_failed, installed, withdrawn), (takeover_and_contradictory, installed, withdrawn),
                (rerun_and_failed, installed, withdrawn), (unapproved, installed, self.tips()),
                (takeover, installed, kept), (rerun, installed, kept), (relays, installed, kept),
                # Without its final reads nothing re-proves pending work or progress, but local Git is still current.
                (unbound, dirty, dict(self.tips(), unfinished=True)), (unbound, installed, self.tips()),
                (unreachable, dirty, dict(self.tips(), unfinished=True)), (unreachable, installed, self.tips()),
                (unobserved, dirty, dict(self.tips(), unfinished=True)), (unobserved, installed, self.tips())):
            with self.subTest(change=change.__name__, child=child.__name__):
                last, latest = list(deepcopy(first)), deepcopy(checks)
                change(last, latest)
                with patch.object(ordinary_host, "installed_resume", child):
                    result, _ = self.host_resume(deepcopy(first), last, rules=rules, save="T002",
                                                 checks=[checks, latest])
                self.git("checkout", "--", "second.txt")
                self.assert_inspection(result)
                self.assertNotIn("commit", result)
                self.assert_facts(result, **known)

    def test_host_withdraws_progress_when_a_final_read_is_unavailable(self):
        tips, progress = self.tips(), dict(confirmed=["T001"], unproven=[])
        installed = ordinary_host.installed_resume

        def unchanged(last):
            pass

        def takeover(last):
            last[1]["takeovers"] = ["new owner"]

        def unbound(last):
            last[0] = None

        def unreachable(last):
            last[1] = OSError("GitHub unavailable")

        def unobserved(last):
            last[2] = OSError("Observations unavailable")

        def dirty(*args):
            child = installed(*args)
            (self.work / "input.txt").write_text("edited during the check\n")
            return child

        # Progress stays only where the final reads re-prove it; a missing final read leaves it unknown, not empty.
        for change, child, result_, known in (
                (unchanged, installed, "consistent", dict(tips, **progress, pending=[])),
                (takeover, installed, "stop", dict(tips, **progress, pending=[])),
                (unbound, installed, "stop", dict(tips, pending=[])),
                (unreachable, installed, "stop", dict(tips, pending=[])),
                (unobserved, installed, "stop", dict(tips, pending=[])),
                (unbound, dirty, "stop", dict(tips, pending=[], unfinished=True)),
                (unreachable, dirty, "stop", dict(tips, pending=[], unfinished=True)),
                (unobserved, dirty, "stop", dict(tips, pending=[], unfinished=True))):
            with self.subTest(change=change.__name__, child=child.__name__):
                last = list(self.host_reads())
                change(last)
                with patch.object(ordinary_host, "installed_resume", child):
                    result, host = self.host_resume(self.host_reads(), last)
                self.git("checkout", "--", "input.txt")
                self.assertEqual(result_, result["result"], result)
                if result_ == "stop":
                    self.assert_inspection(result)
                    self.assertEqual([], result["scope"])
                self.assertEqual(2, host.assignment.call_count)
                self.assert_facts(result, **known)

    def test_host_withdraws_local_facts_when_a_git_refresh_fails(self):
        progress = dict(confirmed=["T001"], unproven=[])
        genuine, git = ordinary_host.observe_local, ordinary_host.git

        def failing(calls, status=False):
            """Fail the given local Git refreshes: every read, or only the working-tree status after HEAD."""
            seen = []

            def broken(*args):
                if args[0] == "status":
                    raise subprocess.CalledProcessError(128, "git")
                return git(*args)

            def observe(report):
                seen.append(report)
                if len(seen) not in calls:
                    return genuine(report)
                if not status:
                    raise subprocess.CalledProcessError(128, "git")
                with patch.object(ordinary_host, "git", broken):
                    return genuine(report)
            return observe

        def unchanged(last):
            pass

        def takeover(last):
            last[1]["takeovers"] = ["new owner"]

        def unreachable(last):
            last[1] = OSError("GitHub unavailable")

        tips = self.tips()
        revisions = dict(head=tips["head"], base=tips["base"])
        # A failed refresh leaves no earlier local fact, clean tree or progress standing; the stop and scope stand.
        for name, change, fail, result_, known in (
                ("stable", unchanged, failing(()), "consistent", dict(tips, **progress, pending=[])),
                ("first read", unchanged, failing({1}), "stop", {}),
                ("final read", unchanged, failing({2}), "stop", revisions),
                ("final status", unchanged, failing({2}, status=True), "stop", revisions),
                ("takeover", takeover, failing(()), "stop", dict(tips, **progress, pending=[])),
                ("takeover refresh", takeover, failing({3}), "stop", revisions),
                ("unreachable", unreachable, failing({2}), "stop", revisions)):
            with self.subTest(name):
                last = list(self.host_reads())
                change(last)
                with patch.object(ordinary_host, "observe_local", fail):
                    result, _ = self.host_resume(self.host_reads(), last)
                self.assertEqual(result_, result["result"], result)
                if result_ == "stop":
                    self.assert_inspection(result)
                    self.assertEqual([], result["scope"])
                self.assert_facts(result, **known)

        sha = self.pending_task()
        first, checks = self.host_reads(), self.evidence["action"]["pre_save"]
        rules = [dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[]),
                 dict(workflow=11, name="Unit", gate="pre-save", tasks=["T002"], paths=[])]
        tips = self.tips()
        # A tested pending commit and a clean tree from the first read never outlive a failed final refresh.
        for name, fail, result_, known in (
                ("stable", failing(()), "preservable", dict(tips, **progress, pending=[sha])),
                ("final read", failing({2}), "stop", revisions),
                ("final status", failing({2}, status=True), "stop", revisions)):
            with self.subTest(name, save=True):
                with patch.object(ordinary_host, "observe_local", fail):
                    result, _ = self.host_resume(deepcopy(first), deepcopy(first), rules=rules, save="T002",
                                                 checks=[checks, checks])
                self.assertEqual(result_, result["result"], result)
                if result_ == "stop":
                    self.assert_inspection(result)
                    self.assertNotIn("commit", result)
                self.assert_facts(result, **known)

    def test_host_keeps_proven_progress_when_the_first_head_validation_refuses(self):
        def rerun(first):
            first[1]["validation"]["runs"][0]["status"] = "in_progress"

        def failed(first):
            first[1]["validation"]["runs"][0]["conclusion"] = "failure"

        def unavailable(first):
            first[3] = OSError("Validation unavailable")

        def reads(change):
            first = list(self.published_reads())
            change(first)
            return first, list(deepcopy(first))

        # Control: without an integration, the head's own pending checks leave tested T001 standing.
        first, last = reads(rerun)
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            result, _ = self.host_resume(first, last)
        child.assert_called_once()
        self.assert_inspection(result)
        validation = result["reason"]
        self.assert_facts(result, **self.tips(), confirmed=["T001"], unproven=[], pending=[])

        # A clean integration keeps both tested ticks; the head's refusal still grants no work.
        self.integrate_then_tick(False)
        first, last = reads(rerun)
        result, _ = self.host_resume(first, last)
        self.assert_inspection(result)
        self.assertEqual(([], validation), (result["scope"], result["reason"]))
        self.assert_facts(result, **self.tips(), confirmed=["T001", "T002"], unproven=[], pending=[])

        for case, (change, _) in self.rejected_integrations().items():
            if case in ("spec", "task_intent"):
                continue  # Approval drift refuses before validation; its own test covers the prefix.
            self.integrate_then_tick(change)
            for head in (rerun, failed, unavailable):
                with self.subTest(case=case, head=head.__name__):
                    first, last = reads(head)
                    result, _ = self.host_resume(first, last)
                    self.assert_inspection(result)
                    self.assertEqual([], result["scope"])
                    if head is rerun:
                        self.assertEqual(validation, result["reason"])
                    # The prefix before the refused integration stands; the later tick earns nothing.
                    self.assert_facts(result, **self.tips(), confirmed=["T001"], unproven=[], pending=[])
            # The child's own claims never add the later tick.
            good = json.loads(self.resume(self.evidence).stdout)
            with self.subTest(case=case, forged=True), patch.object(
                    ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                        [], 1, json.dumps(dict(good, confirmed=["T001", "T002"], unproven=[])), "")):
                result, _ = self.host_resume(*reads(rerun))
                self.assertEqual(validation, result["reason"])
                self.assert_facts(result, **self.tips(), pending=[])

    def test_host_refreshes_local_facts_when_the_final_writer_check_stops(self):
        genuine = ordinary_host.verify_writer
        resumed = self.host_reads()
        sha, head = self.pending_task(), self.tips()["head"]
        saved, checks = self.host_reads(), self.evidence["action"]["pre_save"]
        rules = [dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[]),
                 dict(workflow=11, name="Unit", gate="pre-save", tasks=["T002"], paths=[])]
        progress = dict(confirmed=["T001"], unproven=[])
        saving = dict(rules=rules, save="T002", checks=[checks, checks])

        def edit():
            (self.work / "input.txt").write_text("edited during the check\n")

        def move(commit):
            self.git("reset", "-q", "--hard", commit)

        # An edit or commit during the final writer check is a newer local observation than the one before it.
        for name, start, first, change, options, known in (
                ("save edited", sha, saved, edit, saving, dict(progress, local=sha, unfinished=True)),
                ("save moved", sha, saved, partial(move, head), saving, dict(local=head, unfinished=False)),
                ("resume edited", head, resumed, edit, {}, dict(progress, local=head, unfinished=True, pending=[])),
                ("resume moved", head, resumed, partial(move, sha), {}, dict(local=sha, unfinished=False))):
            with self.subTest(name):
                move(start)
                calls = []

                def racing(*args):
                    calls.append(args)
                    if len(calls) > 1:
                        change()
                    return genuine(*args)

                with patch.object(ordinary_host, "verify_writer", racing):
                    result, _ = self.host_resume(deepcopy(first), deepcopy(first), **options)
                self.assertEqual(2, len(calls))
                self.assert_inspection(result)
                self.assert_facts(result, **dict(self.tips(), **known))

    def test_host_rechecks_introducing_commits_when_the_final_writer_check_stops(self):
        tips, progress = self.tips(), dict(confirmed=["T001"], unproven=[], pending=[])
        genuine = self.introducing_reads

        def takeover(last):
            last[1]["takeovers"] = ["new owner"]

        def unchanged(last):
            pass

        def rerun(*args, **kwargs):
            page = genuine(*args, **kwargs)
            if len(reads) > 0:
                page["workflow_runs"][0].update(status="in_progress", conclusion=None)
            reads.append(page)
            return page

        def stable(*args, **kwargs):
            reads.append(genuine(*args, **kwargs))
            return reads[-1]

        # Losing the writer keeps only progress the same final reads re-prove; the writer stop stays the reason.
        for change, introducing, result_, known in (
                (unchanged, stable, "consistent", dict(tips, **progress)),
                (takeover, stable, "stop", dict(tips, **progress)),
                (takeover, rerun, "stop", dict(tips, pending=[]))):
            with self.subTest(change=change.__name__, introducing=introducing.__name__):
                reads = []
                last = self.host_reads()
                change(last)
                with patch.object(self, "introducing_reads", introducing):
                    result, _ = self.host_resume(self.host_reads(), last)
                self.assertEqual(result_, result["result"], result)
                if result_ == "stop":
                    self.assert_inspection(result)
                    self.assertEqual("Verify the open PR and resolve holds, triage or takeover requests",
                                     result["reason"])
                self.assertEqual(2, len(reads))
                self.assert_facts(result, **known)

    def test_host_keeps_proven_progress_when_the_first_writer_check_stops(self):
        tips, progress = self.tips(), dict(confirmed=["T001"], unproven=[], pending=[])
        genuine = self.introducing_reads
        writer = "Verify the open PR and resolve holds, triage or takeover requests"

        def changed(*args, **kwargs):
            page = genuine(*args, **kwargs)
            page["workflow_runs"][0].update(status="in_progress", conclusion=None)
            return page

        def missing(*args, **kwargs):
            return dict(genuine(*args, **kwargs), total_count=0, workflow_runs=[])

        def taken(head=None):
            first = self.host_reads()
            first[1]["takeovers"] = ["new owner"]
            if head:
                first[1]["pr"]["head"]["sha"] = head
            return first

        # No change: the writer holds and the host credits what both checks prove.
        result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.assertEqual(("consistent", "T002"), (result["result"], result["task"]), result)
        self.assert_facts(result, **tips, **progress)
        # A first-read takeover keeps its stop and empty scope, but still reports the facts it independently proves.
        for introducing, known in ((genuine, dict(tips, **progress)), (changed, dict(tips, pending=[])),
                                   (missing, dict(tips, pending=[]))):
            with self.subTest(introducing=introducing.__name__), patch.object(self, "introducing_reads", introducing):
                result, host = self.host_resume(taken(), taken())
                self.assert_inspection(result)
                self.assertEqual(("maintainer", writer, []), (result["actor"], result["reason"], result["scope"]))
                self.assertEqual(1, host.assignment.call_count)
                self.assert_facts(result, **known)
        # A head that no longer matches its remote-tracking ref proves no checkpoint facts.
        result, _ = self.host_resume(taken("0" * 40), taken("0" * 40))
        self.assert_inspection(result)
        self.assertEqual(writer, result["reason"])
        self.assert_facts(result, local=tips["local"], unfinished=False)
        # Host and child must agree; a forged child never earns credit for the host.
        child = json.loads(self.resume(self.evidence).stdout)
        for code, claims in ((0, dict(confirmed=["T001", "T002"], unproven=[])),
                             (0, dict(confirmed=[], unproven=["T001"])),
                             (1, dict(child, result="stop", actor="agent", task=None, reason="Forged",
                                      confirmed=["T001", "T002"], unproven=[]))):
            with self.subTest(code=code, claims=claims["confirmed"]), \
                    patch.object(ordinary_host, "installed_resume", return_value=subprocess.CompletedProcess(
                        [], code, json.dumps(dict(child, **claims)), "")):
                result, _ = self.host_resume(taken(), taken())
            self.assertEqual(writer, result["reason"])
            self.assert_facts(result, **tips, pending=[])

    def test_host_checks_and_passes_only_detached_reads(self):
        first, last = self.host_reads(), self.host_reads()
        checked = deepcopy(first[2])
        trusted, installed, inputs = ordinary_host.trusted_verifier, ordinary_host.installed_resume, []

        def mutating(host, private):
            # A publisher reusing its records changes those it already returned while the host resolves the verifier.
            first[1]["pr"]["labels"].append(dict(name="hold"))
            first[2]["readings"] = dict(context=1, usage=1, observed=1)
            first[2]["session"]["scope"] = ["T009"]
            return trusted(host, private)

        def recorded(feature, evidence, *args):
            inputs.append(json.loads(json.dumps(evidence)))
            return installed(feature, evidence, *args)

        with patch.object(ordinary_host, "trusted_verifier", mutating), \
                patch.object(ordinary_host, "installed_resume", recorded):
            result, _ = self.host_resume(first, last)
        self.assertEqual([checked], inputs)
        self.assertEqual(("consistent", "T002", ["T002"]), (result["result"], result["task"], result["scope"]))
        self.assert_facts(result, **self.tips(), confirmed=["T001"], unproven=[], pending=[])

    def test_host_git_reads_ignore_ambient_configuration_and_never_fetch(self):
        traced, fetched = self.work.parent / "traced", self.work.parent / "fetched"
        config = self.work.parent / "ambient"
        config.write_text(f"[trace2]\n\teventTarget = {traced}\n")
        self.git("config", "remote.origin.promisor", "true")
        self.git("config", "remote.origin.uploadpack", f"touch '{fetched}'; false")
        ambient = dict(self.env, GIT_CONFIG_GLOBAL=str(config), GIT_DIR=str(self.work.parent / "elsewhere"),
                       HOME=str(self.work.parent))
        absent = "1" * 40
        for name, read in dict(git=lambda sha: ordinary_host.git("show", f"{sha}:{FEATURE}/tasks.md"),
                               task_text=lambda sha: ordinary_host.task_text(sha, FEATURE)).items():
            with self.subTest(reader=name), chdir(self.work), patch.dict(os.environ, ambient, clear=True):
                self.assertIn("T001", read(self.evidence["action"]["local"]))
                with self.assertRaises(subprocess.CalledProcessError):
                    read(absent)
                self.assertFalse(traced.exists())
                self.assertFalse(fetched.exists())

    def test_host_checks_twice_around_installed_resume(self):
        refs = self.git("ls-remote", "origin")
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            result, host = self.host_resume(self.host_reads(), self.host_reads())
        child.assert_called_once()
        self.assertEqual(2, host.assignment.call_count)
        self.assertEqual(2, host.github.call_count)
        self.assertEqual(2, host.observations.call_count)
        self.assertEqual("consistent", result["result"])
        self.assertEqual("T002", result["task"])
        self.assertNotIn("next", result)
        self.assertEqual(refs, self.git("ls-remote", "origin"))
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_host_before_requires_fresh_final_read(self):
        first = self.host_reads()
        result, _ = self.host_resume(first, deepcopy(first))
        self.assertEqual("consistent", result["result"])
        first[2]["action"]["event"] = "before"
        last = deepcopy(first)
        last[2]["readings"] = dict(context=100, usage=0, observed=1)
        result, host = self.host_resume(first, last, before="T002")
        self.assertEqual("consistent", result["result"])
        self.assertEqual(2, host.assignment.call_count)
        with patch.object(ordinary_host, "time") as clock:
            clock.time.side_effect = [self.start + 60, self.start + 47 * 60 + 1]
            result, host = self.host_resume(first, deepcopy(first), before="T002")
        self.assertEqual(2, host.assignment.call_count)
        self.assert_inspection(result)
        self.assertIn("reserve", result["reason"])
        for change in ("runner", "check", "refusal", "assignment"):
            with self.subTest(change=change):
                last = deepcopy(first)
                if change == "runner":
                    last[1]["jobs"]["jobs"][0]["runner_id"] += 1
                elif change == "check":
                    last[1]["validation"]["runs"][0]["status"] = "in_progress"
                elif change == "refusal":
                    last[2]["policy"]["refusals"] = ["platform"]
                else:
                    last[0]["caller"]["session"] = "other"
                result, host = self.host_resume(first, last, before="T002")
                self.assertEqual(2, host.assignment.call_count)
                self.assert_inspection(result)
        self.assert_inspection(self.host_resume(first, deepcopy(first), before="T001")[0])

    def test_host_reports_the_installed_blocker_and_actor(self):
        start = int(time.time()) - 48 * 60
        self.env["SDD_SESSION_START"] = str(start)
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["start"] = start
        first = self.host_reads()
        first[2]["action"]["event"] = "before"
        refs = self.git("ls-remote", "origin")
        reserve = dict(result="stop", actor="agent", task=None, reason="Preserve the shutdown reserve and session limit")
        with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
            self.assertEqual(reserve, self.decision(self.host_resume(first, deepcopy(first), before="T002")[0]))
            child.assert_not_called()
            with patch.object(ordinary_host, "time") as clock:
                clock.time.return_value = start + 60
                self.assertEqual(reserve, self.decision(self.host_resume(first, deepcopy(first), before="T002")[0]))
                child.assert_called_once()
                taken = deepcopy(first)
                taken[2]["session"]["takeover"] = ["new owner"]
                self.assertEqual(dict(result="stop", actor="maintainer", task=None,
                                      reason="Resolve holds, takeover or triage before acting"),
                                 self.decision(self.host_resume(taken, deepcopy(taken), before="T002")[0]))
                self.assertEqual(2, child.call_count)
                rival = deepcopy(first)
                rival[2]["session"]["active"].append(dict(rival[2]["session"]["caller"], session="session-3"))
                result, _ = self.host_resume(rival, deepcopy(rival), before="T002")
                # A first-read writer stop runs the installed check only to inspect; the stop and empty scope stand.
                self.assertEqual(3, child.call_count)
                self.assertEqual(("stop", "maintainer", []), (result["result"], result["actor"], result["scope"]))
        refused = "Installed check refused; inspect current status"
        stop = dict(event="before", result="stop", actor="agent", task=None, reason="Refresh the local revision")
        for code, output in ((1, "not json"), (1, json.dumps(dict(stop, result="consistent"))),
                             (1, json.dumps(dict(stop, actor="reviewer"))), (1, json.dumps(dict(stop, event="save"))),
                             (1, json.dumps(dict(stop, reason=""))), (2, json.dumps(stop))):
            with self.subTest(code=code, output=output), patch.object(ordinary_host, "time") as clock, \
                    patch.object(ordinary_host, "installed_resume") as child:
                clock.time.return_value = start + 60
                child.return_value = subprocess.CompletedProcess([], code, output, "")
                self.assertEqual(dict(result="stop", actor="maintainer", task=None, reason=refused),
                                 self.decision(self.host_resume(first, deepcopy(first), before="T002")[0]))
        self.assertEqual(refs, self.git("ls-remote", "origin"))
        self.assertEqual("", self.git("status", "--porcelain"))

    def relay_reads(self):
        self.prepare("".join(f"- [ ] T{i:03d} Task\n" for i in range(3, 10)))
        tips = [self.evidence["checkpoint"]["tip"]]
        for index in range(2, 9):
            self.finish_task(index)
            tips.append(self.evidence["checkpoint"]["tip"])
        session = self.evidence["session"]
        session["scope"] = ["T009"]
        for writer in (session["caller"], *session["active"]):
            writer["launch"] = tips[-1]
        relays = [dict(approval=1, after=i + 1, tasks=i, passes=0, run=i + 2) for i in range(1, 9)]
        self.evidence["policy"].update(automatic=True, relays=relays)
        first = self.host_reads()
        assignment, github, projection, _ = first
        projection["action"]["event"] = "before"
        assignment["relay_id"] = 108
        author = dict(type="User", login="relay", id=16)
        github["relay_access"]["relay"] = dict(user=author.copy(), permission="write")
        for i, tip in enumerate(tips, 1):
            body = f"<!-- sdd-auto-continue:relay after={i+1} approval=1 session={i} tasks={i} passes=0 -->"
            stamp = f"2026-12-21T00:00:0{i}Z"
            comment = dict(id=100 + i, body=body, user=author.copy(),
                           created_at=stamp, updated_at=stamp)
            github["relays"].append(dict(comment=comment, run=i + 2, run_attempt=1, sha=tip))
            launch = tips[i - 2] if i > 1 else assignment["approval"]
            github["runs"]["workflow_runs"].append(dict(github["run"], id=i + 1, status="completed", head_sha=launch))
            github["runs"]["total_count"] += 1
        return tips, relays, first

    def test_before_uses_actual_relay_progress_and_cap(self):
        tips, relays, first = self.relay_reads()
        self.before("T009")
        result, _ = self.host_resume(first, deepcopy(first), before="T009")
        self.assertEqual("consistent", result["result"], result)
        for key in ("after", "tasks"):
            altered = deepcopy(first)
            comment = altered[1]["relays"][-1]["comment"]
            prior = relays[-2][key]
            comment["body"] = comment["body"].replace(f"{key}={prior + 1}", f"{key}={prior}")
            altered[2]["policy"]["relays"][-1][key] = prior
            self.assert_inspection(self.host_resume(altered, deepcopy(altered), before="T009")[0])
        for field, value in (("sha", tips[0]), ("run", 8)):
            altered = deepcopy(first)
            altered[1]["relays"][-1][field] = value
            self.assert_inspection(self.host_resume(altered, deepcopy(altered), before="T009")[0])
        for field, value in (("after", 8), ("run", 9), ("tasks", 7), ("passes", 1)):
            old = relays[-1][field]
            relays[-1][field] = value
            self.before("T009", code=1)
            relays[-1][field] = old
        relays.insert(0, dict(approval=1, after=1, tasks=0, passes=0, run=2))
        self.before("T009", code=1)
        self.evidence["policy"]["automatic"] = False
        self.before("T009", code=1)

    def test_host_requires_independent_write_access_for_each_relay_author(self):
        _, _, first = self.relay_reads()
        for author, permission in ((16, "read"), (17, "write"), (None, None)):
            with self.subTest(author=author, permission=permission):
                altered = deepcopy(first)
                github = altered[1]
                access = github["relay_access"].pop("relay")
                if author is not None:
                    access["user"]["id"] = author
                    access["permission"] = permission
                    github["relay_access"]["relay"] = access
                for source in github["relays"]:
                    source.update(login="relay", permission="write")
                result, _ = self.host_resume(altered, deepcopy(altered), before="T009")
                self.assert_inspection(result)
                self.assertEqual("Verify the original trusted continuation request", result["reason"])

    def test_host_binds_historical_relay_starts_to_the_pr_and_attempt(self):
        _, _, first = self.relay_reads()
        github, projection = first[1:3]
        relay = github["relays"][0]
        # This launch is not also the preceding session for a later relay.
        runs = github["runs"]
        original = next(run for run in runs["workflow_runs"] if run["id"] == relay["run"])
        runs["workflow_runs"].append(dict(original, id=21))
        runs["total_count"] += 1
        relay["run"] = projection["policy"]["relays"][0]["run"] = 21
        self.assertEqual("consistent", self.host_resume(first, deepcopy(first), before="T009")[0]["result"])
        for field, value in (("repository", dict(full_name="other/project")),
                             ("pull_requests", [dict(number=44)]), ("event", "push"), ("run_attempt", 2)):
            with self.subTest(field=field):
                altered = deepcopy(first)
                altered[1]["runs"]["workflow_runs"][-1][field] = value
                result, _ = self.host_resume(altered, deepcopy(altered), before="T009")
                self.assert_inspection(result)
                self.assertEqual("Verify the automatic session launch and attempt", result["reason"])

    def test_host_requires_independent_latest_validation(self):
        for group, field, value in (
            ("runs", "status", "in_progress"), ("runs", "conclusion", "failure"),
            ("runs", "event", "push"), ("runs", "repository", "other/project"),
            ("runs", "run_attempt", 2), ("runs", "head_sha", "0" * 40),
            ("runs", "base_sha", "b" * 40), ("runs", "workflow_id", 99),
            ("runs", "run_started_at", "2026-12-21T00:01:00Z"),
            ("jobs", "id", 99), ("jobs", "name", "Other"), ("jobs", "run_attempt", 2),
            ("jobs", "check_id", 99), ("jobs", "conclusion", "failure"),
            ("checks", "status", "queued"), ("checks", "app", "other"),
            ("checks", "suite_id", 16), ("checks", "job_id", 99), ("checks", "id", 99),
            ("checks", "head_sha", "0" * 40), ("checks", "conclusion", "cancelled"),
        ):
            with self.subTest(group=group, field=field):
                first = self.host_reads()
                first[1]["validation"][group][0][field] = value
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)
        for group in ("runs", "jobs", "checks"):
            for count in (0, 2):
                first = self.host_reads()
                first[1]["validation"][group] *= count
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)

    def test_host_rejects_stale_success_when_latest_validation_failed(self):
        for change in (dict(run_attempt=2), dict(id=19, run_number=3, check_suite_id=21),
                       dict(id=9, run_number=1, run_attempt=2, check_suite_id=19)):
            for on_refresh in (False, True):
                with self.subTest(change=change, on_refresh=on_refresh):
                    first = self.host_reads()
                    last = deepcopy(first)
                    listing = last[3]
                    previous = listing["workflow_runs"][0]
                    failed = dict(previous, **change, conclusion="failure", run_started_at="2026-12-21T00:03:00Z")
                    if failed["id"] == previous["id"]:
                        listing["workflow_runs"] = [failed]
                    else:
                        listing.update(total_count=2, workflow_runs=[previous, failed])
                        if failed["run_number"] < previous["run_number"]:
                            older = dict(failed, run_attempt=1, conclusion="success",
                                         run_started_at="2026-12-21T00:01:00Z")
                            first[3].update(total_count=2, workflow_runs=[older, previous])
                    with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                        result, _ = self.host_resume(first if on_refresh else last, last)
                    self.assert_inspection(result)
                    # A first-read refusal runs the installed check once to re-prove earlier progress only.
                    self.assertEqual(1, child.call_count)
                    self.assertEqual([], result["scope"])

    def test_host_stops_when_current_attempt_order_is_unknown(self):
        first = self.host_reads()
        run = first[3]["workflow_runs"][0]
        for stamp in (None, "not a GitHub timestamp", run["run_started_at"]):
            with self.subTest(stamp=stamp):
                older = dict(run, id=9, run_number=1, run_attempt=2, check_suite_id=19, conclusion="failure")
                if stamp is None:
                    del older["run_started_at"]
                else:
                    older["run_started_at"] = stamp
                unclear = (*first[:3], dict(total_count=2, workflow_runs=[older, run]))
                with patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                    result, _ = self.host_resume(unclear, unclear)
                self.assert_inspection(result)
                child.assert_called_once()
                self.assertEqual([], result["scope"])

    def test_host_requires_complete_scoped_validation_run_listing(self):
        first = self.host_reads()
        run = first[3]["workflow_runs"][0]
        for listing in (None, dict(total_count=2, workflow_runs=[run]),
                        dict(total_count=2, workflow_runs=[run, dict(run, run_attempt=2,
                                                                    run_started_at="2026-12-21T00:03:00Z")]),
                        dict(total_count=1, workflow_runs=[dict(run, base_sha="b" * 40)])):
            with self.subTest(listing=listing):
                incomplete = (*first[:3], listing)
                result, _ = self.host_resume(incomplete, incomplete)
                self.assert_inspection(result)

    def test_host_requires_trusted_introducing_commit_validation(self):
        result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.assertEqual("consistent", result["result"], result)
        for name, records in (("missing", None), ("untrusted workflow", [dict(self.introduced(
                self.evidence["checkpoint"]["transitions"][0]["commit"])[0], workflow=99)])):
            with self.subTest(case=name):
                first = self.host_reads()
                first[2]["checkpoint"]["transitions"][0]["validation"] = records
                result, _ = self.host_resume(first, deepcopy(first))
                self.assertEqual(("stop", "maintainer"), (result["result"], result["actor"]), result)
                self.assertIn("introducing", result["reason"].lower(), result)

    def test_host_corroborates_introducing_validation_with_its_own_reads(self):
        commit = self.evidence["checkpoint"]["transitions"][0]["commit"]
        base = self.evidence["action"]["base"]["sha"]
        genuine = self.introduced(commit)[0]
        merge = {order: self.git("commit-tree", f"{commit}^{{tree}}", "-p", order[0], "-p", order[1], "-m", "test")
                 for order in ((base, commit), (commit, base))}
        unrelated = self.git("commit-tree", f"{base}^{{tree}}", "-p", base, "-p", commit, "-m", "test")
        reads = self.introducing_reads

        def altered(change):
            def read(*args, **kwargs):
                page = reads(*args, **kwargs)
                return change(page) or page
            return read

        def newer(page):
            page["workflow_runs"].append(dict(page["workflow_runs"][0], id=16, run_started_at="2026-12-21T00:03:00Z",
                                              conclusion="failure"))
            page["jobs"].append(dict(page["jobs"][0], id=33, run_id=16, check_id=34))
            page["checks"].append(dict(page["checks"][0], id=34, job_id=33, conclusion="failure"))
            page.update(total_count=2, jobs_total_count=2, checks_total_count=2)

        forged = dict(run=dict(genuine, run=99), attempt=dict(genuine, attempt=2, latest_attempt=2),
                      job=dict(genuine, job=99), check=dict(genuine, check=99), result=dict(genuine, result="failure"),
                      merge=dict(genuine, sha=merge[(base, commit)]),
                      unrelated_base=dict(genuine, base=merge[(base, commit)]))
        observed = dict(missing=lambda *a, **k: None, truncated=altered(lambda page: page.update(total_count=2)),
                        failed=altered(lambda page: page["checks"][0].update(conclusion="failure")),
                        superseded=altered(newer),
                        other_pr=altered(lambda page: page["workflow_runs"][0].update(pr=44)),
                        attempt=altered(lambda page: page["jobs"][0].update(run_attempt=2)),
                        reversed=altered(lambda page: page["checks"][0].update(head_sha=merge[(commit, base)])),
                        unrelated=altered(lambda page: page["checks"][0].update(head_sha=unrelated)))
        cases = [(name, [record], None) for name, record in forged.items()]
        cases += [(name, [genuine], read) for name, read in observed.items()]
        cases.append(("reversed merge", [dict(genuine, sha=merge[(commit, base)])], observed["reversed"]))
        cases.append(("unrelated merge", [dict(genuine, sha=unrelated)], observed["unrelated"]))
        for name, records, read in cases:
            with self.subTest(case=name), \
                    patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                first = self.host_reads()
                first[2]["checkpoint"]["transitions"][0]["validation"] = records
                with patch.object(self, "introducing_reads", read or reads):
                    result, _ = self.host_resume(first, deepcopy(first))
                child.assert_not_called()
                self.assert_inspection(result)
                self.assertEqual("maintainer", result["actor"])
                self.assertIn(result["reason"], (ordinary_host.INTRODUCING, "Refresh incomplete GitHub pages"))
        first = self.host_reads()
        first[2]["checkpoint"]["transitions"][0]["validation"] = [dict(genuine, sha=merge[(base, commit)])]
        with patch.object(self, "introducing_reads",
                          altered(lambda page: page["checks"][0].update(head_sha=merge[(base, commit)]))):
            result, host = self.host_resume(first, deepcopy(first))
        self.assertEqual("consistent", result["result"], result)
        host.introducing_validation.assert_called_with(REPO, 11, pr=43, head_ref=BRANCH, head_sha=commit,
                                                       base_ref="main", base_sha=base)

    def test_host_credits_introducing_results_only_when_run_job_and_check_all_succeed(self):
        commit = self.evidence["checkpoint"]["transitions"][0]["commit"]
        base = self.evidence["action"]["base"]["sha"]
        genuine = self.introduced(commit)[0]
        states = dict(failed=("completed", "failure"), cancelled=("completed", "cancelled"),
                      pending=("in_progress", None), unfinished=("in_progress", "success"),
                      unknown=("completed", None))
        reads = self.introducing_reads
        for row in ("workflow_runs", "jobs", "checks"):
            for state, (status, conclusion) in states.items():
                def contradictory(*args, **kwargs):
                    page = reads(*args, **kwargs)
                    page[row][0].update(status=status, conclusion=conclusion)
                    return page

                with self.subTest(row=row, state=state), \
                        patch.object(self, "introducing_reads", contradictory), \
                        patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                    first = self.host_reads()
                    host = Mock()
                    host.introducing_validation.side_effect = contradictory
                    with chdir(self.work):
                        observed = ordinary_host.introducing_result(host, first[1]["pr"], 11, "Harness", commit, base)
                    self.assertNotEqual("success", observed["result"])

                    first[2]["checkpoint"]["transitions"][0]["validation"] = [genuine]
                    result, _ = self.host_resume(first, deepcopy(first))
                    self.assert_inspection(result)
                    self.assertEqual(ordinary_host.INTRODUCING, result["reason"])
                    child.assert_not_called()

                    # An accurate unsuccessful record still reaches the installed check, which leaves it unproven.
                    first = self.host_reads()
                    first[2]["checkpoint"]["transitions"][0]["validation"] = [observed]
                    result, _ = self.host_resume(first, deepcopy(first))
                    self.assert_inspection(result)
                    child.assert_called_once()

    def test_host_accepts_current_successful_attempt_for_exact_pr_revisions(self):
        first = self.host_reads()
        validation, action, listing = first[1]["validation"], first[2]["action"], first[3]
        validation["runs"][0].update(run_attempt=2)
        validation["jobs"][0].update(run_attempt=2, id=17, check_id=18)
        validation["checks"][0].update(id=18, job_id=17)
        for key in ("required", "validation"):
            action[key][0].update(attempt=2, job=17, check=18)
        action["validation"][0]["latest_attempt"] = 2
        current = listing["workflow_runs"][0]
        current["run_attempt"] = 2
        earlier_attempt = dict(current, id=19, run_number=3, run_attempt=1, check_suite_id=21,
                               conclusion="failure", run_started_at="2026-12-21T00:01:00Z")
        listing.update(total_count=2, workflow_runs=[current, earlier_attempt])

        result, host = self.host_resume(first, deepcopy(first))
        self.assertEqual(("consistent", "T002"), (result["result"], result["task"]), result)
        lookup = call(REPO, 11, pr=43, head_ref=BRANCH, head_sha=action["head"]["sha"],
                      base_ref="main", base_sha=action["base"]["sha"])
        self.assertEqual([lookup, lookup], host.validation_runs.call_args_list)

    def test_host_rejects_truncated_validation_pages_even_with_matching_records(self):
        first = self.host_reads()
        for key in ("jobs_total_count", "checks_total_count"):
            for on_refresh in (False, True):
                with self.subTest(count=key, on_refresh=on_refresh):
                    partial = deepcopy(first)
                    partial[1]["validation"][key] = 2
                    initial = first if on_refresh else partial
                    result, _ = self.host_resume(initial, partial)
                    self.assert_inspection(result)
                    self.assertEqual("Refresh incomplete GitHub pages", result["reason"])

    def test_host_derives_task_order_and_required_checks_before_child(self):
        first = self.host_reads()
        second = deepcopy(first)
        second[2]["action"]["prerequisites"] = []
        with patch.object(ordinary_host, "installed_resume", return_value=self.resume(self.evidence)) as child:
            result, _ = self.host_resume(second, deepcopy(second))
            self.assert_inspection(result)
            child.assert_not_called()
        harness = dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[])
        extra = dict(harness, name="Task checks", tasks=["T002"])
        for rules in ([], [harness, extra], [harness, harness]):
            self.assert_inspection(self.host_resume(first, deepcopy(first), rules=rules)[0])
        rules = [harness, dict(extra, gate="pre-save"), dict(extra, tasks=["T003"])]
        result, _ = self.host_resume(first, deepcopy(first), rules=rules)
        self.assertEqual("consistent", result["result"])

    def test_host_requires_published_checks_for_completed_prerequisites(self):
        first = self.host_reads()
        validation = first[1]["validation"]
        validation["jobs"].append(dict(validation["jobs"][0], id=23, check_id=24, name="First task"))
        validation["checks"].append(dict(validation["checks"][0], id=24, job_id=23, name="First task"))
        validation.update(jobs_total_count=2, checks_total_count=2)
        rules = [dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[]),
                 dict(workflow=11, name="First task", gate="published", tasks=["T001"], paths=["first.txt"])]

        failed = deepcopy(first)
        failed[1]["validation"]["checks"][1]["conclusion"] = "failure"
        result, _ = self.host_resume(failed, deepcopy(failed), rules=rules)
        self.assert_inspection(result)
        self.assertEqual("Verify successful checks from the latest attempt", result["reason"])

        for key in ("required", "validation"):
            records = first[2]["action"][key]
            records.append(dict(records[0], job=23, check=24))
        both = ("Harness", "First task")
        result, _ = self.host_resume(first, deepcopy(first), rules=rules, introducing=both)
        self.assertEqual(ordinary_host.INTRODUCING, result["reason"])
        records = first[2]["checkpoint"]["transitions"][0]["validation"]
        records.append(dict(records[0], job=23, check=24))
        result, _ = self.host_resume(first, deepcopy(first), rules=rules, introducing=both)
        self.assertEqual("consistent", result["result"])
        self.assertEqual("T002", result["task"])

    def test_host_checks_exact_test_merge_parents(self):
        action = self.evidence["action"]
        base, head = action["base"]["sha"], action["head"]["sha"]

        def plumbing(*args, data):
            return subprocess.run(["git", *args], cwd=self.work, env=self.env, input=data, check=True,
                                  text=True, capture_output=True).stdout.strip()

        blob = plumbing("hash-object", "-w", "--stdin", data="unreviewed\n")
        extended = plumbing("mktree", data=self.git("ls-tree", "HEAD") + f"\n100644 blob {blob}\tunreviewed.txt\n")
        cases = dict(clean=("HEAD^{tree}", base, head), reversed=("HEAD^{tree}", head, base),
                     content=(extended, base, head))
        for case, (tree, *parents) in cases.items():
            tested = self.git("commit-tree", tree, "-p", parents[0], "-p", parents[1], "-m", "test merge")
            first = self.host_reads()
            first[1]["validation"]["checks"][0]["head_sha"] = tested
            projection = first[2]["action"]
            projection["required"][0]["sha"] = projection["validation"][0]["sha"] = tested
            with self.subTest(merge=case), \
                    patch.object(ordinary_host, "installed_resume", wraps=ordinary_host.installed_resume) as child:
                result, _ = self.host_resume(first, deepcopy(first))
                if case == "clean":
                    self.assertEqual("consistent", result["result"], result)
                    continue
                # The host refuses the ordered parents with other content itself; the installed check only inspects.
                child.assert_called_once()
                self.assert_inspection(result)
                self.assertEqual(([], "Verify the tested revision and ordered merge parents"),
                                 (result["scope"], result["reason"]))

    def test_host_revalidates_both_sides_of_integrated_base_rename(self):
        stale = self.host_reads()[1]["validation"]
        checkout = str(self.work.parent / "base")
        self.git("worktree", "add", "--detach", checkout, "origin/main")
        self.git("-C", checkout, "mv", "input.txt", "renamed.txt")
        self.git("-C", checkout, "commit", "-qm", "rename input")
        self.git("-C", checkout, "push", "origin", "HEAD:refs/heads/main")
        action = self.evidence["action"]
        base = self.git("rev-parse", "origin/main")
        self.evidence["advertised"]["refs/heads/main"] = action["base"]["sha"] = base
        first = self.host_reads()
        self.assert_inspection(self.host_resume(first, deepcopy(first))[0])
        self.git("merge", "--no-edit", "origin/main")
        self.git("push", "origin", "HEAD")
        head = self.git("rev-parse", "HEAD")
        self.evidence["checkpoint"]["tip"] = self.evidence["advertised"][f"refs/heads/{BRANCH}"] = head
        action["local"] = action["head"]["sha"] = head
        action["required"][0]["sha"] = action["validation"][0]["sha"] = head
        for writer in (self.evidence["session"]["caller"], *self.evidence["session"]["active"]):
            writer["launch"] = head
        first = self.host_reads()
        first[1]["validation"] = stale
        self.assert_inspection(self.host_resume(first, deepcopy(first))[0])
        first = self.host_reads()
        harness = dict(workflow=11, name="Harness", gate="published", tasks=[], paths=[])
        for path in ("input.txt", "renamed.txt", "unaffected.txt"):
            rules = [harness, dict(harness, name="Input check", paths=[path])]
            result, _ = self.host_resume(first, deepcopy(first), rules=rules)
            self.assertEqual("consistent" if path == "unaffected.txt" else "stop", result["result"])
        validation = first[1]["validation"]
        validation["jobs"].append(dict(validation["jobs"][0], id=23, check_id=24, name="Input check"))
        validation["checks"].append(dict(validation["checks"][0], id=24, job_id=23, name="Input check"))
        validation.update(jobs_total_count=2, checks_total_count=2)
        for key in ("required", "validation"):
            records = first[2]["action"][key]
            records.append(dict(records[0], job=23, check=24))
        rules = [harness, dict(harness, name="Input check", paths=["input.txt"])]
        self.assertEqual("consistent", self.host_resume(first, deepcopy(first), rules=rules)[0]["result"])

    def test_host_requires_own_binding_not_a_successful_child(self):
        self.assertEqual(0, self.resume(self.evidence).returncode)
        result = ordinary_host.resume(FEATURE)
        self.assert_inspection(result)
        self.assertIn("host binding unavailable", result["reason"])
        first = (None, *self.host_reads()[1:])
        result, host = self.host_resume(first, self.host_reads())
        self.assert_inspection(result)
        host.github.assert_not_called()
        host.observations.assert_not_called()

    def test_default_host_allows_inspection_only_for_every_event(self):
        self.assertEqual(0, self.resume(self.evidence).returncode)
        refs = self.git("ls-remote", "origin")
        expected = dict(result="stop", actor="maintainer", task=None,
                        reason="Native host binding unavailable; inspect only")
        with chdir(self.work), patch.dict(os.environ, self.env, clear=True), \
                patch.object(ordinary_host, "installed_resume") as child:
            results = dict(resume=ordinary_host.resume(FEATURE), before=ordinary_host.before(FEATURE, "T002"),
                           save=ordinary_host.save(FEATURE, "T002"))
        child.assert_not_called()
        for event, result in results.items():
            with self.subTest(event=event):
                self.assertEqual(expected, self.decision(result))
                self.assertEqual((event, []), (result["event"], result["scope"]))
                self.assert_facts(result)
        self.assertEqual(refs, self.git("ls-remote", "origin"))
        self.assertEqual("", self.git("status", "--porcelain"))

    def test_host_distinguishes_launch_from_a_later_verified_tip(self):
        first = self.host_reads()
        assignment, github, projection, _ = first
        launch = projection["approval"]["transition"]
        for writer in (assignment["caller"], projection["session"]["caller"], *projection["session"]["active"]):
            writer["launch"] = launch
        for record in (github["run"], github["runs"]["workflow_runs"][0], github["jobs"]["jobs"][0]):
            record["head_sha"] = launch
        projection["session"]["scope"] = ["T001", "T002"]
        self.assertEqual(0, self.resume(projection).returncode)
        result, _ = self.host_resume(first, deepcopy(first))
        self.assert_inspection(result)
        assignment["published"] = [projection["checkpoint"]["tip"]]
        result, _ = self.host_resume(first, deepcopy(first))
        self.assertEqual("consistent", result["result"])
        self.assertEqual("T002", result["task"])

    def test_host_rejects_replayed_approval_and_superseded_attempt(self):
        for field, value in (("round", 2), ("approval", "a" * 40)):
            with self.subTest(field=field):
                first = self.host_reads()
                first[0][field] = value
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)
        first = self.host_reads()
        runs = first[1]["runs"]
        runs["total_count"] += 1
        runs["workflow_runs"].append(dict(first[1]["run"], run_attempt=2, status="completed"))
        result, _ = self.host_resume(first, deepcopy(first))
        self.assert_inspection(result)

    def test_approval_permalinks_in_ledger_prose(self):
        for reference, accepted in (
            (f"({DECISION}) for the reviewed design", True),
            (f"[approval]({DECISION})", True),
            (f"[approval]({DECISION}9)", False),
            (f"[approval]({DECISION}?other=id)", False),
        ):
            with self.subTest(reference=reference):
                self.prepare(approval_reference=reference)
                installed, host, child = self.resume_both()
                self.assertEqual(0 if accepted else 1, installed.returncode, installed.stdout)
                self.assertEqual("consistent" if accepted else "stop", host["result"], host)
                if accepted:
                    child.assert_called_once()
                else:
                    self.assertIn("human decision", json.loads(installed.stdout)["reason"])
                    self.assertIn("decision source", host["reason"])
                    child.assert_not_called()

    def test_host_invalidates_child_on_final_read(self):
        for path, value in (
            ("0", None), ("0.caller.session", "other"), ("0.caller.run", 11),
            ("0.caller.attempt", 2), ("0.caller.job", 21), ("0.task_id", "replay"),
            ("1.complete", False), ("1.sessions", []), ("1.jobs.total_count", 2),
            ("1.jobs.jobs.0.runner_id", 31), ("1.jobs.jobs.0.run_attempt", 2),
            ("1.run.run_attempt", 2), ("1.run.head_sha", "0" * 40), ("1.run.status", "completed"),
            ("1.runs.workflow_runs.0.status", "completed"), ("1.pr.head.sha", "0" * 40),
            ("1.pr.base.sha", "1" * 40), ("1.pr.labels", [{"name": "sdd:review-triage"}]),
            ("1.takeovers", [42]), ("1.holds", ["human"]), ("1.approval.updated_at", "edited"),
            ("1.approval.user.type", "Bot"), ("1.approval.body", "@copilot continue"),
            ("1.access.permission", "read"), ("1.approval.html_url", DECISION + "1"),
            ("2.approval.round", 2), ("2.approval.transition", "0" * 40),
            ("2.action.validation.0.result", "failure"), ("2.policy.refusals", ["stop"]),
        ):
            with self.subTest(path=path):
                last = list(self.host_reads())
                target = last
                *keys, field = path.split(".")
                for key in keys:
                    target = target[int(key) if isinstance(target, list) else key]
                target[int(field) if isinstance(target, list) else field] = value
                result, host = self.host_resume(self.host_reads(), last)
                self.assertEqual(2, host.assignment.call_count)
                self.assert_inspection(result)

    def test_host_rejects_stable_but_unrelated_evidence(self):
        for case in ("competing", "edited", "wrong job", "wrong approval", "other caller", "runner"):
            with self.subTest(case=case):
                first = self.host_reads()
                assignment, github, projection, _ = first
                if case == "competing":
                    runs = github["runs"]
                    runs["total_count"] += 1
                    runs["workflow_runs"].append(dict(github["run"], id=9, status="queued"))
                elif case == "edited":
                    github["approval"]["updated_at"] = "2026-12-21T00:00:01Z"
                elif case == "wrong job":
                    github["jobs"]["jobs"][0]["id"] = 21
                elif case == "wrong approval":
                    projection["approval"]["transition"] = projection["action"]["local"]
                elif case == "other caller":
                    assignment["caller"]["session"] = "replayed"
                else:
                    github["jobs"]["jobs"][0]["runner_id"] = 31
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)

    def test_host_accepts_only_the_presented_named_approval(self):
        # Positive controls: the plain approval and the presented P42a Q5 option, with or without a model.
        for body in ("@copilot approve", "@copilot P42a Q5: A", "@copilot+claude-opus-5.5:high P42a Q5: A",
                     " @copilot+gpt-5 approve\n"):
            with self.subTest(body=body):
                first = self.host_reads()
                first[1]["approval"]["body"] = body
                result, _ = self.host_resume(first, deepcopy(first))
                self.assertEqual("consistent", result["result"], result)
        # A stale or other presentation, another question or option, extra text, or an edited named reply.
        for body in ("@copilot P42 Q5: A", "@copilot P41a Q5: A", "@copilot P42a Q4: A", "@copilot P42a Q5: B",
                     "@copilot P42a Q5: A please", "@copilot P42a Q5: A, Q6: yes", "@copilot+ P42a Q5: A",
                     "@someone P42a Q5: A", "@copilotapprove", "P42a Q5: A", "edited"):
            with self.subTest(body=body):
                first = self.host_reads()
                if body == "edited":
                    first[1]["approval"].update(body="@copilot P42a Q5: A", updated_at="2026-12-21T00:00:01Z")
                else:
                    first[1]["approval"]["body"] = body
                result, _ = self.host_resume(first, deepcopy(first))
                self.assert_inspection(result)
                self.assertEqual("Verify the original unedited human approval and current write access",
                                 result["reason"])
        # The named reply binds only one published approval question and its approve option.
        front = "---\ngate: analyze\nstatus: open\npresentation_id: P42a\nrevision: abc\n---\n"
        reply = "@copilot+claude-opus-5.5:high P42a Q5: A"
        self.assertTrue(ordinary_host.approval_reply(reply, front + PRESENTED))
        for prompt in (front.replace("presentation_id: P42a\n", "") + PRESENTED,
                       front.replace("P42a", "P42b") + PRESENTED,
                       front + PRESENTED + "## Q6: Implementation approval\n",
                       front + PRESENTED.replace("Implementation approval", "Scope"),
                       front + PRESENTED.replace("| A | Approve", "| A | Reject")):
            with self.subTest(prompt=prompt):
                self.assertFalse(ordinary_host.approval_reply(reply, prompt))
                self.assertTrue(ordinary_host.approval_reply("@copilot approve", prompt))

    def test_host_checks_child_response_and_local_drift(self):
        good = self.resume(self.evidence)
        for change in (dict(task="T001"), dict(scope=[]), dict(event="save"), dict(head="a" * 40),
                       dict(base="0" * 40), dict(result="stop")):
            with self.subTest(change=change):
                bad = subprocess.CompletedProcess([], 0, json.dumps(dict(json.loads(good.stdout), **change)))
                with patch.object(ordinary_host, "installed_resume", return_value=bad):
                    result, _ = self.host_resume(self.host_reads(), self.host_reads())
                self.assert_inspection(result)
        (self.feature / "plan.md").write_text("unapproved\n")
        with patch.object(ordinary_host, "installed_resume", return_value=good):
            result, _ = self.host_resume(self.host_reads(), self.host_reads())
        self.assert_inspection(result)
