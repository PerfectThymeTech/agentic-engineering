"""Deterministic queue accounting, not a prediction of GitHub runner availability.

The baseline is sdd-triage-sweep.yml at c698dfee. Each burst starts with a
running check. The other events arrive while it is publishing, and all their
lookups finish before its lock is released. Separate bursts do not overlap.
"""

import os
import json
import re
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
from unittest.mock import patch

from tooling.tests import test_continuation_wait as handoff_tests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import triage_sweep  # noqa: E402
import spec_findings as reviews  # noqa: E402


WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/sdd-triage-sweep.yml"
SPEC_REVIEW_WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/sdd-spec-review.md"
QUEUE_BRANCH = "gh-readonly-queue/main/pr-14-abcdef"


@dataclass(frozen=True)
class Event:
    second: int
    source: str
    targets: tuple[int, ...] = ()
    head: str = ""
    changes: tuple[tuple[int, str], ...] = ()
    wait: int = 0


@dataclass
class Counts:
    runs: int = 0
    sweep_runs: int = 0
    resolve: int = 0
    sweep: int = 0
    redundant: int = 0
    triages: int = 0
    waits: Counter = field(default_factory=Counter)
    effects: list = field(default_factory=list)

    @property
    def jobs(self):
        """Runner allocations for the sweep family, excluding upstream and downstream workflows."""
        return self.resolve + self.sweep + self.waits["review_jobs"] + self.waits["shutdown_jobs"]

    @property
    def held(self):
        return sum(value for key, value in self.waits.items() if key.endswith("_seconds"))


HEAD = "a" * 40
SHARED = (14, 15)
BURSTS = (
    (Event(0, "gates", SHARED, HEAD),
     Event(1, "ci", SHARED, HEAD),
     Event(2, "check", SHARED, HEAD, ((14, "decision A"),)),
     Event(3, "check", SHARED, HEAD),
     Event(4, "check", SHARED, HEAD, ((15, "decision B"),)),
     Event(5, "check", SHARED, HEAD),
     Event(6, "check", SHARED, HEAD)),
    (Event(0, "comment", (14,)),
     Event(1, "comment", (14,), changes=((14, "new review"),)),
     Event(2, "comment", (14,)),
     Event(3, "comment", (14,))),
    (Event(0, "check", (), "b" * 40), Event(1, "check", (), "b" * 40),
     Event(2, "check", (), "b" * 40), Event(3, "check", (), "b" * 40)),
    (Event(0, "gates", (16,), "c" * 40, ((16, "notice"),)),
     Event(1, "ci", (17,), "d" * 40, ((17, "new head"),))),
    (Event(0, "queue", (), "e" * 40),),
    (Event(0, "closed", (18,)),),
    (Event(0, "actions-check", (), HEAD),),
    (Event(0, "issue"),),
    (Event(0, "manual", (14,)),),
    (Event(0, "schedule", (14, 15, 16, 17)),),
    # Missing request recovered after the review was submitted but before
    # this run was created. The old creation-time floor forces a full wait.
    (Event(0, "review", (19,), changes=((19, "early review"),), wait=600),),
    (Event(0, "review", (20,), changes=((20, "delayed review"),), wait=80),),
)
EXPECTED = [(14, "decision A"), (15, "decision B"), (14, "new review"),
            (16, "notice"), (17, "new head"), (19, "early review"), (20, "delayed review"),
            (21, "relay 3"), (22, "relay 8")]


def baseline(events):
    """All admitted events resolve; only the last pending writer per PR survives."""
    return [event for event in events if event.source not in ("actions-check", "issue")]


def activity_key(context):
    """Exercise the workflow's ordered guard clauses, without executing YAML as code."""
    block = WORKFLOW.read_text(encoding="utf-8").split("\nconcurrency:\n", 1)[1].split("\njobs:", 1)[0]
    expression = " ".join(block.split("${{", 1)[1].split("}}", 1)[0].split())

    def matches(guard):
        prefix = re.fullmatch(r"!startsWith\(([\w.]+), '([^']+)'\)", guard)
        if prefix:
            return not context.get(prefix[1], "").startswith(prefix[2])
        name, operator, *value = guard.split() if " " in guard else (guard, "")
        actual = context.get(name, "")
        if not operator:
            return bool(actual)
        if operator not in ("==", "!=") or len(value) != 1:
            raise ValueError(f"Unsupported guard: {guard}")
        return (actual == value[0].strip("'")) == (operator == "==")

    for clause in expression.split(" || "):
        *guards, key = clause.split(" && ")
        if all(matches(guard) for guard in guards):
            if key == "'schedule'":
                return "schedule"
            match = re.fullmatch(r"format\('(\w+)-\{0\}', ([\w.]+)\)", key)
            if not match:
                raise ValueError(f"Unsupported key: {key}")
            return match[1], context[match[2]]
    raise ValueError("Missing isolated fallback")


def subscribed(event):
    if event.source not in ("ci", "gates", "queue", "triage"):
        return True
    source = {"ci": "CI", "gates": "SDD gates", "queue": "CI", "triage": "SDD review triage"}[event.source]
    triggers = WORKFLOW.read_text(encoding="utf-8").split("\n  workflow_run:\n")[1].split("\n  check_run:")[0]
    workflows = re.search(r"workflows: \[(.+)\]", triggers)[1].split(", ")
    ignored = re.findall(r'^      - "(.+)"$', triggers.partition("    branches-ignore:")[2], re.M)
    branch = QUEUE_BRANCH if event.source == "queue" else "feature/topic"
    return source in workflows and not any(fnmatchcase(branch, glob) for glob in ignored)


def grouped(events, *, filter_jobs=False):
    active, pending = [], {}
    for event in baseline(events):
        ctx = {"vars.AGENTIC_WORKFLOWS": "on", "github.run_id": event.second}
        if event.source in ("ci", "gates", "queue", "triage"):
            ctx.update({"github.event_name": "workflow_run", "github.event.workflow_run.head_sha": event.head,
                        "github.event.workflow_run.event": "merge_group" if event.source == "queue" else "pull_request"})
        elif event.source == "check":
            ctx.update({"github.event_name": "check_run", "github.event.check_run.app.slug": "other",
                        "github.event.check_run.head_sha": event.head})
        elif event.source in ("comment", "closed"):
            ctx.update({"github.event_name": "issue_comment", "github.event.issue.pull_request": True,
                        "github.event.issue.number": event.targets[0], "github.event.comment.user.type": "User",
                        "github.event.issue.state": "closed" if event.source == "closed" else "open"})
        else:
            ctx["github.event_name"] = "schedule" if event.source == "schedule" else "workflow_dispatch"
        key = activity_key(ctx)
        if filter_jobs and key == ("run", event.second) and ctx["github.event_name"] != "workflow_dispatch":
            continue
        if key not in pending:
            active.append(event)
            pending[key] = None
        else:
            pending[key] = event
    return active + [event for event in pending.values() if event]


def review_wait(event):
    clock = [0]
    bot = {"login": "Copilot"}
    requested = "2026-12-05T10:00:00Z"
    request = {"event": "review_requested", "created_at": requested, "requested_reviewer": bot}
    early = event.changes[0][1] == "early review"
    review = {"event": "reviewed", "user": bot,
              "submitted_at": "2026-12-05T10:01:00Z" if early else "2026-12-05T10:03:20Z"}

    def timeline(remaining):
        return [request, review] if early or clock[0] >= 80 else [request]

    with patch.object(triage_sweep.time, "monotonic", side_effect=lambda: clock[0]):
        landed = triage_sweep.wait_for_review(
            timeline, lambda s: clock.__setitem__(0, clock[0] + s), not_before="2026-12-05T10:02:00Z",
            requested_at=requested if early else "",
            load_pr=lambda remaining: {"state": "open", "draft": False, "requested_reviewers": [] if early else [bot]})
    if not landed:
        raise AssertionError(f"Missed review: {event}")
    return clock[0]


def publication(change, already_visible):
    """Re-read synthetic evidence through the real decision and dispatch visibility checks."""
    number, name = change
    at = "2026-12-05T10:03:20Z"
    repo = {"full_name": "example/repo"}
    owner = {"login": "owner", "type": "User"}
    pr = {"number": number, "head": {"repo": repo}, "base": {"repo": repo}, "user": owner}
    thread = {"comments": [{"author": {"login": "Copilot", "__typename": "Bot"}}]}
    timeline = []
    runs = []
    if name.startswith("decision"):
        thread["comments"].append({"author": {"login": "owner", "__typename": "User"},
                                   "body": "triage: apply", "createdAt": at})
    else:
        timeline.append({"event": "reviewed", "submitted_at": at, "user": {"login": "Copilot"}})
    listed = {"id": number, "created_at": at, "display_title": f"SDD review triage: PR #{number}", "status": "queued"}
    if already_visible:
        if name == "notice":
            timeline.append({"event": "commented", "created_at": at, "body": triage_sweep.ask_comment(1)})
        else:
            runs.append(listed)
    action, _, _ = triage_sweep.plan(pr, timeline, lambda: [thread], lambda: runs,
                                     lambda login: name != "notice" and login == "owner")
    if action != "dispatch":
        return action, 0
    clock = [0]
    with patch.object(triage_sweep.time, "monotonic", side_effect=lambda: clock[0]):
        visible = triage_sweep.wait_until_dispatched(
            lambda: [listed] if clock[0] >= 5 else [], number, at, set(), lambda s: clock.__setitem__(0, clock[0] + s))
    if not visible:
        raise AssertionError(f"Dispatch did not become visible for PR #{number}")
    return action, clock[0]


def shutdown(first, last, used):
    """Start the actual waiter at the first observation; the second arrives during its first sleep."""
    case = handoff_tests.HandoffTest()
    case.setUp()
    try:
        case.comments = [
            dict(case.comment(f"<!-- sdd-auto-continue:relay after={i} approval=1 session={i} tasks=0 passes=0 -->"),
                 created_at="2026-12-15T10:50:00Z") for i in range(1, used + 1)]
        case.seconds = first
        case.assertEqual(triage_sweep.main(), 0)

        def advance(seconds):
            end = case.seconds + seconds
            if case.seconds < last <= end:
                case.seconds = last
                with patch.dict(os.environ, {"HANDOFF": "", "GITHUB_RUN_ID": "91"}):
                    case.assertEqual(triage_sweep.main(), 0)
            case.seconds = end

        with patch.object(triage_sweep.time, "sleep", side_effect=advance):
            case.assertEqual(case.wait(), 0)
        case.assertEqual((len(case.waits), len(case.rechecks), len(case.posts)), (1, 1, 0))
        case.assertTrue(0 <= case.seconds <= 60)
        case.recheck()
        case.assertEqual(len(case.posts), 1)
        marker = re.search(r"after=88 approval=1 session=(\d+) ", case.posts[0][-1])
        case.assertIsNotNone(marker)
        return case.seconds, int(marker[1])
    finally:
        case.doCleanups()


def replay(admit=baseline, *, replace_pending=True, trigger=lambda event: True, direct=False, helpers=False):
    counts = Counts()
    direct_events = set()
    if direct:
        routes = WORKFLOW.read_text(encoding="utf-8").split("needs.resolve.result == 'skipped' && (")[1]
        direct_events = set(re.findall(r"github.event_name == '(\w+)'", routes.split("    runs-on:")[0]))
    event_names = {"comment": "issue_comment", "manual": "workflow_dispatch", "review": "pull_request"}
    latest = {}
    for burst in BURSTS:
        # Upstream harness workflows exist even if their completion is ignored.
        counts.runs += sum(e.source in ("gates", "ci", "queue") for e in burst)
        created = [event for event in burst if trigger(event)]
        counts.runs += len(created)
        counts.sweep_runs += len(created)
        admitted = admit(created)
        counts.resolve += sum(event_names.get(e.source) not in direct_events for e in admitted)
        writers = defaultdict(list)
        seen = {}
        for event in admitted:
            if event.source == "review":
                counts.waits["review_jobs"] += 1
                counts.waits["review_seconds"] += review_wait(event) if helpers else event.wait
            # A repeated observation of unchanged state is redundant; the
            # first negative probe and activity carrying new work are not.
            key = event.head or event.targets
            if key in seen and not any(e.changes and seen[key] < e.second <= event.second for e in burst):
                counts.redundant += 1
            seen[key] = event.second
            for pr in event.targets:
                writers[pr].append(event)
        for pr, jobs in writers.items():
            if replace_pending and len(jobs) > 2:
                jobs = [jobs[0], jobs[-1]]
            counts.sweep += len(jobs)
            # The live state comes from the original stream, not just the
            # events whose jobs survived. A second read sees the entire burst.
            for i, job in enumerate(jobs):
                for event in burst:
                    if not i and event.second > job.second:
                        continue
                    for change in event.changes:
                        if change[0] == pr:
                            latest[pr] = change
                if pr not in latest:
                    continue
                change = latest[pr]
                if helpers:
                    action, held = publication(change, change in counts.effects)
                    if action == "skip":
                        continue
                    if action != ("ask" if change[1] == "notice" else "dispatch"):
                        raise AssertionError(f"Unexpected action for {change}: {action}")
                elif change in counts.effects:
                    continue
                else:
                    held = 5
                counts.effects.append(change)
                if change[1] != "notice":
                    counts.triages += 1
                    counts.runs += 1
                    counts.waits["visibility_seconds"] += held

    # The two shutdown timelines exercised end-to-end in test_continuation_wait.
    # The first observation schedules a waiter; the second finds it listed.
    for pr, first, last, used in ((21, -146, -117, 2), (22, -36, -20, 7)):
        counts.runs += 2  # upstream harness checks
        counts.waits["shutdown_jobs"] += 1
        counts.runs += 1  # separate waiter
        if helpers:
            now, relay = shutdown(first, last, used)
        else:
            now, relay = first, used + 1
            while now < 0:
                now += 30
        counts.waits["shutdown_seconds"] += now - first
        for second in (first, last, now):
            counts.runs += 1
            counts.sweep_runs += 1
            if "workflow_dispatch" not in direct_events or second < 0:  # only the final recheck carries a PR
                counts.resolve += 1
            counts.sweep += 1
            if second >= 0:
                counts.effects.append((pr, f"relay {relay}"))
    return counts


class RequiredRunTest(unittest.TestCase):
    def setUp(self):
        self.target = dict(repository_id=42, pr=14, branch="feature", head="a" * 40)
        self.run = dict(id=70, run_attempt=1, run_number=12, event="pull_request", head_sha="a" * 40,
                        workflow_id=45, path=".github/workflows/sdd-gates.yml", repository={"id": 42},
                        head_branch="feature", pull_requests=[{"number": 14}], status="completed",
                        conclusion="success", updated_at="2026-01-01T00:00:00Z")
        self.request = reviews.new_request(self.target, None, "b" * 40, "writer", 0, {})

    def select(self, *runs, target=None):
        return reviews.required_run(target or self.target, list(runs), 45)

    def test_only_current_associated_required_run_can_be_refreshed(self):
        other = dict(self.run, id=71, run_number=13, pull_requests=[{"number": 15}], conclusion="failure")
        failed = dict(self.run, id=69, run_number=11, conclusion="failure")
        self.assertEqual(self.select(other, failed, self.run), self.run)
        with self.assertRaises(reviews.InvalidReview):
            self.select(dict(other, conclusion="success"), failed, self.run)
        for bad in (other, dict(self.run, event="workflow_dispatch"), dict(self.run, pull_requests=[]),
                    dict(self.run, head_sha="c"*40), dict(self.run, workflow_id=77)):
            with self.subTest(run=bad), self.assertRaises(reviews.InvalidReview):
                self.select(bad)
        for status in ("queued", "in_progress", "waiting"):
            self.assertIsNone(self.select(dict(self.run, status=status), failed))
        with self.assertRaises(reviews.InvalidReview):
            self.select(failed, dict(self.run, id=68, run_number=10, updated_at="2026-01-02T00:00:00Z"))

    def test_queue_uses_its_own_ref_sha_and_attempt(self):
        target = dict(self.target, queue_ref=QUEUE_BRANCH, queue_sha="f" * 40)
        queue = dict(self.run, event="merge_group", head_sha=target["queue_sha"], head_branch=QUEUE_BRANCH,
                     pull_requests=[], conclusion="failure", run_attempt=2)
        self.assertEqual(self.select(queue, target=target), queue)
        with self.assertRaises(reviews.InvalidReview):
            self.select(dict(queue, head_branch=QUEUE_BRANCH+"0"), target=target)
        stamp = reviews.evaluation(target, self.request, 70, 2, {"complete": False})
        self.assertTrue(reviews.pending_failure(queue, stamp, target, self.request))
        for fields in (dict(run_attempt=1), dict(run_id=71), dict(target=self.target),
                       dict(request_id="old"), dict(pending=False)):
            self.assertFalse(reviews.pending_failure(queue, dict(stamp, **fields), target, self.request))
        for fields in (dict(status="queued"), dict(conclusion="success"), dict(conclusion="cancelled")):
            self.assertFalse(reviews.pending_failure(dict(queue, **fields), stamp, target, self.request))

    def test_single_automatic_reservation_and_deliberate_retry(self):
        def reserve(previous, target=self.target, retry=0):
            return reviews.new_request(target, previous, "b"*40, "writer", retry, {})
        self.assertIsNone(reserve(self.request))
        retry = reserve(self.request, retry=9)
        self.assertNotEqual(retry["request_id"], self.request["request_id"])
        self.assertIsNone(reserve(retry, retry=9))
        self.assertIsNone(reserve(retry, retry=8))
        moved = reserve(retry, dict(self.target, head="d"*40))
        self.assertNotEqual(moved["request_id"], retry["request_id"])
        self.assertIsNone(reserve(moved))
        with self.assertRaises(reviews.InvalidReview):
            reserve(moved, dict(self.target, pr=15))

    def test_refresh_is_bounded_and_dispatch_response_loss_is_not_retried(self):
        saved, calls = [], []
        save = lambda request: saved.append(json.loads(json.dumps(request)))
        def lost(args):
            calls.append(args)
            raise subprocess.TimeoutExpired("gh", 30)
        with patch.object(triage_sweep, "run_gh") as run:
            for _ in range(3):
                triage_sweep.refresh_review_gate("octo/repo", self.request, self.run, "digest", save)
            run.assert_called_once_with(["run", "rerun", "70", "--repo", "octo/repo"], False)
        with self.assertRaises(subprocess.TimeoutExpired):
            triage_sweep.dispatch_reserved("octo/repo", "main", self.request, save, lost)
        self.assertEqual(saved[-1]["state"], "sending")
        triage_sweep.dispatch_reserved("octo/repo", "main", saved[-1], save, lost)
        self.assertEqual(len(calls), 1)
        self.assertIn("inputs[review_head]=" + self.target["head"], calls[0])
        self.assertIn("writer", " ".join(calls[0]))

    def test_permission_denied_does_not_fall_back_to_a_dispatch(self):
        with patch.object(triage_sweep, "run_gh", side_effect=subprocess.CalledProcessError(1, "gh")) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                triage_sweep.refresh_review_gate("octo/repo", self.request, self.run, "digest", lambda r: None)
            self.assertEqual(run.call_count, 1)

    def test_dispatch_binds_only_the_returned_run_and_initial_attempt(self):
        triage_sweep.dispatch_reserved("octo/repo", "main", self.request, lambda r: None,
                                       lambda args: '{"workflow_run_id": 79}')
        self.assertTrue(reviews.reserved_attempt(self.request, 79, 1))
        self.assertFalse(reviews.reserved_attempt(self.request, 79, 2))
        self.assertFalse(reviews.reserved_attempt(self.request, 80, 1))

    def test_failure_elsewhere_is_not_pending_gate_evidence(self):
        run = dict(self.run, conclusion="failure")
        job = dict(run, run_id=70, name="SDD gates", check_run_url="https://api.github.com/repos/o/r/check-runs/77",
                   steps=[dict(name="Evaluate gates", conclusion="success"),
                          dict(name="Record gate evaluation", conclusion="success"),
                          dict(name="Confirm the review is still current", conclusion="skipped")])
        with patch.object(reviews, "entries", return_value=[job]):
            self.assertEqual(reviews.check_evaluation(run), {})
        with patch.object(reviews, "entries", side_effect=lambda path, key: [job] if key == "jobs" else
                          [{"name": "sdd-evaluation-70-1"}]), \
                patch.object(reviews, "artifact", return_value={"pending": True}):
            with self.assertRaises(reviews.InvalidReview):
                reviews.check_evaluation(run)
            job["steps"][0]["conclusion"] = "failure"
            self.assertTrue(reviews.check_evaluation(run)["pending"])

    def test_failed_final_confirmation_never_accepts_the_uploaded_stamp(self):
        run = dict(self.run, conclusion="failure")
        job = dict(run, run_id=70, name="SDD gates", check_run_url="https://api.github.com/repos/o/r/check-runs/77",
                   steps=[dict(name="Evaluate gates", conclusion="success"),
                          dict(name="Record gate evaluation", conclusion="success"),
                          dict(name="Confirm the review is still current", conclusion="failure")])
        stamp = {"pending": False, "request_id": "r"}
        with patch.object(reviews, "entries", side_effect=lambda path, key: [job] if key == "jobs" else
                          [{"name": "sdd-evaluation-70-1"}]), \
                patch.object(reviews, "artifact", return_value=stamp):
            self.assertEqual(reviews.check_evaluation(run), {})
            job["steps"].pop()
            self.assertEqual(reviews.check_evaluation(run), {})
            job["steps"].append(dict(name="Confirm the review is still current", conclusion="success"))
            job["conclusion"] = "success"
            self.assertEqual(reviews.check_evaluation(dict(run, conclusion="success")), stamp)


class CoordinatorTest(unittest.TestCase):
    def setUp(self):
        self.pr = dict(number=14, state="open", draft=False, labels=[], changed_files=1,
                       user={"type": "User", "login": "writer"}, assignees=[],
                       base=dict(ref="main", repo={"id": 42}), head=dict(repo={"id": 42}, ref="topic", sha="a"*40))
        self.request = None
        self.calls, self.reruns = [], []
        self.queue = None
        self.runs = {}
        self.competing = []
        self.stamps = {}
        self.snapshot = {"complete": False, "same_repo": True}
        self.clock = 0
        self.after_sleep = None
        self.revision = "b"*40
        self.checkout = self.revision
        self.env = patch.dict(os.environ, GITHUB_REPOSITORY="octo/repo", GITHUB_REPOSITORY_ID="42",
                              AGENTIC_WORKFLOWS="on", SDD_SPEC_FINDINGS="on", DEFAULT_BRANCH="main")
        self.env.start()
        self.addCleanup(self.env.stop)
        self.new_run(self.pr["head"]["sha"], 70)

    def new_run(self, sha, run_id):
        self.runs[sha] = dict(id=run_id, run_attempt=1, run_number=run_id, status="completed", conclusion="success",
                              event="merge_group" if self.queue else "pull_request", repository={"id": 42},
                              path=".github/workflows/sdd-gates.yml", workflow_id=45, head_sha=sha,
                              head_branch=self.queue["queue_ref"] if self.queue else "topic",
                              pull_requests=[{"number": 14}], updated_at="2026-01-01T00:00:00Z")

    def observe_failure(self):
        for run in self.runs.values():
            run.update(status="completed", run_attempt=run["run_attempt"]+1, conclusion="failure")
            target = self.queue if run["event"] == "merge_group" else self.request["target"]
            self.stamps[run["id"]] = reviews.evaluation(target, self.request, run["id"], run["run_attempt"],
                                                        self.snapshot)

    def api(self, path):
        if path == "pulls/14":
            return deepcopy(self.pr)
        if path == "actions/workflows/sdd-gates.yml":
            return {"id": 45}
        if path.startswith("contents/.github/workflows/sdd-gates.yml?ref="):
            return {"type": "file", "sha": "e"*40}
        if path == "git/ref/heads/main":
            return {"object": {"sha": self.revision}}
        if path == "actions/runs/91":
            return {"status": "completed", "conclusion": "success", "id": 91, "run_attempt": 1}
        self.fail(path)

    def entries(self, path, key=""):
        if path == "pulls/14/files":
            return [{"filename": "specs/014-feature/spec.md"}]
        if path.startswith("actions/workflows/sdd-gates.yml/runs?head_sha="):
            sha = path.split("=")[1]
            return [run for run in [*self.runs.values(), *self.competing] if run["head_sha"] == sha]
        self.fail(path)

    def tick(self, timeline=(), authorized=True, lose_write=False):
        def save(number, comment, request):
            if not lose_write:
                self.request = deepcopy(request)
            return 123

        def advance(seconds):
            self.clock += seconds
            if self.after_sleep:
                self.after_sleep()
                self.after_sleep = None

        def send(args, **kwargs):
            self.calls.append(args)
            return '{"workflow_run_id":91}'

        with patch.object(reviews, "api", self.api), patch.object(reviews, "entries", self.entries), \
                patch.object(subprocess, "check_output", return_value=self.checkout), \
                patch.object(reviews, "active_queue", side_effect=lambda *args: self.queue), \
                patch.object(reviews, "scheduling_record", side_effect=lambda n, **kw: (123, deepcopy(self.request))), \
                patch.object(reviews, "check_evaluation", side_effect=lambda run: self.stamps.get(run["id"], {})), \
                patch.object(triage_sweep, "save_reservation", save), patch.object(triage_sweep, "gh_text", send), \
                patch.object(triage_sweep, "fetch_timeline", return_value=list(timeline)), \
                patch.object(triage_sweep, "live_review_snapshot", return_value=self.snapshot), \
                patch.object(triage_sweep, "run_gh", side_effect=lambda args, dry: self.reruns.append(args[2])), \
                patch.object(triage_sweep.time, "monotonic", side_effect=lambda: self.clock), \
                patch.object(triage_sweep.time, "sleep", side_effect=advance):
            return triage_sweep.coordinate_review("octo/repo", 14, lambda actor: authorized)

    def add_queue(self):
        self.queue = dict(reviews.live_target(self.pr, 42), queue_sha="f"*40, queue_ref=QUEUE_BRANCH, queue_entry="1")
        self.new_run("f"*40, 71)

    def lose_queue_and_fail_pr(self):
        del self.runs[self.queue["queue_sha"]]
        self.queue = None
        self.observe_failure()

    def test_replacement_cannot_forget_queue_between_sweeps(self):
        self.after_sleep = self.observe_failure
        self.tick()
        self.assertEqual(len(self.calls), 1)
        self.add_queue()
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        event = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        self.tick([event])
        reserved = deepcopy(self.request)
        self.lose_queue_and_fail_pr()
        result = self.tick([event])
        self.assertEqual(len(self.calls), 1)
        self.assertIn("queue rebuild", result)
        self.assertEqual(self.request, reserved)

    def test_queue_loss_during_polling_requires_reconciliation(self):
        self.add_queue()
        self.after_sleep = self.lose_queue_and_fail_pr
        self.assertIn("queue rebuild", self.tick())
        self.assertFalse(self.calls)

    def test_stale_checkout_or_default_revision_change_stops_dispatch(self):
        self.add_queue()
        self.checkout = "d"*40
        self.assertIn("default branch", self.tick())
        self.assertIsNone(self.request)
        self.checkout = self.revision
        self.tick()
        self.observe_failure()

        def advance(checks, revision):
            self.revision = "c"*40
            return True

        with patch.object(triage_sweep, "trusted_gate_definitions", advance):
            self.assertIn("default branch", self.tick())
        self.assertFalse(self.calls)

    def test_queue_rebuilt_at_final_admission_stops_dispatch(self):
        self.add_queue()
        self.tick()
        self.observe_failure()

        def rebuild(checks, revision):
            self.assertEqual(len(checks), 2)
            self.queue = dict(self.queue, queue_entry="replacement")
            return True

        with patch.object(triage_sweep, "trusted_gate_definitions", rebuild):
            self.assertIn("queue rebuild", self.tick())
        self.assertFalse(self.calls)

    def test_changed_queue_identity_cannot_authorize_the_original_request(self):
        self.add_queue()
        self.tick()
        reserved = deepcopy(self.request)
        for change in (dict(queue_entry="2"), dict(queue_ref=QUEUE_BRANCH+"0"), dict(queue_sha="e"*40)):
            with self.subTest(change=change), patch.dict(self.queue, change), patch.dict(self.runs):
                self.new_run(self.queue["queue_sha"], 71)
                self.observe_failure()
                self.assertIn("queue rebuild", self.tick())
                self.assertEqual(self.request, reserved)
                self.assertFalse(self.calls)

    def test_pr_only_reservation_rejects_new_queue_or_missing_target_record(self):
        self.tick()
        self.add_queue()
        self.observe_failure()
        self.assertIn("queue rebuild", self.tick())
        self.lose_queue_and_fail_pr()
        self.request.pop("check_targets", None)
        self.assertIn("fresh PR event", self.tick())
        self.assertFalse(self.calls)

    def test_missing_stale_or_competing_queue_results_prevent_dispatch(self):
        self.add_queue()
        self.tick()
        self.observe_failure()
        queue = self.runs.pop("f"*40)
        self.assertIn("fresh PR event", self.tick())
        self.runs["f"*40] = queue
        for change in (dict(run_attempt=3), dict(status="queued"), dict(conclusion="cancelled")):
            with self.subTest(change=change), patch.dict(queue, change):
                self.assertIn("fresh PR event", self.tick())
        for change in (dict(run_number=71), dict(run_number=69, conclusion="success"),
                       dict(run_number=69, conclusion="success", head_branch="other")):
            self.competing = [dict(queue, id=72, **change)]
            self.assertIn("fresh PR event", self.tick())
        self.assertFalse(self.calls)
        self.competing.clear()
        self.tick()
        self.assertEqual(len(self.calls), 1)

    def test_requires_new_failures_on_both_targets_and_refreshes_after_silent_publication(self):
        self.add_queue()
        self.tick()
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.assertEqual(self.calls, [])
        self.observe_failure()
        self.stamps[71]["request_id"] = "stale"
        self.tick()
        self.assertFalse(self.calls)
        self.stamps[71]["request_id"] = self.request["request_id"]
        self.stamps[71]["digest"] = reviews.digest({"stale": True})
        self.tick()
        self.assertFalse(self.calls)
        self.stamps[71]["digest"] = reviews.digest(self.snapshot)
        self.tick()
        self.assertEqual(len(self.calls), 1)
        self.snapshot = {"complete": True, "review": {"id": 81}}
        self.tick()
        self.tick()
        self.assertCountEqual(self.reruns, ["70", "71", "70", "71"])
        self.assertEqual(len(self.calls), 1)
        self.assertLessEqual(self.clock, 5 * 60)

    def test_newer_head_supersedes_waiting_request_and_duplicate_bot_event(self):
        self.tick()
        self.observe_failure()
        self.pr["head"]["sha"] = "c"*40
        self.new_run("c"*40, 72)
        self.tick()
        self.assertFalse(self.calls)
        self.observe_failure()
        self.tick()
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        self.tick([{"event": "labeled", "id": 9, "label": self.pr["labels"][0],
                    "actor": {"login": "github-actions[bot]", "type": "Bot"}}])
        self.assertEqual(len(self.calls), 1)
        self.assertIn("inputs[review_head]=" + "c"*40, self.calls[0])

    def test_missing_checks_and_authority_report_recovery(self):
        self.assertIn("write", self.tick(authorized=False))
        self.runs.clear()
        self.assertIn("fresh PR event", self.tick())
        self.assertFalse(self.calls or self.reruns)

    def finding_snapshot(self):
        from tooling.tests.test_spec_findings import CHANGE, review_snapshot

        source = review_snapshot(81, [CHANGE])
        target = reviews.live_target(self.pr, 42)
        source["target"] = source["receipt"]["target"] = target
        source["attempt"]["checkout"] = source["review"]["commit_id"] = target["head"]
        source["review"]["html_url"] = "https://github.com/octo/repo/pull/14#pullrequestreview-81"
        source["request_id"] = source["attempt"]["request_id"] = source["receipt"]["request_id"] = "c" * 32
        return source

    def test_persist_current_record_before_refreshing_pr_and_queue(self):
        self.add_queue()
        self.snapshot = self.finding_snapshot()
        target = self.snapshot["target"]
        self.request = dict(target=target, request_id=self.snapshot["request_id"], state="dispatched",
                            run_id=91, run_attempt=1, retry=0, heads=[target["head"]], open={}, refresh={})
        with patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com"):
            self.assertIn("Unconfirmed reservation", self.tick(lose_write=True))
            self.assertNotIn("outstanding_record", self.request)
            self.assertFalse(self.reruns)
            self.tick()
        self.assertEqual(self.request["outstanding_record"]["coverage"], reviews.publication_coverage(self.snapshot))
        self.assertIn("R81F1", self.request["open"])
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.assertFalse(self.calls)

    def test_invalid_record_restores_verified_history_before_replacement(self):
        from tooling.tests.test_spec_findings import CHANGE

        self.snapshot = self.finding_snapshot()
        target = self.snapshot["target"]
        self.request = dict(target=target, request_id="c"*32, revision=self.revision, actor="writer",
                            state="dispatched", run_id=91, run_attempt=1, retry=0, heads=[target["head"]],
                            open={"R81F1": reviews.change_digest(CHANGE)}, refresh={},
                            outstanding_record={"complete": False})
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        event = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        self.after_sleep = self.observe_failure
        with patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com"):
            self.tick([event])
        self.assertIn("R81F1", self.request["open"])
        self.assertEqual(self.request["outstanding_record"]["complete"], True)
        self.assertEqual(len(self.calls), 1)

    def test_invalid_record_without_complete_history_stays_blocked(self):
        target = reviews.live_target(self.pr, 42)
        self.request = dict(target=target, request_id="c"*32, revision=self.revision, actor="writer",
                            state="dispatched", run_id=91, run_attempt=1, retry=0, heads=[target["head"]],
                            open={"R81F1": "d"*64}, refresh={}, outstanding_record={"complete": False})
        original = deepcopy(self.request)
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        event = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        self.assertIn("recovery", self.tick([event]))
        self.assertEqual(self.request, original)
        self.assertFalse(self.calls)

    def test_lost_covered_receipt_blocks_retry_and_push(self):
        source = self.finding_snapshot()
        source["attempt"]["run_id"] = 91
        record = reviews.restore_outstanding_record(source, source["request_id"], "https://github.com/octo/repo/pull/14")
        self.request = dict(target=source["target"], request_id=source["request_id"], state="dispatched",
                            run_id=91, run_attempt=1, retry=0, heads=[source["target"]["head"]], refresh={},
                            outstanding_record=record, open=reviews.outstanding_open(record))
        source["review"]["body"] += ("\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
                                     "run: https://github.com/octo/repo/actions/runs/91 -->")
        origin = dict(id=91, workflow_id=91, repository={"id": 42}, path=reviews.WORKFLOW)
        with patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com"), \
                patch.object(reviews, "scheduling_record", return_value=(123, self.request)), \
                patch.object(reviews, "api", return_value=origin), \
                patch.object(reviews, "entries", side_effect=[
                    [source["review"]], [], [{"name": "sdd-manifest-91-1", "expired": False},
                                             {"name": "sdd-receipt-91-1", "expired": True}]]):
            self.snapshot = triage_sweep.review_snapshot(self.pr, [], [], lambda _: False)
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        event = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        self.assertTrue(self.snapshot.get("history_incomplete"))
        for head in ("a"*40, "e"*40):
            self.pr["head"]["sha"] = head
            result = self.tick([event])
            self.assertIn(head, result)
            self.assertIn("restore original authenticated", result)
            self.assertEqual(self.request["outstanding_record"], record)
            self.assertEqual(self.request["request_id"], source["request_id"])
            self.assertFalse(self.calls)
        # Even if a read failed before the collector could classify the loss,
        # the covered run was not a failed start.
        del self.snapshot["history_incomplete"]
        self.assertIn("restore original authenticated", self.tick([event]))
        self.assertEqual(self.request["request_id"], source["request_id"])
        self.assertFalse(self.calls)

    def test_legacy_history_blocks_retry_without_replacing_known_findings(self):
        source = self.finding_snapshot()
        target = source["target"]
        record = reviews.restore_outstanding_record(source, source["request_id"], "https://github.com/octo/repo/pull/14")
        request = reviews.new_request(target, None, self.revision, "writer", 0, {})
        carried = reviews.carry_outstanding_record(record, target, request["request_id"])
        request.update(state="dispatched", run_id=91, run_attempt=1, outstanding_record=carried,
                       open=reviews.outstanding_open(carried))
        self.request = deepcopy(request)
        self.snapshot["history_incomplete"] = True
        self.add_queue()
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        event = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        result = self.tick([event])
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.observe_failure()
        self.assertIn("restore original authenticated", self.tick([event]))
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.assertEqual(self.request["request_id"], request["request_id"])
        self.assertEqual(self.request["outstanding_record"], carried)
        self.assertIn("R81F1", self.request["open"])
        self.assertFalse(self.calls)
        self.assertIn("restore original authenticated", result)

        retained = deepcopy(self.request)
        self.pr["head"]["sha"] = "e"*40
        result = self.tick([event])
        self.assertIn(self.pr["head"]["sha"], result)
        self.assertIn("restore original authenticated", result)
        self.assertNotIn("sdd:re-review", result)
        self.assertEqual(self.request, retained)
        self.assertFalse(self.calls)

    def test_explicit_recovery_waits_for_a_current_failure_and_deduplicates_the_label(self):
        self.tick()
        self.observe_failure()
        self.tick()
        initial = self.request["request_id"]
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        event = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        self.tick([event])
        self.assertNotEqual(self.request["request_id"], initial)
        self.assertEqual(len(self.calls), 1)
        self.observe_failure()
        self.tick([event])
        self.tick([event])
        self.assertEqual(len(self.calls), 2)

    def test_active_runs_time_out_without_dispatch_or_another_rerun(self):
        self.runs["a"*40].update(status="in_progress", conclusion=None)
        self.assertIn("fresh PR event", self.tick())
        self.assertEqual(self.clock, 30)
        self.assertFalse(self.calls or self.reruns)

    def test_observe_delayed_completion_without_a_followup_event(self):
        self.after_sleep = self.observe_failure
        self.tick()
        self.assertEqual(self.reruns, ["70"])
        self.assertEqual(len(self.calls), 1)

    def test_admission_rechecks_queue_and_reservation(self):
        self.tick()
        self.observe_failure()
        with patch.object(triage_sweep, "review_checks", side_effect=[
                [(self.request["target"], self.runs["a"*40], self.stamps[70])], []]):
            self.assertIn("queue rebuild", self.tick())
        self.assertFalse(self.calls)

    def test_live_exclusions_do_not_reserve(self):
        for value in ("", "off", "ON", " on"):
            with patch.dict(os.environ, SDD_SPEC_FINDINGS=value):
                self.tick()
        for changes in (dict(draft=True), dict(state="closed"), dict(labels=[{"name":"sdd:exempt"}]),
                        dict(head=dict(self.pr["head"], repo={"id": 99}))):
            with patch.dict(self.pr, changes):
                self.tick()
        with patch.dict(os.environ, AGENTIC_WORKFLOWS="off"):
            self.tick()
        self.assertIsNone(self.request)
        self.assertFalse(self.calls or self.reruns)


class SweepReplayTest(unittest.TestCase):
    def test_dismissed_mirror_does_not_change_next_finding_selection(self):
        from tooling.tests.test_spec_findings import CHANGE, PR_URL, read_outcomes, review_snapshot, triage_round, with_mirror

        snapshot = with_mirror(review_snapshot(81, [CHANGE, dict(CHANGE, id="F2")]))
        events, audit = triage_round(snapshot, "R81F1", "dismissed")
        bot = {"__typename": "Bot", "login": "github-actions"}
        footer = events[-1]["body"].split("\n", 2)[2]
        thread = dict(id="T501", isResolved=True, comments=[
            dict(databaseId=501, body="F1: change", createdAt="2026-12-16T10:00:00Z"),
            dict(databaseId=502, body="🙋 **Escalated**\n" + footer, author=bot, createdAt="2026-12-16T10:01:00Z"),
            dict(databaseId=503, body=events[-1]["body"], author=bot, createdAt="2026-12-16T11:00:00Z")])
        fresh = deepcopy(thread)
        read_outcomes(snapshot, {120: (events, audit)}, threads=[thread])
        rows, _ = reviews.reconcile(snapshot, PR_URL)
        self.assertEqual(list(rows), ["R81F2"])
        pr = dict(number=17, state="open", draft=False, labels=[{"name": triage_sweep.LOCK_LABEL}],
                  head=dict(sha=snapshot["target"]["head"], ref="feature/login", repo={"full_name": "octo/example"}))
        view = triage_sweep.decision_view("octo/example", pr, [thread], lambda _: True, events, rows)
        context = triage_sweep.finding_context(view, snapshot, ["R81F2"])
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                os.environ, FINDING_CONTEXT=context, THREADS_JSON=str(Path(tmp, "threads.json")),
                AGENTIC_WORKFLOWS="on", SDD_SPEC_FINDINGS="on", GITHUB_SERVER_URL="https://github.com"), \
                patch.object(sys, "argv", ["sweep", "--prepare-group"]), \
                patch.object(triage_sweep, "select_prs", return_value=[pr]), \
                patch.object(triage_sweep, "live_findings", return_value=rows), \
                patch.object(triage_sweep, "original_response", return_value=True), \
                patch.object(triage_sweep, "verified_review_history", side_effect=lambda *a, **kw: (events, [deepcopy(fresh)])):
            path = Path(os.environ["THREADS_JSON"])
            path.write_text(json.dumps(dict(evidence={"head": view.head}, resolved_threads=[], unresolved_threads=[])))
            triage_sweep.validate_live_decisions("octo/example", 17, lambda _: True)
            self.assertEqual(list(json.loads(path.read_text())["findings"]), ["R81F2"])
            for comment in (fresh["comments"][-1], events[0], events[-1]):
                with patch.dict(comment, body="changed"), self.assertRaises(ValueError):
                    triage_sweep.validate_live_decisions("octo/example", 17, lambda _: True)
            with self.assertRaises(ValueError):
                triage_sweep.validate_live_decisions("octo/example", 17, lambda _: False)

    def test_live_findings_preserves_lineage_from_both_retained_records(self):
        from tooling.tests.test_spec_findings import CHANGE, PR_URL

        target = {"repository_id": 42, "pr": 14, "branch": "topic", "head": HEAD}
        original = dict(CHANGE)
        carried = dict(CHANGE, id="F2", prior_id="R81F1")
        rows = {}
        coverage = []
        reviews_by_id = {}
        for review_id, item in ((81, original), (82, carried)):
            source_request = f"request-{review_id}"
            record = {"version": 1, "verdict": "changes-requested", "count": 1, "findings": [item]}
            source_digest = reviews.digest(record)
            source_url = f"{PR_URL.replace('/17', '/14')}#pullrequestreview-{review_id}"
            receipt = {"review_id": review_id, "request_id": source_request, "target": target,
                       "sha256": source_digest}
            rows["R81F1"] = dict(item=item, target=target, request_id=source_request, receipt=receipt,
                                 review_id=review_id, sources=[source_url])
            reviews_by_id[review_id] = dict(id=review_id, commit_id=HEAD, html_url=source_url)
            coverage.append({"run": review_id, "attempt": 1, "review": review_id, "sha256": source_digest})
        link = reviews.make_outstanding_record(target, "current", None, {"R81F1": {
            **rows["R81F1"], "item": original, "review_id": 81,
            "request_id": "request-81", "receipt": {
                "review_id": 81, "request_id": "request-81", "target": target,
                "sha256": coverage[0]["sha256"]},
            "sources": [f"{PR_URL.replace('/17', '/14')}#pullrequestreview-81"]}}, [coverage[0]])
        outstanding = reviews.make_outstanding_record(target, "current", link["sha256"], rows, coverage)
        request = dict(target=target, request_id="current", state="dispatched", link_record=link,
                       outstanding_record=outstanding)
        context = dict(request="current", publications={}, roots={"R81F1": [501]}, handoffs={}, automatic=[])
        bodies = {
            81: "**Changes requested**\n\n```sdd-review-v1\n" + json.dumps(
                {"version": 1, "verdict": "changes-requested", "count": 1, "findings": [original]},
                sort_keys=True, separators=(",", ":")) + "\n```",
            82: "**Changes requested**\n\n```sdd-review-v1\n" + json.dumps(
                {"version": 1, "verdict": "changes-requested", "count": 1, "findings": [carried]},
                sort_keys=True, separators=(",", ":")) + "\n```",
        }
        env = patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="octo/repo",
                         GITHUB_ACTOR="github-actions[bot]", GITHUB_RUN_ATTEMPT="1",
                         GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                         TRUSTED_BRANCH="main")
        with env, patch.object(reviews, "live_target", return_value=target), \
                patch.object(reviews, "reservation", return_value=request), \
                patch.object(reviews, "entries", return_value=list(reviews_by_id.values())), \
                patch.object(reviews, "published_body", side_effect=lambda review, *_: bodies[review["id"]]):
            result = triage_sweep.live_findings("octo/repo", {"number": 14}, context)

        self.assertEqual(result["R81F1"]["sources"], [
            f"{PR_URL.replace('/17', '/14')}#pullrequestreview-81",
            f"{PR_URL.replace('/17', '/14')}#pullrequestreview-82",
        ])

    def test_oversized_outstanding_history_is_rejected_without_truncation(self):
        with patch.object(triage_sweep, "gh_text") as publish:
            with self.assertRaises(reviews.InvalidReview):
                triage_sweep.save_reservation(175, None, {"history": "x" * 65000})
        publish.assert_not_called()

    def test_spec_review_waits_only_for_the_matching_dispatch_reservation(self):
        source = SPEC_REVIEW_WORKFLOW.read_text(encoding="utf-8").splitlines()
        start = next(index for index, line in enumerate(source) if "script: |" in line)
        indent = len(source[start]) - len(source[start].lstrip()) + 2
        script = []
        for line in source[start + 1:]:
            current = len(line) - len(line.lstrip())
            if line.strip() and current < indent:
                break
            script.append(line[indent:] if line.strip() else "")

        runner = r"""
const fs = require("fs");
const script = process.argv[1];
const scenario = JSON.parse(process.argv[2]);
const AsyncFunction = Object.getPrototypeOf(async function() {}).constructor;
const pr = {state: "open", draft: false, changed_files: 1, labels: [],
  head: {sha: scenario.head, ref: "feature", repo: {id: 42}},
  base: {repo: {id: 42}}};
let commentReads = 0;
const commentsEndpoint = {};
const filesEndpoint = {};
const github = {rest: {pulls: {get: async () => ({data: pr}), listFiles: filesEndpoint},
  issues: {listComments: commentsEndpoint}}, paginate: async endpoint => {
    if (endpoint === filesEndpoint) return [{filename: "specs/175-feature/spec.md"}];
    const records = scenario.comments[Math.min(commentReads, scenario.comments.length - 1)];
    commentReads++;
    return records;
  }};
const output = {};
const notices = [];
const core = {notice: value => notices.push(value), setOutput: (key, value) => output[key] = value};
const context = {repo: {owner: "octo", repo: "repo"}, runId: 123, sha: scenario.revision,
  actor: "github-actions[bot]", ref: "refs/heads/main", eventName: "workflow_dispatch",
  payload: {inputs: {item_number: "17", request_id: "request-1", review_head: scenario.head,
    aw_context: JSON.stringify({actor: "maintainer", pr_head_sha: scenario.head})},
    repository: {default_branch: "main"}}};
const proc = {env: {AGENTIC_WORKFLOWS: "on", SDD_SPEC_FINDINGS: "on", GITHUB_RUN_ATTEMPT: "1"}};
(async () => {
  await new AsyncFunction("context", "github", "core", "process", "setTimeout", script)(
    context, github, core, proc, callback => { callback(); });
  console.log(JSON.stringify({output, notices, commentReads}));
})().catch(error => { console.error(error); process.exitCode = 1; });
"""

        head, revision = "a" * 40, "b" * 40
        marker = "<!-- sdd-spec-request-v1 -->\n"

        def comment(state="sending", **updates):
            record = {"state": state, "request_id": "request-1", "revision": revision, "actor": "maintainer",
                      "target": {"pr": 17, "repository_id": 42, "head": head, "branch": "feature"},
                      **updates}
            return [{"user": {"login": "github-actions[bot]"}, "body": marker + json.dumps(record)}]

        def evaluate(comments):
            scenario = {"head": head, "revision": revision, "comments": comments}
            result = subprocess.run(
                ["node", "-e", runner, "\n".join(script), json.dumps(scenario)],
                capture_output=True, check=True, text=True)
            return json.loads(result.stdout)

        dispatched = comment("dispatched", run_id=123, run_attempt=1)
        visible = evaluate([comment(), dispatched])
        self.assertEqual(visible["output"]["same_repo"], "true")
        self.assertEqual(visible["commentReads"], 2)

        for stale in (
            comment("dispatched", run_id=124, run_attempt=1),
            comment("dispatched", run_id=123, run_attempt=2),
            comment("sending", request_id="replacement"),
            comment("pending"),
        ):
            with self.subTest(stale=stale):
                result = evaluate([comment(), stale])
                self.assertEqual(result["output"]["same_repo"], "false")
        timeout = evaluate([comment()])
        self.assertEqual(timeout["output"]["same_repo"], "false")
        self.assertEqual(timeout["commentReads"], 5)

    def test_readiness_is_inside_canonical_writer_before_ordinary_triage(self):
        other, writer = WORKFLOW.read_text(encoding="utf-8").split("\n  sweep:\n")
        command = "run: python3 tooling/ci/readiness_github.py"
        self.assertNotIn(command, other)
        self.assertEqual(writer.count(command), 1)
        before, after = writer.split(command)
        self.assertIn("group: sdd-triage-sweep-pr-${{ matrix.pr }}", before)
        self.assertIn("queue: max", before)
        self.assertIn(".github/sdd-readiness.json", before)
        step = before.rsplit("- name:", 1)[-1]
        for guard in ("github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",
                      "!inputs.wait && !inputs.handoff && !inputs.requested_at", "continue-on-error: true",
                      "PR: ${{ matrix.pr }}", "RELAY_TOKEN: ${{ secrets.GH_AW_AGENT_TOKEN }}",
                      '["workflow_run", "check_run", "issue_comment", "schedule", "workflow_dispatch"]'):
            self.assertIn(guard, step)
        self.assertNotIn("pull_request_target", step)
        self.assertIn("triage_sweep.py --sweep-one", after)
        self.assertNotIn("contents: write", writer)

    def test_older_dispatched_wait_cannot_replace_a_newer_native_request(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        waiter = workflow.split("\njobs:\n  wait:")[1].split("\n  resolve:")[0]
        self.assertIn("REQUESTED_AT: ${{ inputs.requested_at }}", waiter)
        self.assertIn("format('sdd-triage-recovery-{0}-{1}', inputs.pr, inputs.requested_at || github.run_id)", waiter)
        self.assertIn("format('sdd-triage-wait-pr-{0}', github.event.pull_request.number)", waiter)
        self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' }}", waiter)
        self.assertNotIn("sdd-triage-sweep-pr-", waiter)
        self.assertNotIn(": write", waiter)
        title = re.search(r"format\('([^']+)', inputs.pr, inputs.requested_at\)", workflow)[1]
        for at in ("2026-12-05T10:00:00Z", "2026-12-05T10:08:00Z"):
            run = {"display_title": title.format(14, at), "created_at": "2026-12-05T10:09:00Z"}
            self.assertEqual(triage_sweep.waiter_since([run], 14, "2026-12-05T10:08:00Z"), at.endswith("08:00Z"))

    def test_net_sweep_work_and_handoffs(self):
        def filtered(events):
            return grouped(events, filter_jobs=True)

        before = replay()
        after = replay(filtered, replace_pending=False, trigger=subscribed, direct=True, helpers=True)
        self.assertCountEqual(after.effects, EXPECTED)
        self.assertEqual((before.triages, after.triages), (6, 6))
        self.assertEqual((after.runs, after.resolve, after.sweep, after.jobs, after.redundant), (47, 11, 21, 36, 1))
        self.assertEqual((before.waits["review_seconds"], after.waits["review_seconds"]), (680, 80))
        self.assertEqual((before.held, after.held), (920, 320))
        for label, counts in (("baseline", before), ("current", after)):
            print(f"{label}: {counts.runs} harness runs ({counts.sweep_runs} sweeps, "
                  f"{counts.waits['shutdown_jobs']} continuation waits); {counts.jobs} sweep-family jobs "
                  f"({counts.resolve} lookups, {counts.sweep} PR checks, "
                  f"{counts.waits['review_jobs'] + counts.waits['shutdown_jobs']} waits); "
                  f"redundant executions: {counts.redundant}; {counts.held}s held "
                  f"(review {counts.waits['review_seconds']}, shutdown {counts.waits['shutdown_seconds']}, "
                  f"visibility {counts.waits['visibility_seconds']}); {counts.triages} triage dispatches; "
                  f"{len(counts.effects)} effects: {counts.effects}")

    def test_trigger_and_job_filters_preserve_the_only_recovery_signal(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        # Admission must match the grouping guards: a skipped job must never
        # displace a live recovery signal, even when it has the same head.
        resolve = workflow.split("\n  resolve:\n")[1].split("    runs-on:")[0]
        sweep = workflow.split("\n  sweep:\n")[1].split("    runs-on:")[0]
        admission = " ".join((resolve.split("    if: >-")[1] + sweep.split("    if: >-")[1]).split())
        for source, guards in (
            ("workflow_run", "github.event.workflow_run.event != 'merge_group' && github.event.workflow_run.head_sha"),
            ("check_run", "github.event.check_run.app.slug != 'github-actions' && "
                          "!startsWith(github.event.check_run.check_suite.head_branch, 'gh-readonly-queue/') && "
                          "github.event.check_run.head_sha"),
            ("issue_comment", "github.event.issue.pull_request && github.event.issue.state == 'open' && "
                              "github.event.comment.user.type == 'User' && github.event.issue.number"),
        ):
            self.assertIn(f"(github.event_name == '{source}' && {guards})", admission)
        self.assertFalse(subscribed(Event(0, "queue")))
        for source in ("ci", "gates", "triage", "check", "comment", "manual", "schedule", "review"):
            with self.subTest(source=source):
                event = Event(0, source, (14,), HEAD)
                self.assertTrue(subscribed(event))
                self.assertEqual(grouped([event], filter_jobs=True), [event])
        self.assertNotIn("conclusion", admission)
        self.assertNotIn("pull_requests", admission)
        self.assertEqual(activity_key({"vars.AGENTIC_WORKFLOWS": "on", "github.event_name": "check_run",
                                       "github.event.check_run.head_sha": HEAD, "github.event.check_run.pull_requests": [],
                                       "github.event.check_run.conclusion": "failure",
                                       "github.event.check_run.app.slug": "custom-ci"}), ("head", HEAD))
        self.assertIn("types: [review_requested]", workflow)
        self.assertIn('["workflow_run", "check_run", "issue_comment", "schedule"]', workflow)

    def test_prevented_run_and_skipped_closed_pr_have_different_costs(self):
        counts = replay(lambda events: grouped(events, filter_jobs=True), replace_pending=False, trigger=subscribed)
        grouped_only = replay(grouped, replace_pending=False)
        self.assertCountEqual(counts.effects, EXPECTED)
        self.assertEqual(grouped_only.runs - counts.runs, 1)
        self.assertEqual(grouped_only.resolve - counts.resolve, 2)
        self.assertEqual(grouped_only.sweep - counts.sweep, 1)
        self.assertEqual(grouped_only.waits, counts.waits)

    def test_only_explicit_direct_routes_can_bypass_discovery(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        resolver, writer = workflow.split("\n  resolve:\n")[1].split("\n  sweep:\n")
        lookup = " ".join(resolver.split("    if: >-")[1].split("    runs-on:")[0].split())
        publish = " ".join(writer.split("    if: >-")[1].split("    runs-on:")[0].split())
        for guard in (lookup, publish):
            self.assertTrue(guard.startswith("vars.AGENTIC_WORKFLOWS == 'on' && !cancelled() && ("))
            self.assertIn("!inputs.wait || (!inputs.handoff && needs.wait.result == 'success')", guard)
            self.assertIn("(!inputs.requested_at || inputs.wait)", guard)
        self.assertIn("github.event_name == 'schedule'", lookup)
        self.assertNotIn("issue_comment", lookup)
        self.assertNotIn("github.event_name == 'pull_request'", lookup)
        self.assertIn("needs: [wait, resolve]", writer)
        self.assertIn("needs.resolve.result == 'success' && needs.resolve.outputs.prs && "
                      "needs.resolve.outputs.prs != '[]'", publish)
        direct = publish.split("needs.resolve.result == 'skipped' && (")[1]
        self.assertIn("github.event_name == 'pull_request' && needs.wait.result == 'success' && "
                      "github.event.pull_request.number", direct)
        self.assertIn("github.event_name == 'workflow_dispatch' && inputs.pr > 0", direct)
        self.assertIn("github.event_name == 'issue_comment'", direct)
        self.assertNotIn("workflow_run", direct)
        self.assertNotIn("check_run", direct)
        matrix = " ".join(writer.split("      matrix:")[1].split("    permissions:")[0].split())
        self.assertIn("fromJSON(needs.resolve.outputs.prs || format('[{0}]', "
                      "toJSON(inputs.pr || github.event.pull_request.number || github.event.issue.number)))", matrix)
        self.assertIn("PR: ${{ matrix.pr }}", writer)
        self.assertIn("run: python3 tooling/ci/triage_sweep.py --sweep-one", writer)
        self.assertIn("ref: ${{ github.event.repository.default_branch }}", writer)
        self.assertIn("fail-fast: false", writer)

    def test_direct_routing_saves_only_the_known_pr_lookups(self):
        def filtered(events):
            return grouped(events, filter_jobs=True)

        before = replay(filtered, replace_pending=False, trigger=subscribed)
        after = replay(filtered, replace_pending=False, trigger=subscribed, direct=True)
        # Two admitted comments, one manual, two completed review waits and two handoffs.
        self.assertEqual(before.resolve - after.resolve, 7)
        self.assertEqual((after.runs, after.sweep, after.waits), (before.runs, before.sweep, before.waits))
        self.assertCountEqual(after.effects, EXPECTED)

    def test_burst_coalesces_before_discovery_without_cancelling_publication(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("\nconcurrency:\n", workflow)
        group = workflow.split("\nconcurrency:\n")[1].split("\njobs:")[0]
        self.assertIn("  cancel-in-progress: false", group)
        self.assertNotIn("queue:", group)
        writer = workflow.split("\n  sweep:\n")[1].split("    strategy:")[0]
        self.assertIn("group: sdd-triage-sweep-pr-${{ matrix.pr }}", writer)
        self.assertIn("      cancel-in-progress: false", writer)
        self.assertEqual(re.findall(r"^\s*queue: (.*)$", workflow, re.M), ["max"])
        self.assertIn("      queue: max", writer)
        self.assertEqual(grouped(BURSTS[0]), [BURSTS[0][0], BURSTS[0][-1]])
        self.assertEqual(grouped(BURSTS[1]), [BURSTS[1][0], BURSTS[1][-1]])
        self.assertEqual(grouped(BURSTS[3]), list(BURSTS[3]))
        counts = replay(grouped, replace_pending=False)
        self.assertCountEqual(counts.effects, EXPECTED)
        self.assertLess(counts.jobs, replay().jobs)
        self.assertEqual(counts.runs, replay().runs, "pending replacement does not prevent run creation")

    def test_filtered_and_distinct_work_cannot_evict_a_pending_recheck(self):
        base = {"vars.AGENTIC_WORKFLOWS": "on", "github.run_id": 100,
                "github.event.check_run.head_sha": HEAD, "github.event.issue.number": 14}
        for ctx in ({"github.event_name": "issue_comment", "github.event.comment.user.type": "Bot",
                     "github.event.issue.pull_request": True, "github.event.issue.state": "open"},
                    {"github.event_name": "issue_comment", "github.event.comment.user.type": "User",
                     "github.event.issue.pull_request": True, "github.event.issue.state": "closed"},
                    {"github.event_name": "issue_comment", "github.event.comment.user.type": "User"},
                    {"github.event_name": "workflow_run"},
                    {"github.event_name": "workflow_run", "github.event.workflow_run.head_sha": HEAD,
                     "github.event.workflow_run.event": "merge_group"},
                    {"github.event_name": "check_run", "github.event.check_run.check_suite.head_branch": QUEUE_BRANCH},
                    {"github.event_name": "check_run", "github.event.check_run.head_sha": ""},
                    {"github.event_name": "check_run", "github.event.check_run.app.slug": "github-actions"},
                    {"github.event_name": "check_run", "vars.AGENTIC_WORKFLOWS": "off"},
                    {"github.event_name": "pull_request", "github.event.pull_request.number": 14},
                    {"github.event_name": "workflow_dispatch", "inputs.pr": "14", "inputs.handoff": "a" * 64},
                    {"github.event_name": "workflow_dispatch", "inputs.pr": "14", "inputs.wait": True}):
            with self.subTest(ctx=ctx):
                self.assertEqual(activity_key(base | ctx), ("run", 100))
        self.assertEqual(activity_key(base | {"github.event_name": "schedule"}), "schedule")

    def test_baseline(self):
        counts = replay()
        self.assertCountEqual(counts.effects, EXPECTED)
        # 25 input sweeps + 5 upstream runs + 6 triages + 2 shutdowns at 6 runs each.
        self.assertEqual((counts.runs, counts.resolve, counts.sweep, counts.jobs), (48, 29, 22, 55))
        self.assertEqual(counts.redundant, 9)
        self.assertEqual((counts.waits["review_seconds"], counts.waits["shutdown_seconds"]), (680, 210))
        self.assertEqual(counts.waits["visibility_seconds"], 30)

    def test_dropping_the_pending_check_loses_real_work(self):
        first_only = replay(lambda burst: baseline(burst)[:1])
        self.assertEqual(set(EXPECTED) - set(first_only.effects),
                         {(14, "decision A"), (15, "decision B"), (14, "new review"), (17, "new head")})
