"""Deterministic queue accounting, not a prediction of GitHub runner availability.

The baseline is sdd-triage-sweep.yml at c698dfee. Each burst starts with a
running check. The other events arrive while it is publishing, and all their
lookups finish before its lock is released. Separate bursts do not overlap.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from fnmatch import fnmatchcase
from math import ceil
from pathlib import Path
from statistics import median
from unittest.mock import patch

from tooling.tests import test_ci_recovery_github as ci_tests
from tooling.tests import test_continuation_wait as handoff_tests
from tooling.tests import test_readiness as readiness_tests
from tooling.tests import test_triage_decisions as decisions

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
    return workflow_subscribed(source, QUEUE_BRANCH if event.source == "queue" else "feature/topic")


def workflow_subscribed(source, branch):
    triggers = WORKFLOW.read_text(encoding="utf-8").split("\n  workflow_run:\n")[1].split("\n  check_run:")[0]
    workflows = re.search(r"workflows: \[(.+)\]", triggers)[1].split(", ")
    ignored = re.findall(r'^      - "(.+)"$', triggers.partition("    branches-ignore:")[2], re.M)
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


def shutdown(first, last, used, *, stop=None, event="workflow_run", last_event="workflow_run"):
    """Start the actual waiter at the first observation; the second arrives during its first sleep."""
    case = handoff_tests.HandoffTest()
    case.setUp()
    try:
        case.comments = [
            dict(case.comment(f"<!-- sdd-auto-continue:relay after={i} approval=1 session={i} tasks=0 passes=0 -->"),
                 created_at="2026-12-15T10:50:00Z") for i in range(1, used + 1)]
        case.seconds = first
        os.environ["GITHUB_EVENT_NAME"] = event
        case.assertEqual(triage_sweep.main(), 0)

        def advance(seconds):
            end = case.seconds + seconds
            if last is not None and case.seconds < last <= end:
                case.seconds = last
                with patch.dict(os.environ, {"HANDOFF": "", "GITHUB_RUN_ID": "91", "GITHUB_EVENT_NAME": last_event}):
                    case.assertEqual(triage_sweep.main(), 0)
            case.seconds = end

        with patch.object(triage_sweep.time, "sleep", side_effect=advance):
            case.assertEqual(case.wait(), 0)
        if first <= -300:
            case.assertEqual(case.wait(run_id="91"), 0)
            case.assertEqual(case.seconds, first + 300)
            case.assertEqual((len(case.waits), case.rechecks, case.posts), (1, [], []))
            return case.seconds, None
        case.assertEqual((len(case.waits), len(case.rechecks), len(case.posts)), (1, 1, 0))
        case.assertTrue(0 <= case.seconds <= 60)
        if stop == "manual":
            case.comments.append(case.comment("@copilot continue"))
        elif stop == "head":
            case.pr["head"]["sha"] = "c" * 40
        elif stop == "human":
            case.ledger = case.ledger.replace("awaiting: agent", "awaiting: human")
        elif stop == "off":
            os.environ["SDD_AUTO_CONTINUE"] = "off"
        case.recheck()
        case.recheck()
        if stop:
            case.assertFalse(case.posts)
            return case.seconds, None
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
        self.unreadable = set()
        self.evaluations = {}
        self.dispatches = []
        self.snapshot = {"complete": False, "same_repo": True}
        self.publication = None
        self.receipts = []
        self.clock = 0
        self.after_sleep = None
        self.revision = "b"*40
        self.checkout = self.revision
        self.env = patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com",
                              GITHUB_REPOSITORY="octo/repo", GITHUB_REPOSITORY_ID="42",
                              AGENTIC_WORKFLOWS="on", SDD_SPEC_FINDINGS="on", DEFAULT_BRANCH="main")
        self.env.start()
        self.addCleanup(self.env.stop)
        self.new_run(self.pr["head"]["sha"], 70)

    def new_run(self, sha, run_id):
        self.runs[sha] = dict(id=run_id, run_attempt=1, run_number=run_id, status="completed", conclusion="success",
                              event="merge_group" if self.queue else "pull_request", repository={"id": 42},
                              path=".github/workflows/sdd-gates.yml", workflow_id=45, head_sha=sha,
                              head_branch=self.queue["queue_ref"] if self.queue else "topic",
                              pull_requests=[{"number": 14}], created_at="2026-01-01T00:00:00Z",
                              updated_at="2026-01-01T00:00:00Z")

    def observe_failure(self):
        for run in self.runs.values():
            run.update(status="completed", run_attempt=run["run_attempt"]+1, conclusion="failure")
            target = self.queue if run["event"] == "merge_group" else self.request["target"]
            self.stamps[run["id"]] = reviews.evaluation(target, self.request, run["id"], run["run_attempt"],
                                                        self.snapshot)
            self.evaluations[run["id"], run["run_attempt"]] = self.stamps[run["id"]]

    def api(self, path):
        if path == "pulls/14":
            return deepcopy(self.pr)
        if path == "actions/workflows/sdd-spec-review.lock.yml":
            return {"id": 91}
        if self.publication and path == f"actions/runs/{self.publication['attempt']['run_id']}":
            return dict(id=self.publication["attempt"]["run_id"], workflow_id=91, repository={"id": 42},
                        path=reviews.WORKFLOW, status="completed", conclusion="success", run_attempt=1)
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
        if path == "issues/14/comments":
            if self.request is None:
                return []
            body = self.request if isinstance(self.request, str) else json.dumps(self.request)
            return [dict(id=123, user={"login": reviews.BOT}, body=reviews.REQUEST_MARKER + body)]
        if path == "pulls/14/reviews":
            return [self.publication["review"]] if self.publication and self.publication["target"]["pr"] == 14 else []
        if path == "pulls/14/comments":
            return self.publication["threads"] if self.publication else []
        if self.publication and path == f"actions/runs/{self.publication['attempt']['run_id']}/artifacts":
            return self.receipts
        if path == "pulls/14/files":
            return [{"filename": "specs/014-feature/spec.md"}]
        if path.startswith("actions/workflows/sdd-gates.yml/runs?head_sha="):
            sha = path.split("=")[1]
            return [run for run in [*self.runs.values(), *self.competing] if run["head_sha"] == sha]
        if path.startswith("actions/workflows/sdd-spec-review.lock.yml/runs?"):
            return self.dispatches
        if match := re.fullmatch(r"actions/runs/(\d+)/artifacts", path):
            return [dict(name=f"sdd-evaluation-{run}-{attempt}", created_at="2026-01-01T00:00:01Z")
                    for run, attempt in self.evaluations if run == int(match[1])]
        self.fail(path)

    def tick(self, timeline=(), authorized=True, lose_write=False, read_snapshot=None):
        def evaluation(run):
            if run["id"] in self.unreadable:
                raise reviews.InvalidReview("Unusable publication artifact")
            return self.stamps.get(run["id"], {})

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
                patch.object(reviews, "verify_run"), \
                patch.object(reviews, "artifact", side_effect=lambda run, attempt, kind, artifacts:
                             self.evaluations[run, attempt] if kind == "evaluation" else self.publication["receipt"]), \
                patch.object(triage_sweep, "fetch_threads", return_value=[]), \
                patch.object(subprocess, "check_output", return_value=self.checkout), \
                patch.object(reviews, "active_queue", side_effect=lambda *args: self.queue), \
                patch.object(reviews, "check_evaluation", side_effect=evaluation), \
                patch.object(triage_sweep, "save_reservation", save), patch.object(triage_sweep, "gh_text", send), \
                patch.object(triage_sweep, "fetch_timeline", return_value=list(timeline)), \
                patch.object(triage_sweep, "live_review_snapshot", return_value=self.snapshot, side_effect=read_snapshot), \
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

    def test_incompatible_prerequisite_refreshes_successes_without_dispatch(self):
        self.add_queue()
        self.tick()
        self.reruns.clear()
        reserved = deepcopy(self.request)
        broken = reviews.InvalidReview("Restore compatible tooling/ci/sdd_gates.py on the default branch and refresh the PR")
        for request in (reserved, None):
            with self.subTest(reserved=bool(request)), \
                    patch.object(reviews, "require_installation", side_effect=broken):
                self.request = deepcopy(request)
                self.reruns.clear()
                result = self.tick()
                self.assertIn("Restore compatible", result)
                self.assertCountEqual(self.reruns, ["70", "71"])
                self.assertEqual(self.request, request)
        self.checkout = "d"*40
        with patch.object(reviews, "require_installation", side_effect=broken):
            self.reruns.clear()
            self.assertIn("fresh PR event", self.tick())
        self.assertFalse(self.reruns or self.calls)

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

    def test_pending_replacement_refreshes_queue_without_pr_run(self):
        self.check_pending_replacement("a"*40, "71")

    def test_pending_replacement_refreshes_pr_without_queue_run(self):
        self.check_pending_replacement("f"*40, "70")

    def check_pending_replacement(self, missing, survivor):
        previous = self.lose_verified_history()
        self.snapshot.pop("history_incomplete")
        self.publish(previous)
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        retry = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        run = self.runs.pop(missing)
        result = self.tick([retry], read_snapshot=lambda *args, **opts:
                           previous if opts.get("for_replacement") else self.snapshot)
        self.assertEqual(self.reruns, [survivor])
        self.assertIn("fresh PR event", result)
        self.assertIn("queue rebuild", result)
        self.assertEqual(self.clock, 30)
        pending = deepcopy(self.request)
        self.assertEqual(pending["state"], "pending")
        self.assertEqual(pending["check_targets"], [previous["target"], self.queue])
        self.tick([retry])
        self.assertEqual(self.request, pending)
        self.assertEqual(self.reruns, [survivor])
        self.observe_failure()
        self.runs[missing] = run
        self.unreadable.add(run["id"])
        self.tick([retry])
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.observe_failure()
        self.tick([retry])
        self.assertFalse(self.calls)
        self.unreadable.clear()
        self.assertIn("Dispatched", self.tick([retry]))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.request["request_id"], pending["request_id"])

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
        self.assertEqual(self.reruns, ["70"])
        self.runs.clear()
        self.assertIn("fresh PR event", self.tick())
        self.assertEqual(self.reruns, ["70"])
        self.assertFalse(self.calls)

    def finding_snapshot(self, *, clean=False):
        from tooling.tests.test_spec_findings import CHANGE, review_snapshot

        source = review_snapshot(81, [] if clean else [CHANGE])
        target = reviews.live_target(self.pr, 42)
        source["target"] = source["receipt"]["target"] = target
        source["attempt"]["checkout"] = source["review"]["commit_id"] = target["head"]
        source["review"]["html_url"] = "https://github.com/octo/repo/pull/14#pullrequestreview-81"
        source["request_id"] = source["attempt"]["request_id"] = source["receipt"]["request_id"] = "c" * 32
        return source

    def publish(self, source):
        self.publication = deepcopy(source)
        run = source["attempt"]["run_id"]
        self.publication["receipt"]["attempt"] = self.publication["attempt"]
        self.publication["review"]["body"] += (
            "\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-spec-review, "
            f"run: https://github.com/octo/repo/actions/runs/{run} -->")
        self.receipts = [{"name": f"sdd-receipt-{run}-1", "expired": False}]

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
        self.publish(self.snapshot)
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
        self.add_queue()
        self.assertIn("recovery", self.tick([event]))
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.reruns.clear()
        self.snapshot = self.finding_snapshot(clean=True)
        self.assertIn("restore original authenticated", self.tick([event]))
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.assertEqual(self.request, original)
        self.assertFalse(self.calls)

    def test_damaged_reservation_refreshes_successes_without_losing_findings(self):
        self.add_queue()
        source = self.finding_snapshot()
        self.publish(source)
        self.receipts.clear()
        self.snapshot["history_incomplete"] = True
        target = source["target"]
        damaged = dict(target=target, request_id="c"*32, state="dispatched", run_id=91, run_attempt=1,
                       retry=0, heads=[target["head"]], refresh={}, open={"R81F1": "d"*64},
                       outstanding_record={"complete": False})
        for original in (damaged, dict(damaged, request_id=None), '{"open":'):
            with self.subTest(original=original):
                self.request = deepcopy(original)
                self.reruns.clear()
                for run in self.runs.values():
                    run["conclusion"] = "success"
                self.assertIn("restore original authenticated", self.tick())
                self.assertCountEqual(self.reruns, ["70", "71"])
                for run in self.runs.values():
                    run.update(conclusion="failure", run_attempt=run["run_attempt"] + 1)
                self.tick()
                self.assertCountEqual(self.reruns, ["70", "71"])
                self.assertEqual(self.request, original)
                self.assertFalse(self.calls)

    def test_damaged_reservation_rechecks_comment_before_rerun(self):
        self.add_queue()
        self.request = "{"
        original = self.entries

        def change_reservation(path, key=""):
            rows = original(path, key)
            if path == "issues/14/comments":
                self.request = '{"changed":'
            return rows

        with patch.object(self, "entries", change_reservation):
            self.assertIn("fresh PR event", self.tick())
        self.assertFalse(self.reruns)
        self.assertFalse(self.calls)

    def test_covered_receipt_recovers_before_retry_or_push_without_a_manifest(self):
        source = self.finding_snapshot()
        source["attempt"].update(run_id=91, revision=self.revision)
        record = reviews.restore_outstanding_record(source, source["request_id"], "https://github.com/octo/repo/pull/14")
        previous = dict(target=source["target"], request_id=source["request_id"], state="dispatched",
                        revision=self.revision, run_id=91, run_attempt=1, retry=0, heads=[source["target"]["head"]],
                        refresh={}, outstanding_record=record, open=reviews.outstanding_open(record))

        def read(repo, pr, timeline, decides, **options):
            if self.request != previous:
                return self.snapshot
            with patch.object(reviews, "verify_run") as verify:
                result = triage_sweep.review_snapshot(pr, [], timeline, decides, **options)
                verify.assert_called_once_with(source["attempt"], 42, finished=True)
                return result

        for push in (False, True):
            with self.subTest(push=push), patch.dict(os.environ, GITHUB_SERVER_URL="https://github.com"):
                self.request = deepcopy(previous)
                self.calls.clear()
                self.publish(source)
                events = []
                if push:
                    self.pr["labels"] = []
                    self.pr["head"]["sha"] = "e"*40
                    self.new_run("e"*40, 72)
                else:
                    self.receipts.append({"name": "sdd-manifest-91-1", "expired": True})
                    self.pr["labels"] = [{"name": "sdd:re-review"}]
                    events.append(dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"]))
                self.assertIn("Unconfirmed reservation", self.tick(events, lose_write=True, read_snapshot=read))
                self.assertEqual(self.request, previous)
                self.assertFalse(self.calls)
                self.after_sleep = self.observe_failure
                self.assertIn("Dispatched", self.tick(events, read_snapshot=read))
                self.assertEqual(self.request["open"], previous["open"])
                self.assertEqual(self.request["outstanding_record"]["coverage"], record["coverage"])
                self.assertEqual(self.request["outstanding_record"]["findings"], record["findings"])
                self.assertNotEqual(self.request["request_id"], previous["request_id"])
                self.assertIn(f"inputs[review_head]={self.pr['head']['sha']}", self.calls[0])
                self.tick(events)
                self.assertEqual(len(self.calls), 1)

    def test_lost_reservation_after_dispatch_does_not_repeat_unpublished_review(self):
        self.after_sleep = self.observe_failure
        self.assertIn("Dispatched", self.tick())
        self.request = None
        self.after_sleep = self.observe_failure
        self.assertIn("sdd:re-review", self.tick())
        self.assertIsNone(self.request)
        self.assertEqual(len(self.calls), 1)
        # A later gate attempt without a reservation cannot erase an earlier request.
        self.runs["a"*40]["run_attempt"] += 1
        self.stamps.clear()
        self.assertIn("sdd:re-review", self.tick())
        self.assertEqual(len(self.calls), 1)
        self.pr["head"]["sha"] = "e"*40
        self.new_run("e"*40, 72)
        self.assertIn("Dispatched", self.tick())
        self.assertEqual(len(self.calls), 2)

    def test_active_dispatch_blocks_duplicate_even_without_any_evaluations(self):
        self.add_queue()
        self.after_sleep = self.observe_failure
        self.assertIn("Dispatched", self.tick())
        self.request = None
        self.stamps.clear()
        self.evaluations.clear()
        run = dict(id=91, status="in_progress", actor={"login": reviews.BOT}, head_sha=self.revision,
                   updated_at="2026-01-01T00:00:02Z")
        self.dispatches.append(run)
        self.after_sleep = self.observe_failure
        self.assertIn("prior independent review", self.tick())
        with patch.dict(self.runs):
            del self.runs["a"*40]
            self.assertIn("prior independent review", self.tick())
            self.assertIsNone(self.request)
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        retry = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"],
                     created_at="2026-01-01T00:00:03Z")
        self.assertIn("prior independent review", self.tick([retry]))
        self.assertIsNone(self.request)
        self.assertEqual(len(self.calls), 1)
        run.update(status="completed", conclusion="failure", updated_at=retry["created_at"])
        self.assertIn("prior independent review", self.tick())
        self.assertIn("prior independent review", self.tick([retry]))
        retry.update(id=478, created_at="2026-01-01T00:00:04Z")
        self.assertIn("Dispatched", self.tick([retry]))
        self.assertEqual(len(self.calls), 2)

    def test_manual_dispatch_does_not_prevent_first_review(self):
        self.dispatches.append(dict(status="queued", actor={"login": "writer"}, head_sha=self.revision))
        self.after_sleep = self.observe_failure
        self.assertIn("Dispatched", self.tick())
        self.assertEqual(len(self.calls), 1)

    def test_verified_other_review_does_not_prevent_first_review(self):
        source = self.finding_snapshot(clean=True)
        source["target"]["pr"] = 15
        self.publish(source)
        self.dispatches.append(dict(id=source["attempt"]["run_id"], actor={"login": reviews.BOT},
                                    status="completed", conclusion="success", run_attempt=1))
        self.after_sleep = self.observe_failure
        with patch.dict(self.publication["receipt"], attempt=dict(source["attempt"], run_id=999)):
            self.assertIn("prior independent review", self.tick())
            self.assertIsNone(self.request)
        self.assertIn("Dispatched", self.tick())
        self.assertEqual(len(self.calls), 1)

    def test_queue_evaluation_alone_prevents_duplicate_review_after_reservation_loss(self):
        self.add_queue()
        self.runs["f"*40]["pull_requests"] = []
        self.after_sleep = self.observe_failure
        self.assertIn("Dispatched", self.tick())
        self.request = None
        del self.evaluations[70, 2]
        self.after_sleep = self.observe_failure
        self.assertIn("sdd:re-review", self.tick())
        self.assertIsNone(self.request)
        self.assertEqual(len(self.calls), 1)
        self.runs["f"*40]["run_attempt"] += 1
        self.assertIn("sdd:re-review", self.tick())
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        retry = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"],
                     created_at="2026-01-01T00:00:01Z")
        self.assertIn("sdd:re-review", self.tick([retry]))
        self.assertIsNone(self.request)
        retry.update(id=478, created_at="2026-01-01T00:00:02Z")
        self.after_sleep = None
        self.tick([retry])
        self.assertEqual(len(self.calls), 1)
        self.observe_failure()
        self.assertIn("Dispatched", self.tick([retry]))
        self.assertEqual(len(self.calls), 2)
        self.assertIn("inputs[review_head]=" + "a"*40, self.calls[-1])

    def test_ambiguous_queue_evaluation_blocks_even_a_retry(self):
        self.add_queue()
        self.after_sleep = self.observe_failure
        self.tick()
        self.request = None
        del self.evaluations[70, 2]
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        retry = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"],
                     created_at="2026-01-01T00:00:02Z")
        stamp = self.evaluations[71, 2]
        for change in (dict(queue_entry="2"), dict(queue_ref="other"), dict(queue_sha="a"*40),
                       dict(head="f"*40), dict(pr=15), dict(repository_id=43)):
            with self.subTest(change=change), patch.dict(stamp, target=dict(stamp["target"], **change)):
                self.assertIn("sdd:re-review", self.tick([retry]))
                self.assertIsNone(self.request)
        with patch.dict(stamp, run_attempt=1):
            self.assertIn("sdd:re-review", self.tick([retry]))
            self.assertIsNone(self.request)
        self.assertEqual(len(self.calls), 1)

    def test_queue_change_during_prior_request_lookup_does_not_reserve(self):
        self.add_queue()
        original = self.entries

        def change_queue(path, key=""):
            if path == "actions/runs/70/artifacts":
                self.queue = dict(self.queue, queue_entry="replacement")
            return original(path, key)

        with patch.object(self, "entries", change_queue):
            self.assertIn("queue rebuild", self.tick())
        self.assertIsNone(self.request)
        self.assertFalse(self.calls)

    def test_reservation_appearing_during_queue_lookup_is_preserved(self):
        self.add_queue()
        original = self.entries
        prior = reviews.new_request(reviews.live_target(self.pr, 42), None, self.revision, "writer", 0, {})

        def restore_request(path, key=""):
            if path == "actions/runs/71/artifacts":
                self.request = deepcopy(prior)
            return original(path, key)

        with patch.object(self, "entries", restore_request):
            self.assertIn("fresh PR event", self.tick())
        self.assertEqual(self.request, prior)
        self.assertFalse(self.calls)

    def test_lost_reservation_requires_new_retry_after_unpublished_attempt_finishes(self):
        self.after_sleep = self.observe_failure
        self.tick()
        self.request = None
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        retry = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"],
                     created_at="2026-01-01T00:00:00Z")
        self.assertIn("sdd:re-review", self.tick([retry]))
        retry.update(id=478, created_at="2026-01-01T00:00:02Z")
        run = dict(id=91, status="in_progress", actor={"login": reviews.BOT}, updated_at=retry["created_at"])
        self.dispatches.append(run)
        self.assertIn("sdd:re-review", self.tick([retry]))
        run.update(status="completed", conclusion="failure")
        self.assertIn("sdd:re-review", self.tick([retry]))
        self.assertIsNone(self.request)
        retry.update(id=479, created_at="2026-01-01T00:00:03Z")
        self.add_queue()
        self.tick([retry])
        self.assertEqual(len(self.calls), 1)
        self.observe_failure()
        self.assertIn("Dispatched", self.tick([retry]))
        self.assertEqual(len(self.calls), 2)

    def test_lost_reservation_blocks_ambiguous_attempt_but_not_another_pr(self):
        self.after_sleep = self.observe_failure
        self.tick()
        self.request = None
        with patch.dict(self.stamps[70], pending="false"):
            self.assertIn("sdd:re-review", self.tick())
            self.assertIsNone(self.request)
        self.stamps[70]["target"]["pr"] = 99
        self.assertIn("sdd:re-review", self.tick())
        self.assertIsNone(self.request)
        self.runs["a"*40]["pull_requests"] = [{"number": 99}]
        self.competing.append(dict(self.runs["a"*40], id=72, run_number=72, pull_requests=[{"number": 14}]))
        self.tick()
        self.assertEqual(self.request["state"], "pending")
        self.assertEqual(len(self.calls), 1)

    def test_lost_reservation_checks_all_overlapping_attempts(self):
        retry = dict(event="labeled", id=477, created_at="2026-01-01T00:00:05Z")
        target = reviews.live_target(self.pr, 42)
        self.runs[target["head"]]["run_attempt"] = 2
        artifacts = [dict(name=f"sdd-evaluation-70-{i}", created_at=f"2026-01-01T00:00:0{second}Z")
                     for i, second in ((1, 1), (2, 3))]
        stamps = [reviews.evaluation(target, dict(state="pending", request_id="b"*32), 70, i, {})
                  for i in (1, 2)]
        run = dict(status="in_progress", actor={"login": reviews.BOT})
        with patch.object(reviews, "api", self.api), patch.object(reviews, "artifact", side_effect=stamps), \
                patch.object(reviews, "entries", side_effect=[list(self.runs.values()), artifacts, [run]]) as listing:
            self.assertFalse(triage_sweep.retry_after_lost_request([target], [retry], 477, set()))
            self.assertIn("created=%3E%3D2026-01-01T00%3A00%3A01Z", listing.call_args.args[0])

    def test_missing_reservation_refreshes_stale_successes_without_dispatch(self):
        source = self.finding_snapshot(clean=True)
        source["attempt"]["revision"] = self.revision
        self.publish(source)
        self.add_queue()
        prior = dict(state="dispatched", request_id=source["request_id"])
        for expired in (False, True):
            with self.subTest(expired=expired):
                self.receipts[0]["expired"] = expired
                self.reruns.clear()
                for run in self.runs.values():
                    run.update(conclusion="success")
                    target = self.queue if run["event"] == "merge_group" else source["target"]
                    self.stamps[run["id"]] = reviews.evaluation(target, prior, run["id"], run["run_attempt"], source)
                result = self.tick()
                self.assertIn("restore original authenticated" if expired else "sdd:re-review", result)
                self.assertCountEqual(self.reruns, ["70", "71"])
                for run in self.runs.values():
                    run.update(conclusion="failure", run_attempt=run["run_attempt"] + 1)
                self.tick()
                self.assertCountEqual(self.reruns, ["70", "71"])
                self.assertIsNone(self.request)
                self.assertFalse(self.calls)

    def test_missing_reservation_rechecks_live_attempt_before_rerun(self):
        self.publish(self.finding_snapshot(clean=True))
        self.receipts.clear()
        self.add_queue()
        original = self.entries

        def change_attempt(path, key=""):
            rows = original(path, key)
            if path.endswith("a"*40):
                self.runs["a"*40] = dict(rows[0], run_attempt=2)
            return rows

        with patch.object(self, "entries", change_attempt):
            self.tick()
        self.assertEqual(self.reruns, ["71"])
        self.reruns.clear()
        del self.runs["a"*40]
        self.assertIn("fresh PR event", self.tick())
        self.assertEqual(self.reruns, ["71"])
        self.assertFalse(self.calls)

    def test_missing_reservation_restores_verified_history_before_replacement(self):
        from tooling.tests.test_spec_findings import with_mirror

        source = with_mirror(self.finding_snapshot())
        source["attempt"]["revision"] = self.revision
        self.publish(source)
        self.pr["head"]["sha"] = "e"*40
        self.new_run("e"*40, 72)
        self.add_queue()
        reviewed = dict(self.publication["review"], event="reviewed")
        self.publication = None
        self.assertIn("restore original authenticated", self.tick([reviewed]))
        self.assertIsNone(self.request)
        self.assertCountEqual(self.reruns, ["72", "71"])
        self.reruns.clear()
        for run in self.runs.values():
            run["conclusion"] = "failure"
        self.publish(source)
        self.receipts.clear()
        self.assertIn("restore original authenticated", self.tick())
        self.assertIsNone(self.request)
        self.publish(source)
        with patch.dict(self.publication["receipt"], request_id="wrong"):
            self.assertIn("restore original authenticated", self.tick())
        self.assertIsNone(self.request)
        self.assertIn("Unconfirmed reservation", self.tick(lose_write=True))
        self.assertFalse(self.reruns or self.calls)
        self.tick()
        self.assertCountEqual(self.reruns, ["72", "71"])
        self.assertFalse(self.calls)
        record = self.request["outstanding_record"]
        self.assertEqual(record["coverage"], reviews.publication_coverage(source))
        self.assertEqual(record["findings"][0]["mirrors"][0]["root"], 501)
        self.assertEqual(record["findings"][0]["source_target"], source["target"])
        self.assertEqual(self.request["link_record"], record)
        self.assertEqual(list(self.request["open"]), ["R81F1"])
        self.assertIn(source["target"]["head"], self.request["heads"])
        self.observe_failure()
        self.receipts[0]["expired"] = True
        self.assertIn("restore original authenticated", self.tick())
        self.assertFalse(self.calls)
        self.publish(source)
        self.assertIn("Dispatched", self.tick())
        self.tick()
        self.assertEqual(len(self.calls), 1)
        self.assertIn("inputs[review_head]=" + "e"*40, self.calls[0])

    def test_missing_reservation_deduplicates_reviewed_head_and_restores_closures(self):
        from tooling.tests.test_spec_findings import triage_round

        source = self.finding_snapshot()
        source["attempt"]["revision"] = self.revision
        self.publish(source)
        events, (audit, landing) = triage_round(source, "R81F1", "fixed", repo="octo/repo")
        self.evaluations[70, 1] = reviews.evaluation(
            source["target"], dict(state="pending", request_id=source["request_id"]), 70, 1, {})
        reviewed = dict(event="reviewed", id=81, user=source["review"]["user"])
        self.pr["labels"] = [{"name": "sdd:re-review"}]
        retry = dict(event="labeled", id=477, label=self.pr["labels"][0], actor=self.pr["user"])
        with patch.object(reviews, "audit_artifacts", return_value=(audit, landing)):
            self.tick([reviewed, *events])
            self.assertEqual(self.reruns, ["70"])
            self.runs["a"*40]["conclusion"] = "failure"
            self.tick([retry, reviewed, *events])
            self.assertEqual(self.reruns, ["70"])
            self.assertFalse(self.calls)
            self.after_sleep = self.observe_failure
            timeline = [reviewed, *events, retry]
            self.assertIn("Dispatched", self.tick(timeline))
            self.assertEqual(self.request["open"], {})
            self.assertEqual(self.request["outstanding_record"]["closures"][0]["id"], "R81F1")
            self.tick(timeline)
            self.assertEqual(len(self.calls), 1)

    def test_pending_replacement_rechecks_receipt_after_polling_and_restart(self):
        source = self.finding_snapshot()
        source["attempt"]["revision"] = self.revision
        self.publish(source)
        record = reviews.restore_outstanding_record(source, source["request_id"], "https://github.com/octo/repo/pull/14")
        self.request = dict(target=source["target"], request_id=source["request_id"], state="dispatched",
                            revision=self.revision, run_id=1081, run_attempt=1, retry=0, heads=["a"*40],
                            refresh={}, outstanding_record=record, open=reviews.outstanding_open(record))
        self.pr["head"]["sha"] = "e"*40
        self.new_run("e"*40, 72)
        self.add_queue()

        def expire_and_fail():
            self.assertEqual(self.request["state"], "pending")
            self.receipts[0]["expired"] = True
            self.snapshot = dict(self.snapshot, history_incomplete=True, missing_evidence="publication")
            self.observe_failure()

        self.after_sleep = expire_and_fail
        result = self.tick(read_snapshot=lambda *args, **opts: source if opts.get("for_replacement") else self.snapshot)
        self.assertIn("Waiting for completed SDD gates attempts", result)
        self.assertFalse(self.calls)
        self.assertCountEqual(self.reruns, ["72", "71"])
        self.assertIn("restore original authenticated", self.tick())
        self.assertFalse(self.calls)
        pending = deepcopy(self.request)
        self.assertEqual(pending["open"], reviews.outstanding_open(record))
        self.receipts.clear()
        self.assertIn("restore original authenticated", self.tick())
        self.assertEqual(self.request, pending)
        self.assertFalse(self.calls)
        self.publish(source)
        with patch.dict(self.publication["receipt"], request_id="wrong"):
            self.assertIn("restore original authenticated", self.tick())
            self.assertEqual(self.request, pending)
            self.assertFalse(self.calls)
        omitted = reviews.make_outstanding_record(pending["target"], pending["request_id"],
                                                  record["sha256"], {}, record["coverage"])
        with patch.dict(self.request, outstanding_record=omitted, link_record=omitted, open={}, link_open={}):
            self.assertIn("restore original authenticated", self.tick())
            self.assertFalse(self.calls)

        self.snapshot.pop("history_incomplete")
        self.snapshot.pop("missing_evidence")
        self.assertIn("Waiting for completed SDD gates attempts", self.tick())
        self.assertCountEqual(self.reruns, ["72", "71"])
        self.assertFalse(self.calls)
        self.observe_failure()
        self.assertIn("Dispatched", self.tick())
        self.tick()
        self.assertEqual(len(self.calls), 1)
        self.assertIn("inputs[review_head]=" + "e"*40, self.calls[0])

    def test_pending_replacement_requires_live_closure_evidence(self):
        from tooling.tests.test_spec_findings import triage_round

        source = self.finding_snapshot()
        source["attempt"]["revision"] = self.revision
        self.publish(source)
        events, (audit, landing) = triage_round(source, "R81F1", "fixed", repo="octo/repo")
        with patch.object(reviews, "audit_artifacts", return_value=(audit, landing)):
            triage_sweep.read_dispositions(source, events, [], lambda _: True)
            record = reviews.restore_outstanding_record(source, source["request_id"], "https://github.com/octo/repo/pull/14")
            self.assertEqual(len(record["closures"]), 1)
            self.assertFalse(record["findings"])
            self.request = dict(target=source["target"], request_id=source["request_id"], state="dispatched",
                                revision=self.revision, run_id=1081, run_attempt=1, retry=0, heads=["a"*40],
                                refresh={}, outstanding_record=record, open={})
            self.pr["head"]["sha"] = "e"*40
            self.new_run("e"*40, 72)
            self.tick(events, read_snapshot=lambda *args, **opts: source if opts.get("for_replacement") else self.snapshot)
            self.observe_failure()
            pending = deepcopy(self.request)
            self.assertIn("restore original authenticated", self.tick())
            self.assertEqual(self.request, pending)
            self.assertFalse(self.calls)
            self.assertIn("Dispatched", self.tick(events))
            self.assertEqual(len(self.calls), 1)

    def lose_verified_history(self):
        self.add_queue()
        source = self.finding_snapshot(clean=True)
        source["attempt"]["run_id"] = 91
        record = reviews.restore_outstanding_record(source, source["request_id"], "https://github.com/octo/repo/pull/14")
        target = source["target"]
        self.request = dict(target=target, request_id=source["request_id"], state="dispatched",
                            run_id=91, run_attempt=1, retry=0, heads=[target["head"]], refresh={},
                            outstanding_record=record, open={})
        restored = dict(source, outstanding_record=record)
        self.snapshot["history_incomplete"] = True
        for checked, run in zip((target, self.queue), self.runs.values()):
            self.stamps[run["id"]] = reviews.evaluation(checked, self.request, run["id"], 1, restored)
        self.assertIn("current", self.tick(read_snapshot=lambda *args: restored))
        return restored

    def unavailable_publication(self, path):
        if path == "actions/runs/91":
            raise subprocess.CalledProcessError(1, "gh api")
        return CoordinatorTest.api(self, path)

    def test_unavailable_publication_refreshes_verified_successes_once(self):
        restored = self.lose_verified_history()
        with patch.object(self, "api", self.unavailable_publication):
            for _ in range(2):
                result = self.tick()
                self.assertCountEqual(self.reruns, ["70", "71"])
                self.assertIn("restore original authenticated", result)
                self.assertEqual(self.request["outstanding_record"], restored["outstanding_record"])
            self.observe_failure()
            self.tick()
        self.assertCountEqual(self.reruns, ["70", "71"])
        self.assertFalse(self.calls)

    def test_unavailable_publication_skips_ambiguous_attempt_and_changed_reservation(self):
        self.lose_verified_history()
        self.competing.append(dict(self.runs["a"*40], id=72))
        with patch.object(self, "api", self.unavailable_publication):
            self.tick()
            self.assertEqual(self.reruns, ["71"])
            self.competing.clear()

            def replace_request(path, key=""):
                if path.endswith("a"*40):
                    self.request["retry"] = 99
                return CoordinatorTest.entries(self, path, key)

            with patch.object(self, "entries", replace_request):
                self.tick()
        self.assertEqual(self.request["retry"], 99)
        self.assertEqual(self.reruns, ["71"])
        self.assertFalse(self.calls)

    def test_history_loss_refreshes_identifiable_success_despite_unreadable_evaluation(self):
        for run_id in (70, 71):
            with self.subTest(run_id=run_id):
                self.reruns.clear()
                self.unreadable.clear()
                self.lose_verified_history()
                self.unreadable.add(run_id)
                for _ in range(2):
                    self.assertIn("restore original authenticated", self.tick())
                    self.assertCountEqual(self.reruns, ["70", "71"])
                self.assertFalse(self.calls)

    def test_history_loss_does_not_refresh_an_ambiguous_run(self):
        self.lose_verified_history()
        self.competing.append(dict(self.runs["a"*40], id=72))
        self.assertIn("restore original authenticated", self.tick())
        self.assertEqual(self.reruns, ["71"])
        self.assertFalse(self.calls)

    def test_history_loss_refreshes_surviving_success_when_other_run_is_missing(self):
        for missing, survivor in (("a"*40, "71"), ("f"*40, "70")):
            with self.subTest(missing=missing), patch.dict(self.runs):
                self.reruns.clear()
                self.lose_verified_history()
                del self.runs[missing]
                for _ in range(2):
                    result = self.tick()
                    self.assertEqual(self.reruns, [survivor])
                    self.assertIn("restore original authenticated", result)
                    self.assertIn("fresh PR event", result)
                    self.assertIn("queue rebuild", result)
                self.observe_failure()
                self.tick()
                self.assertEqual(self.reruns, [survivor])
                self.assertFalse(self.calls)

    def test_history_loss_does_not_wait_for_active_queue_before_refreshing_pr(self):
        self.lose_verified_history()
        self.runs["f"*40].update(status="in_progress", conclusion=None)
        self.after_sleep = lambda: self.assertEqual(self.reruns, ["70"])
        result = self.tick()
        self.assertIn("queue rebuild", result)
        self.assertEqual(self.clock, 30)
        self.assertEqual(self.reruns, ["70"])
        self.assertFalse(self.calls)

    def test_repeated_history_loss_refreshes_new_successes_once_per_attempt(self):
        restored = self.lose_verified_history()
        target, record = restored["target"], restored["outstanding_record"]
        self.assertIn("restore original authenticated", self.tick())
        self.tick()
        self.observe_failure()
        self.tick()
        self.stamps.clear()
        self.tick()
        self.assertCountEqual(self.reruns, ["70", "71"])

        for checked, run in zip((target, self.queue), self.runs.values()):
            run.update(run_attempt=3, conclusion="success")
            self.stamps[run["id"]] = reviews.evaluation(checked, self.request, run["id"], 3, restored)
        self.assertIn("current", self.tick(read_snapshot=lambda *args: restored))
        self.assertIn("restore original authenticated", self.tick())
        self.tick()
        self.assertCountEqual(self.reruns, ["70", "71"] * 2)
        self.assertEqual(self.request["outstanding_record"], record)
        self.assertFalse(self.calls)

    def test_reserved_refresh_rechecks_attempt_and_queue_before_rerun(self):
        self.add_queue()
        self.tick()
        self.reruns.clear()
        self.runs["a"*40]["run_attempt"] = 2
        original = self.entries

        def change_attempt(path, key=""):
            rows = original(path, key)
            if path.endswith("a"*40):
                self.runs["a"*40] = dict(rows[0], run_attempt=3)
            return rows

        with patch.object(self, "entries", change_attempt):
            self.tick()
        self.assertFalse(self.reruns)
        def drop_queue(path, key=""):
            if path.endswith("f"*40):
                self.queue = None
            return original(path, key)

        with patch.object(self, "entries", drop_queue):
            self.tick()
        self.assertFalse(self.reruns or self.calls)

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


class ReadinessReplayTest(readiness_tests.SweepFixture):
    """Replay both orders of admission to the PR queue with real ready and CI reservations."""

    def setUp(self):
        super().setUp()
        self.dispatches = []
        self.receipt = {"workflow_run_id": 41}
        clock = self.enterContext(patch.object(readiness_tests.readiness_github, "datetime"))
        clock.now.return_value.strftime.return_value = "2026-12-10T11:00:32Z"
        self.enterContext(patch.object(self.api, "_revision", return_value=None))
        self.queued = {
            "id": 41, "workflow_id": 40, "path": ".github/workflows/ci.yml", "event": "workflow_dispatch",
            "head_sha": self.pr["head"]["sha"], "head_branch": self.pr["head"]["ref"], "pull_requests": [],
            "repository": self.pr["base"]["repo"], "head_repository": self.pr["head"]["repo"],
            "created_at": "2026-12-10T11:00:31Z", "status": "queued", "conclusion": None,
        }

    def ready(self):
        response = super().ready()
        self.timeline[-1]["created_at"] = "2026-12-10T11:00:30Z"
        return response

    def request(self, args, *, timeout):
        path = args[-1].removeprefix(f"repos/{readiness_tests.REPO}/").split("?")[0]
        workflows = {"ci.yml": 40, "sdd-spec-review.lock.yml": 20, "sdd-gates.yml": 30}
        filename = path.removeprefix("actions/workflows/")
        if filename in workflows:
            return json.dumps({"id": workflows[filename], "path": f".github/workflows/{filename}", "state": "active"})
        if path == f"commits/{self.queued['head_sha']}/pulls":
            return json.dumps([[self.pr]])
        if (path == "actions/runs" and "head_sha=" in args[-1]
                or path in {f"actions/workflows/{number}/runs" for number in workflows.values()}):
            return json.dumps([{"total_count": 0, "workflow_runs": []}])
        if args[1:4] == ["--method", "POST", f"repos/{readiness_tests.REPO}/actions/workflows/ci.yml/dispatches"]:
            self.assertEqual(self.store.existing().attempts[-1].result, "reserved")
            self.dispatches.append(args)
            return json.dumps(self.receipt)
        if path == "actions/runs/41":
            return json.dumps(self.queued)
        return super().request(args, timeout=timeout)

    def replay(self, *, recovery_first):
        self.start_watch()
        self.sweep()
        self.sweep()
        self.assertEqual(len(self.watches), 1)
        self.assertFalse(self.writes or self.dispatches)
        self.finish_watch()
        self.timeline.append(self.timeline[-1].copy())
        self.assertTrue(self.observe())
        if recovery_first:
            self.sweep()
        self.resume_watch()
        self.assertFalse(self.pr["draft"])
        self.assertIn("**Code review**: pending", self.pr["body"])
        self.reviews.append({"id": 71, "commit_id": self.pr["head"]["sha"], "state": "COMMENTED",
                             "submitted_at": "2026-12-10T11:00:31Z",
                             "user": {"type": "Bot", "login": "copilot-pull-request-reviewer[bot]"}})
        before = self.store.existing(), self.pr["body"]
        self.resume_watch()
        self.assertEqual((self.store.existing(), self.pr["body"]), before)
        self.sweep()
        self.assertEqual((len(self.watches), len(self.writes), len(self.dispatches)), (1, 1, 1))
        self.assertEqual([c["id"] for c in self.comments], [90])
        ready, ci = self.store.existing().attempts
        self.assertEqual((ready.operation, ready.run_id, ready.result),
                         ("ready", 12 if recovery_first else 501, "confirmed"))
        self.assertEqual((ci.operation, ci.workflow_run_id), ("dispatch", self.receipt.get("workflow_run_id")))
        for text in (self.pr["body"], self.comments[0]["body"]):
            self.assertIn("**Ready**", text)
            self.assertNotIn("author activity", text)
            self.assertIn("**Code review**: started", text)
            self.assertIn("#pullrequestreview-71", text)
            self.assertIn("**Spec review**: pending", text)
            if self.receipt:
                self.assertIn("**Full validation**: pending", text)
            else:
                self.assertIn("**Full validation**: suppressed", text)
                self.assertIn("Reconcile manually; do not resend", text)

    def test_targeted_return_then_duplicate_and_recovery(self):
        self.replay(recovery_first=False)

    def test_recovery_overtakes_delayed_return(self):
        self.replay(recovery_first=True)

    def test_ordinary_recovery_cannot_resend_unconfirmed_ci_dispatch(self):
        self.receipt = {}
        self.replay(recovery_first=False)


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

    def test_readiness_observation_is_read_only_and_returns_only_to_the_locked_writer(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        wait, rest = workflow.split("\n  observe:\n")
        observe, rest = rest.split("\n  resolve:\n")
        resolve, rest = rest.split("\n  recover:\n")
        recover, writer = rest.split("\n  sweep:\n")
        for job in (wait.split("\njobs:")[1], resolve, recover):
            self.assertIn("!inputs.readiness", job.split("    runs-on:")[0])
        for guard in ("github.event_name == 'workflow_dispatch'", "github.run_attempt == 1",
                      "!inputs.wait && !inputs.handoff && !inputs.requested_at", "inputs.readiness",
                      "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)",
                      "timeout-minutes: 7", "persist-credentials: false", "ref: ${{ github.sha }}",
                      "CHECKOUT_SHA: ${{ steps.trusted.outputs.commit }}", "run: python3 tooling/ci/readiness_wait.py"):
            self.assertIn(guard, observe)
        for forbidden in (": write", "secrets.", "concurrency:", "RELAY_TOKEN"):
            self.assertNotIn(forbidden, observe)
        admission = " ".join(writer.split("    runs-on:")[0].split())
        self.assertIn("needs.observe.result == 'success' && needs.observe.outputs.idle == 'true'", admission)
        self.assertIn("!inputs.readiness", admission)
        before, after = writer.split("run: python3 tooling/ci/readiness_github.py")
        self.assertIn("READINESS: ${{ inputs.readiness }}", before)
        self.assertIn("if: ${{ !inputs.readiness }}", after)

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
        self.assertIn("needs: [wait, resolve, observe]", writer)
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
        # The sweep's writer, CI recovery, which shares sdd-code-review-pr-<N> with review triage, and the fork refresh.
        self.assertEqual(re.findall(r"^\s*queue: (.*)$", workflow, re.M), ["max"] * 3)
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


# The #204 control is the policy after #172, not replay()'s c698dfee baseline.
CONTROL_WORKFLOWS = ("CI", "SDD gates", "SDD review triage")
CONTROL_QUEUE = "gh-readonly-queue/**"


@dataclass(frozen=True)
class Completion:
    """An upstream result can exist without a delivery, or have several."""
    second: int
    event: str
    producer: str | None
    head: str | None
    branch: str | None = None
    trigger: str | None = None
    run_id: int | None = None
    attempt: int | None = None
    conclusion: str | None = None

    def subscribed(self):
        return self.event == "check_run" or (
            self.event == "workflow_run" and self.producer in CONTROL_WORKFLOWS
            and not fnmatchcase(self.branch or "", CONTROL_QUEUE))

    def admitted(self):
        if not self.head:
            return False
        if self.event == "workflow_run":
            return self.trigger != "merge_group"
        return (self.producer != "github-actions"
                and not (self.branch or "").startswith("gh-readonly-queue/"))


@dataclass(frozen=True)
class Delivery:
    occurrence: int
    second: int
    result: Completion
    pr_hints: tuple[int, ...] | None = None
    cancelled_before_lookup: bool = False


@dataclass(frozen=True)
class Workload:
    case: str
    cutoff: int
    results: tuple[Completion, ...]
    deliveries: tuple[Delivery, ...]
    expected_actions: tuple[tuple[int, str], ...]
    enabled: bool = True
    policy_revision: str = field(default="9ec4833ce9b12bfc29df7a6343f999a784c06e1e", init=False)

    def __post_init__(self):
        if len({d.occurrence for d in self.deliveries}) != len(self.deliveries):
            raise ValueError("Each delivery needs a unique occurrence")
        for d in self.deliveries:
            if d.result not in self.results or d.second < d.result.second:
                raise ValueError("Delivery must follow an upstream result in the workload")


@dataclass(frozen=True)
class CompletionTrace:
    workload: Workload
    results: tuple[Completion, ...]
    created: tuple[Delivery, ...]
    skipped: frozenset[int] = frozenset()

    def visible_at(self, second):
        return tuple(result for result in self.results if result.second <= second)

    @property
    def observations(self):
        """Evidence at admission, before queueing or any later writer reads."""
        return tuple((d, self.visible_at(d.second)) for d in self.created
                     if self.workload.enabled and d.result.admitted() and not d.cancelled_before_lookup
                     and d.occurrence not in self.skipped)


def paired_replay(workload, suppress=lambda delivery: False):
    """Share only immutable inputs. Suppression never removes a fact from the clock."""
    results = tuple(sorted((r for r in workload.results if r.second <= workload.cutoff), key=lambda r: r.second))
    deliveries = sorted(workload.deliveries, key=lambda d: (d.second, d.occurrence))
    created = tuple(d for d in deliveries if d.second <= workload.cutoff and d.result.subscribed())
    return (CompletionTrace(workload, results, created),
            CompletionTrace(workload, results, tuple(d for d in created if not suppress(d))))


def workflow_trace(workload):
    """Read deployed subscriptions and grouping guards, independently of the control constants."""
    workflow = WORKFLOW.read_text(encoding="utf-8")
    created, skipped = [], set()
    for d in sorted(workload.deliveries, key=lambda item: (item.second, item.occurrence)):
        r = d.result
        if d.second > workload.cutoff or f"\n  {r.event}:\n" not in workflow:
            continue
        if r.event == "workflow_run" and not workflow_subscribed(r.producer, r.branch or ""):
            continue
        created.append(d)
        key = activity_key({
            "vars.AGENTIC_WORKFLOWS": "on" if workload.enabled else "off",
            "github.event_name": r.event, "github.run_id": d.occurrence,
            f"github.event.{r.event}.head_sha": r.head,
            "github.event.workflow_run.event": r.trigger,
            "github.event.check_run.app.slug": r.producer,
            "github.event.check_run.check_suite.head_branch": r.branch or "",
        })
        if key == ("run", d.occurrence):
            skipped.add(d.occurrence)
        elif key != ("head", r.head):
            raise AssertionError(f"Unexpected completion group: {key}")
    results = tuple(sorted((r for r in workload.results if r.second <= workload.cutoff), key=lambda r: r.second))
    return CompletionTrace(workload, results, tuple(created), frozenset(skipped))


class PairedReplayTest(unittest.TestCase):
    def test_suppress_only_the_notification_not_the_upstream_result(self):
        ci = Completion(2, "workflow_run", "CI", HEAD, run_id=41, attempt=2, conclusion="failure")
        gates = Completion(7, "workflow_run", "SDD gates", HEAD, run_id=42, attempt=1, conclusion="success")
        first = Delivery(1, 4, ci, pr_hints=())
        second = Delivery(2, 8, gates, pr_hints=(14,))
        case = Workload("shared head", 10, (ci, gates), (first, second), ((14, "decision A"),))
        control, variant = paired_replay(case, suppress=lambda d: d == first)
        repeat, unchanged = paired_replay(case)
        self.assertEqual(control, repeat)
        self.assertEqual(control, unchanged)
        self.assertEqual(control.created, (first, second))
        self.assertEqual(variant.created, (second,))
        self.assertEqual(control.observations, ((first, (ci,)), (second, (ci, gates))))
        self.assertEqual(variant.observations, ((second, (ci, gates)),))
        for trace in (control, variant):
            self.assertEqual(trace.workload.policy_revision, "9ec4833ce9b12bfc29df7a6343f999a784c06e1e")
            self.assertEqual(trace.workload.expected_actions, ((14, "decision A"),))
            self.assertEqual(trace.visible_at(1), ())
            self.assertEqual(trace.visible_at(2), (ci,))
            self.assertEqual(trace.visible_at(6), (ci,))
            self.assertEqual(trace.visible_at(7), (ci, gates))
            self.assertEqual([(r.run_id, r.attempt) for r in trace.results], [(41, 2), (42, 1)])

    def test_occurrences_order_and_cutoff_are_independent_of_run_metadata(self):
        check = Completion(1, "check_run", None, HEAD)
        late = Completion(6, "workflow_run", "CI", HEAD)
        first, duplicate = Delivery(1, 3, check), Delivery(2, 3, check)
        case = Workload("redelivery", 3, (check, late), (duplicate, Delivery(3, 7, late), first), ())
        control, variant = paired_replay(case, suppress=lambda d: d.occurrence == 1)
        self.assertEqual(control.created, (first, duplicate))
        self.assertEqual(variant.created, (duplicate,))
        self.assertEqual(variant.observations, ((duplicate, (check,)),))
        self.assertEqual(variant.visible_at(7), (check,))
        self.assertEqual((check.run_id, check.attempt, duplicate.pr_hints), (None, None, None))
        with self.assertRaisesRegex(ValueError, "occurrence"):
            paired_replay(Workload("ambiguous", 3, (check,), (first, first), ()))
        with self.assertRaisesRegex(ValueError, "upstream"):
            paired_replay(Workload("premature", 3, (late,), (Delivery(1, 2, late),), ()))

    def test_control_matches_completion_subscriptions_and_admission(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        block = workflow.split("\n  workflow_run:\n")[1].split("\n  workflow_dispatch:")[0]
        entries = [line.strip() for line in block.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        self.assertEqual(entries, [f"workflows: [{', '.join(CONTROL_WORKFLOWS)}]", "types: [completed]",
                                   "branches-ignore:", f'- "{CONTROL_QUEUE}"', "check_run:", "types: [completed]"])
        # Verify the resolver uses the same completion guards exercised by activity_key below.
        resolve = workflow.split("\n  resolve:\n")[1].split("    if: >-")[1].split("    runs-on:")[0]
        lookup = " ".join(resolve.split()).split(" || ")
        group = workflow.split("\nconcurrency:\n")[1].split("\njobs:")[0]
        clauses = " ".join(group.split("${{", 1)[1].split()).split(" || ")
        enabled_guard = "vars.AGENTIC_WORKFLOWS == 'on' && "
        self.assertEqual(lookup[0], enabled_guard + "!cancelled() && ( github.event_name == 'schedule'")
        self.assertEqual([clause.split(" && format(")[0] for clause in clauses[:2]],
                         [enabled_guard + guard[1:-1] for guard in lookup[1:3]])
        for result, created, admitted in (
            (Completion(0, "workflow_run", "CI", HEAD), True, True),
            (Completion(0, "workflow_run", "SDD gates", HEAD), True, True),
            (Completion(0, "workflow_run", "SDD review triage", HEAD), True, True),
            (Completion(0, "workflow_run", "Other", HEAD), False, False),
            (Completion(0, "workflow_run", "CI", HEAD, branch=QUEUE_BRANCH), False, False),
            (Completion(0, "workflow_run", "CI", HEAD, trigger="merge_group"), True, False),
            (Completion(0, "workflow_run", "CI", None), True, False),
            (Completion(0, "check_run", "github-actions", HEAD), True, False),
            (Completion(0, "check_run", "external", HEAD, branch=QUEUE_BRANCH), True, False),
            (Completion(0, "check_run", "external", None), True, False),
            (Completion(0, "check_run", "external", HEAD), True, True),
            (Completion(0, "check_run", None, HEAD), True, True),
        ):
            for enabled in (True, False):
                with self.subTest(result=result, enabled=enabled):
                    delivery = Delivery(1, 0, result)
                    case = Workload("admission", 0, (result,), (delivery,), (), enabled=enabled)
                    control, _ = paired_replay(case)
                    self.assertEqual(bool(control.created), created)
                    self.assertEqual(bool(control.observations), enabled and admitted)
                    integrated = workflow_trace(case)
                    self.assertEqual(integrated.created, control.created)
                    self.assertEqual(integrated.skipped, {1} if created and not control.observations else set())


class SweepRequests:
    """Mock gh_text for sweep calls only. Each slurped page is a separate request."""
    def __init__(self, responses):
        self.responses = iter(responses)
        self.count = 0

    def __call__(self, args, *, timeout=None):
        response = next(self.responses)
        self.count += 1
        if isinstance(response, Exception):
            raise response
        if "--paginate" in args:
            self.count += max(0, len(response) - 1)
        return json.dumps(response)


@dataclass(frozen=True)
class Execution:
    """One synthetic sweep job. The delivery occurrence identifies the sweep, not its upstream run."""
    run_id: int
    job: str
    state: str = "completed"
    pr: int | None = None
    attempt: int = 1
    allocation: int | None = None
    completed: int | None = None
    requests: int | None = None

    def state_at(self, cutoff):
        if self.allocation is not None and self.allocation > cutoff:
            return "queued"
        if self.completed is not None and self.completed > cutoff:
            if self.allocation is not None:
                return "running"
            return "queued" if self.state == "cancelled_before" else "unknown"
        if self.state == "cancelled":
            return "cancelled_unknown" if self.allocation is None else "cancelled_after"
        return self.state


NON_STARTS = {"skipped", "replaced", "held", "queued", "cancelled_before"}
JOB_STATES = NON_STARTS | {"completed", "cancelled_unknown", "cancelled_after", "running", "unknown"}
JOB_METRICS = JOB_STATES | {"cancelled", "executed", "starts", "seconds", "requests"}


@dataclass
class Accounting:
    workload: Workload
    counts: Counter = field(default_factory=Counter)
    starts_by_job: Counter = field(default_factory=Counter)
    gaps: set[str] = field(default_factory=set)

    @property
    def denominator(self):
        return sum(d.second <= self.workload.cutoff for d in self.workload.deliveries)

    def total(self, metric):
        if metric != "created" and metric not in JOB_METRICS:
            raise KeyError(metric)
        return None if metric in self.gaps else self.counts[metric]

    def rate(self, metric):
        total = self.total(metric)
        return total / self.denominator if total is not None and self.denominator else None

    def saving(self, other, metric):
        if self.workload != other.workload:
            raise ValueError("Savings require the same original workload")
        left, right = self.total(metric), other.total(metric)
        return left - right if left is not None and right is not None else None


def account(trace, jobs):
    """Count sweep work only. jobs supplies each admitted run's evidence as of the cutoff."""
    result = Accounting(trace.workload)
    counts = result.counts
    counts["created"] = len(trace.created)
    for delivery in trace.created:
        if not trace.workload.enabled or not delivery.result.admitted() or delivery.occurrence in trace.skipped:
            counts["skipped"] += 1  # Resolve skipped; the workflow still exists.
            continue
        if delivery.cancelled_before_lookup:
            counts["cancelled_before"] += 1
            counts["cancelled"] += 1
            continue
        seen = set()
        started = uncertain = False
        for row in jobs(delivery):
            key = (row.attempt, row.job, row.pr)
            if row.run_id != delivery.occurrence or key in seen:
                raise ValueError("Unlinked or duplicate sweep job")
            seen.add(key)
            state = row.state_at(trace.workload.cutoff)
            if state not in JOB_STATES:
                raise ValueError("Unknown sweep job state")
            counts[state] += 1
            if state.startswith("cancelled_"):
                counts["cancelled"] += 1
            if state == "cancelled_unknown":
                result.gaps.update(("cancelled_before", "cancelled_after"))
            if state == "unknown":
                result.gaps.update(("queued", "running"))
            if state in NON_STARTS:
                continue
            if row.allocation is None:
                uncertain = True
                result.gaps.update(("starts", "seconds", "requests"))
                continue
            if row.allocation < delivery.second:
                raise ValueError("Allocation outside the observed run")
            started = True
            counts["starts"] += 1
            result.starts_by_job[row.job] += 1
            if row.requests is None or (row.completed is not None and row.completed > trace.workload.cutoff):
                result.gaps.add("requests")
            else:
                counts["requests"] += row.requests
            if state == "running" or row.completed is None:
                result.gaps.add("seconds")
            elif row.completed < row.allocation:
                raise ValueError("Completion precedes allocation")
            else:
                counts["seconds"] += row.completed - row.allocation
        if not seen:
            result.gaps.update(JOB_METRICS)
        elif started:
            counts["executed"] += 1
        elif uncertain:
            result.gaps.add("executed")
    return result


class AccountingTest(unittest.TestCase):
    def traces(self, count, suppress=lambda d: False):
        check = Completion(0, "check_run", "external", HEAD)
        deliveries = tuple(Delivery(i, i, check) for i in range(1, count + 1))
        return paired_replay(Workload("accounting", 30, (check,), deliveries, ()), suppress)

    def test_paired_totals_keep_attempts_and_pr_jobs_but_not_extra_creations(self):
        control, variant = self.traces(2, lambda d: d.occurrence == 1)

        def jobs(d):
            yield Execution(d.occurrence, "resolve", allocation=2, completed=5, requests=1)
            if d.occurrence == 1:
                yield Execution(1, "writer", pr=14, allocation=5, completed=9, requests=2)
                yield Execution(1, "writer", pr=15, allocation=5, completed=9, requests=1)
                yield Execution(1, "writer", pr=14, attempt=2, allocation=10, completed=12, requests=1)

        before, after = account(control, jobs), account(variant, jobs)
        self.assertEqual((before.denominator, after.denominator), (2, 2))
        for metric, left, right in (("created", 2, 1), ("executed", 2, 1), ("starts", 5, 1),
                                    ("seconds", 16, 3), ("requests", 6, 1)):
            with self.subTest(metric=metric):
                self.assertEqual((before.total(metric), after.total(metric)), (left, right))
                self.assertEqual((before.rate(metric), after.rate(metric)), (left / 2, right / 2))
                self.assertEqual(before.saving(after, metric), left - right)
                self.assertEqual(after.saving(before, metric), right - left)
        self.assertEqual(before.starts_by_job, {"resolve": 2, "writer": 3})
        with self.assertRaisesRegex(ValueError, "workload"):
            before.saving(account(self.traces(1)[0], jobs), "starts")

    def test_non_creation_skip_replacement_hold_and_cancellations(self):
        queue = Completion(0, "workflow_run", "CI", HEAD, branch=QUEUE_BRANCH)
        actions = Completion(0, "check_run", "github-actions", HEAD)
        check = Completion(0, "check_run", "external", HEAD)
        deliveries = tuple(Delivery(i, 0, r) for i, r in enumerate((queue, actions) + (check,) * 6))
        control, _ = paired_replay(Workload("states", 10, (queue, actions, check), deliveries, ()))
        rows = {2: Execution(2, "resolve", "replaced"),
                3: Execution(3, "resolve", "held"),
                4: Execution(4, "resolve", "queued"),
                5: Execution(5, "resolve", "cancelled_before"),
                6: Execution(6, "resolve", "cancelled", allocation=6, completed=9, requests=1),
                7: Execution(7, "resolve", allocation=7, completed=7, requests=0)}
        counts = account(control, lambda d: [rows[d.occurrence]])
        self.assertEqual((counts.denominator, counts.total("created"), counts.total("executed")), (8, 7, 2))
        self.assertEqual((counts.total("starts"), counts.total("seconds"), counts.total("requests")), (2, 3, 1))
        self.assertEqual(counts.total("cancelled"), 2)
        for state in ("skipped", "replaced", "held", "queued", "cancelled_before", "cancelled_after"):
            self.assertEqual(counts.total(state), 1, state)

    def test_missing_evidence_blocks_only_unsupported_rates_and_savings(self):
        control, removed = self.traces(1, lambda d: True)
        empty = account(removed, self.fail)
        unknown = account(control, lambda d: [Execution(1, "resolve", "cancelled")])
        self.assertEqual(unknown.total("cancelled_unknown"), 1)
        self.assertEqual(unknown.total("cancelled"), 1)
        self.assertIsNone(unknown.total("cancelled_before"))
        self.assertIsNone(unknown.total("cancelled_after"))
        self.assertEqual(unknown.total("created"), 1)
        for metric in ("executed", "starts", "seconds", "requests"):
            self.assertIsNone(unknown.total(metric))
            self.assertIsNone(unknown.rate(metric))
            self.assertIsNone(unknown.saving(empty, metric))
            self.assertEqual(empty.total(metric), 0)
        running = account(control, lambda d: [Execution(1, "resolve", "running", allocation=3)])
        self.assertEqual(running.total("starts"), 1)
        self.assertIsNone(running.total("seconds"))
        self.assertIsNone(running.total("requests"))
        missing = account(control, lambda d: [])
        self.assertEqual(missing.total("created"), 1)
        for metric in ("starts", "skipped", "cancelled", "held"):
            self.assertIsNone(missing.total(metric))
        self.assertIsNone(account(self.traces(0)[0], self.fail).rate("starts"))

    def test_unlinked_or_duplicate_rows_do_not_inflate_costs(self):
        control, _ = self.traces(1)
        row = Execution(1, "resolve", allocation=1, completed=2, requests=1)
        for rows in ([row, row], [Execution(2, "resolve")]):
            with self.assertRaisesRegex(ValueError, "sweep job"):
                account(control, lambda d: rows)

    def test_cancelled_after_cutoff_is_still_running_at_observation(self):
        control, _ = self.traces(31)
        counts = account(control, lambda d: [Execution(d.occurrence, "resolve", "cancelled",
                                                     allocation=d.second, completed=31)])
        self.assertEqual((counts.denominator, counts.total("created"), counts.total("running")), (30, 30, 30))
        self.assertEqual(counts.total("cancelled_after"), 0)
        self.assertEqual(counts.total("cancelled"), 0)
        self.assertIsNone(counts.total("seconds"))

    def test_only_mocked_sweep_requests_count_including_failed_poll_and_pages(self):
        since = "2026-12-17T09:00:00Z"
        run = {"id": 3, "created_at": since, "display_title": "SDD review triage: PR #14"}
        api = SweepRequests([subprocess.CalledProcessError(1, "gh"),
                             [{"workflow_runs": []}, {"workflow_runs": [run]}]])
        with patch.object(triage_sweep, "gh_text", side_effect=api):
            self.assertTrue(triage_sweep.wait_until_dispatched(
                lambda: triage_sweep.fetch_dispatched_triage_runs("example/repo", since),
                14, since, set(), lambda delay: None))
        self.assertEqual(api.count, 3)
        control, _ = self.traces(1)
        counts = account(control, lambda d: [Execution(1, "writer", pr=14, allocation=2, completed=9,
                                                      requests=api.count)])
        self.assertEqual(counts.total("requests"), 3)
        self.assertEqual(counts.rate("requests"), 3)
        self.assertEqual(api.count, 3)


@dataclass(frozen=True)
class Obligation:
    pr: int
    head: str
    kind: str
    origin: str | None
    eligible: int
    deadline: int | None = None
    repo: str = "example/repo"


@dataclass(frozen=True)
class Outcome:
    obligation: Obligation
    at: int | None
    dispatch: str | None
    queue: int = 0
    failed: bool = False
    delivery: int | None = None


@dataclass
class Actions:
    delays: dict = field(default_factory=dict)
    dispatches: set = field(default_factory=set)
    failed: set = field(default_factory=set)
    duplicates: set = field(default_factory=set)
    missed: set = field(default_factory=set)
    unknown: set = field(default_factory=set)
    invalid: set = field(default_factory=set)

    @property
    def safe(self):
        return not (self.duplicates or self.missed or self.unknown or self.invalid)

    def extra(self, control):
        return {o: self.delays[o] - control.delays[o] for o in self.delays.keys() & control.delays.keys()}

    def late(self, control):
        return {o for o, extra in self.extra(control).items() if o.deadline is None and extra > 60}


def partially_matches(incomplete, obligation):
    """Missing origin or head is unknown, not a mismatch; an explicit different value still differs."""
    return replace(incomplete, origin=incomplete.origin or obligation.origin,
                   head=incomplete.head or obligation.head) == obligation


def match_actions(expected, outcomes, cutoff, *, complete=True):
    """Match effects, not notifications. One dispatch can cover several replies."""
    actions = Actions()
    expected = set(expected)
    seen = set()
    for result in outcomes:
        o, at, dispatch = result.obligation, result.at, result.dispatch
        if not o.origin or not o.head or not dispatch or at is None or at > cutoff:
            actions.unknown.add(o)
            continue
        if (o, dispatch) in seen:
            continue
        seen.add((o, dispatch))
        if result.failed:
            actions.failed.add(dispatch)
            continue
        actions.dispatches.add(dispatch)
        elapsed = at - result.queue
        if o not in expected or elapsed < o.eligible or (o.deadline is not None and elapsed > o.deadline):
            actions.invalid.add(o)
        elif o in actions.delays:
            actions.duplicates.add(dispatch)
        else:
            actions.delays[o] = elapsed - o.eligible
    for o in expected - actions.delays.keys() - actions.unknown:
        if (not complete or not o.origin or o.eligible > cutoff
                or any(partially_matches(u, o) for u in actions.unknown)):
            actions.unknown.add(o)
        else:
            actions.missed.add(o)
    return actions


class ActionTimingTest(unittest.TestCase):
    def test_distinct_replies_redelivery_batch_and_failed_attempt(self):
        a, b = (Obligation(14, HEAD, "reply", key, 1) for key in ("reply-A", "reply-B"))
        first = Outcome(a, 3, "dispatch-A", delivery=1)
        second = Outcome(b, 4, "dispatch-B", delivery=2)
        actions = match_actions((a, b), [first, second, replace(first, delivery=3)], cutoff=10)
        self.assertEqual(actions.delays, {a: 2, b: 3})
        self.assertEqual(actions.dispatches, {"dispatch-A", "dispatch-B"})
        self.assertTrue(actions.safe)
        batch = match_actions((a, b), [Outcome(a, 2, "failed", failed=True), first,
                                       replace(first, obligation=b)], cutoff=10)
        self.assertEqual(batch.dispatches, {"dispatch-A"})
        self.assertEqual(batch.failed, {"failed"})
        self.assertTrue(batch.safe)
        duplicate = match_actions((a, b), [first, second, replace(first, dispatch="extra")], cutoff=10)
        self.assertEqual(duplicate.duplicates, {"extra"})
        self.assertFalse(duplicate.safe)

    def test_per_action_limit_not_median_and_no_deadline_grace(self):
        expected = tuple(Obligation(14, HEAD, "reply", str(i), 10) for i in range(3))
        a, b, c = expected
        control = match_actions(expected, [Outcome(o, 30, o.origin) for o in expected], cutoff=200)
        for extra in (60, 61):
            candidate = match_actions(expected, [Outcome(a, 30 + extra + 40, "a", queue=40),
                                                  Outcome(b, 11, "b"), Outcome(c, 12, "c")], cutoff=200)
            self.assertLess(median(candidate.delays.values()), median(control.delays.values()))
            self.assertEqual(candidate.extra(control)[a], extra)
            self.assertEqual(candidate.late(control), {a} if extra > 60 else set())
        fixed = replace(a, deadline=30)
        for at in (9, 30, 31):
            result = match_actions((fixed,), [Outcome(fixed, at, "a")], cutoff=50)
            self.assertEqual(result.safe, at == 30)

    def test_incomplete_is_not_a_miss_and_wrong_revision_never_matches(self):
        action = Obligation(14, HEAD, "review", "review-A", 1)
        for outcome in (Outcome(action, None, "x"), Outcome(action, 2, None),
                        Outcome(replace(action, origin=None), 2, "x"), Outcome(replace(action, head=""), 2, "x"),
                        Outcome(replace(action, origin=None, head=""), 2, "x"), Outcome(action, 21, "x")):
            result = match_actions((action,), [outcome], cutoff=20)
            self.assertFalse(result.safe)
            self.assertFalse(result.missed)
            self.assertTrue(result.unknown)
        self.assertEqual(match_actions((action,), [], cutoff=20, complete=False).unknown, {action})
        stale = Outcome(replace(action, head="b" * 40), 2, "x")
        result = match_actions((action,), [stale], cutoff=20)
        self.assertEqual(result.missed, {action})
        self.assertEqual(result.invalid, {stale.obligation})
        unattributed = Outcome(replace(action, origin=None, head="b" * 40), 2, "x")
        self.assertEqual(match_actions((action,), [unattributed], cutoff=20).missed, {action})


SOURCES = ("external", *CONTROL_WORKFLOWS)
REPO = "example/repo"


def pull(number, *, head=HEAD, repo=REPO, state="open"):
    return {"number": number, "state": state, "draft": False,
            "head": {"sha": head, "ref": "feature", "repo": {"full_name": repo}},
            "base": {"repo": {"full_name": REPO}}, "user": {"login": "owner", "type": "User"}}


def completion_pair(source, substitute="absent", *, at=2, cutoff=20, conclusion="success", gap=5):
    """The substitute result exists even if its notification never arrives."""
    def result(name, second):
        event = "check_run" if name == "external" else "workflow_run"
        return Completion(second, event, name, HEAD, conclusion=conclusion)

    first = result(source, at)
    alternative = "CI" if source == "external" else "external"
    other = result(source if substitute == "same-source" else alternative, at + gap)
    deliveries = (Delivery(1, at, first),)
    if substitute != "absent":
        deliveries += (Delivery(2, other.second, other, cancelled_before_lookup=substitute == "cancelled"),)
    case = Workload(f"{source}/{substitute}", cutoff, (first, other), deliveries, ())
    return paired_replay(case, lambda d: d.result.producer == source)


def head_runs(observations, busy_until):
    """Same-head runs: one stays active while its writers wait for the lock; the newest pending replaces older ones."""
    survivors, state = [], {}
    for delivery, _ in observations:
        head, now = delivery.result.head, delivery.second
        end, pending = state.get(head, (None, None))
        if pending and end <= now:
            survivors.append((pending, end))
            end, pending = max(busy_until, end), None
        if end is None or end <= now:
            survivors.append((delivery, now))
            end = max(busy_until, now)
        else:
            pending = delivery
        state[head] = end, pending
    survivors += [(pending, end) for end, pending in state.values() if pending]
    return survivors


def discover_actions(trace, pages, live, expected, busy_until=0):
    """Every surviving run's PR writer queues behind the active writer and re-checks under its lock."""
    writers = []
    for delivery, start in head_runs(trace.observations, busy_until):
        head = delivery.result.head
        with patch.object(triage_sweep, "gh_text", side_effect=SweepRequests([pages])) as read:
            try:
                numbers = triage_sweep.resolve_numbers(REPO, "", head)
            except subprocess.CalledProcessError:
                continue
            read.assert_called_once_with(
                ["api", "--paginate", "--slurp", f"repos/{REPO}/commits/{head}/pulls?per_page=100"], timeout=None)
        writers += [(number, max(busy_until, start), delivery) for number in sorted(set(numbers))]

    outcomes = []
    published = set()
    for number, at, delivery in writers:
        pr = next(p for page in pages for p in page if p["number"] == number)
        with patch.object(triage_sweep, "gh_text", side_effect=SweepRequests([live[number]])):
            if triage_sweep.target_blocker(REPO, pr):
                continue
        action, _ = publication((number, "held"), number in published)
        if action == "dispatch":
            published.add(number)
            review = Obligation(number, pr["head"]["sha"], "review", "held", 1)
            outcomes.append(Outcome(review, at, f"{delivery.occurrence}:{number}", delivery=delivery.occurrence))
    return match_actions(expected, outcomes, trace.workload.cutoff)


class DiscoveryReplayTest(unittest.TestCase):
    def setUp(self):
        self.pages = [[pull(14), pull(15, repo="fork/repo"), pull(16, state="closed")],
                      [pull(14), pull(17), pull(18, head="b" * 40), pull(19)]]
        self.live = {14: pull(14), 17: pull(17), 19: pull(19, head="c" * 40)}
        self.expected = tuple(Obligation(n, HEAD, "review", "held", 1) for n in (14, 17))

    def test_all_pages_not_hints_and_no_stale_writes(self):
        for conclusion in ("success", "failure"):
            for hints in (None, (), (0, -1), (15, 18)):
                check = Completion(1, "check_run", "external", HEAD, conclusion=conclusion)
                case = Workload("external", 20, (check,), (Delivery(1, 2, check, hints),), ())
                control, variant = paired_replay(case, lambda d: d.result.event == "check_run")
                actions = discover_actions(control, self.pages, self.live, self.expected)
                self.assertTrue(actions.safe)
                self.assertEqual(actions.delays, {o: 1 for o in self.expected})
                lost = discover_actions(variant, self.pages, self.live, self.expected)
                self.assertEqual(lost.missed, set(self.expected))

    def test_each_source_sole_cancelled_or_overlapping(self):
        for source in SOURCES:
            for substitute in ("absent", "cancelled", "delivered"):
                control, candidate = completion_pair(source, substitute)
                before, after = [discover_actions(t, self.pages, self.live, self.expected)
                                 for t in (control, candidate)]
                self.assertTrue(before.safe)
                self.assertEqual(after.safe, substitute == "delivered")
                self.assertEqual(after.missed, set() if after.safe else set(self.expected))
                if after.safe:
                    self.assertEqual(after.extra(before), {o: 5 for o in self.expected})
                elif substitute == "cancelled":
                    counts = account(candidate, lambda d: self.fail("Cancelled lookup started"))
                    self.assertEqual((counts.total("created"), counts.total("cancelled"), counts.total("starts")),
                                     (1, 1, 0))

    def test_reordered_duplicate_coalesces_behind_writer_without_queue_displacement(self):
        early = Completion(1, "check_run", "external", HEAD)
        later = Completion(2, "workflow_run", "CI", HEAD)
        excluded = (replace(early, branch=QUEUE_BRANCH), replace(later, trigger="merge_group"),
                    replace(later, branch=QUEUE_BRANCH), replace(early, producer="github-actions"))
        deliveries = (Delivery(1, 4, early), Delivery(2, 3, later), Delivery(3, 5, early),
                      *(Delivery(i, i + 2, result) for i, result in enumerate(excluded, 4)))
        case = Workload("burst", 20, (early, later, *excluded), deliveries, ())
        control, candidate = paired_replay(case, lambda d: d.result == early)
        self.assertEqual([(d.occurrence, at) for d, at in head_runs(control.observations, 12)], [(2, 3), (3, 12)])
        for trace, runs in ((control, 2), (candidate, 1)):
            with patch.object(triage_sweep, "target_blocker", wraps=triage_sweep.target_blocker) as checked:
                actions = discover_actions(trace, self.pages, self.live, self.expected, busy_until=12)
            self.assertEqual(checked.call_count, 3 * runs, "every surviving PR writer rechecks under its lock")
            self.assertEqual(actions.delays, {o: 11 for o in self.expected})
            self.assertEqual(actions.dispatches, {"2:14", "2:17"})
            self.assertTrue(actions.safe)

    def test_empty_or_failed_lookup_cannot_broaden_scope(self):
        trace, _ = completion_pair("external", "absent")
        for pages in ([], [[]], subprocess.CalledProcessError(1, "gh")):
            actions = discover_actions(trace, pages, {}, self.expected)
            self.assertFalse(actions.dispatches)
            self.assertEqual(actions.missed, set(self.expected))


def recover_review(trace, visible, *, native_wait=False):
    """A conflict suppressed the request run unless a native wait is explicitly present."""
    start = datetime(2026, 12, 15, tzinfo=timezone.utc)
    bot = {"login": "Copilot"}
    request = {"event": "review_requested", "requested_reviewer": bot, "created_at": "2026-12-15T00:00:00Z"}
    review = {"event": "reviewed", "user": bot,
              "submitted_at": (start + timedelta(seconds=visible)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    runs = [{"event": "pull_request_review", "conclusion": "action_required", "jobs": [],
             "display_title": "SDD review triage: PR #14", "created_at": review["submitted_at"]}]
    obligation = Obligation(14, HEAD, "triage", "held", visible, visible + 20 if visible <= 720 else None)
    checks = [d.second for d, _ in trace.observations]
    waiter = 120 if native_wait else None
    if not native_wait:
        for at in checks:
            if at < visible and triage_sweep.needs_waiter(
                    [request], 14, lambda since: [], start + timedelta(seconds=at)):
                waiter = at
                break
    finish = None
    if waiter is not None:
        clock = [waiter]
        with patch.object(triage_sweep.time, "monotonic", side_effect=lambda: clock[0]):
            triage_sweep.wait_for_review(
                lambda remaining: [request, review] if clock[0] >= visible else [request],
                lambda delay: clock.__setitem__(0, clock[0] + delay))
        finish = clock[0]
        checks.append(finish)  # The workflow also runs its final writer on timeout.
    outcomes = []
    def listing(path):
        # A held review event never appears in a workflow_dispatch listing.
        return [{"workflow_runs": [r for r in runs if "event=workflow_dispatch" not in path
                                   or r["event"] == "workflow_dispatch"]}]

    thread = {"comments": [{"author": {"login": "Copilot", "__typename": "Bot"}}]}
    with patch.object(triage_sweep, "gh_pages", side_effect=listing):
        for at in sorted(checks):
            timeline = [request, review] if at >= visible else [request]
            action, _, _ = triage_sweep.plan(pull(14), timeline, lambda: [thread],
                                             lambda: triage_sweep.fetch_triage_runs(REPO), lambda user: user == "owner")
            if action == "dispatch":
                outcomes.append(Outcome(obligation, at, f"triage:{at}"))
                runs.append(dict(runs[0], event="workflow_dispatch", status="queued"))
    return match_actions([obligation], outcomes, trace.workload.cutoff), finish


def decision_actions(trace, grouped_reply, trusted):
    """The direct reply event competes with a writer; only later activity can retry."""
    threads = [decisions.thread(11), decisions.thread(22)]
    can_write = lambda login: trusted and login == "owner"
    author = {"login": "owner", "__typename": "User"}
    timeline = []

    def view():
        return triage_sweep.decision_view(decisions.REPO, decisions.PR, threads, can_write, timeline)

    if grouped_reply:
        index = view()
        timeline.extend([decisions.comment(index.render()),
                         decisions.comment(f"triage: apply E11 E22 @{index.code}", 401, 4, "owner", "User")])
    else:
        threads[0]["comments"].append(decisions.reply(401, "triage: apply", 4, author))

    def reply(item):
        return Obligation(14, HEAD, "reply", f"401:{item}", 6, repo=decisions.REPO)

    expected = [reply("E11"), reply("E22")] if grouped_reply else [reply("E11")]
    outcomes = []
    for at in [4, *(d.second for d, _ in trace.observations)]:
        active = [{"display_title": "SDD review triage: PR #14", "status": "in_progress"}] if at < 6 else []
        if grouped_reply:
            original = decisions.reply(401, timeline[1]["body"], 4, author)
            with patch.object(triage_sweep, "_review_query", return_value={"node": original}), \
                    patch.object(triage_sweep, "fetch_recent_triage_runs", return_value=active), \
                    patch.object(triage_sweep, "run_gh"):
                selected = triage_sweep.grouped_decision(view(), timeline, can_write, False,
                                                         load_lock_events=lambda: [])
            if selected:
                outcomes.extend(Outcome(reply(item), at, f"group:{at}") for item in selected.ids)
        else:
            action, _, _ = triage_sweep.plan(decisions.PR, timeline, lambda: threads, lambda: [],
                                             can_write, lambda since: active)
            if action == "dispatch":
                outcomes.append(Outcome(reply("E11"), at, f"inline:{at}"))
    return match_actions(expected if trusted else [], outcomes, trace.workload.cutoff)


class ReviewRecoveryTest(unittest.TestCase):
    def test_missed_request_after_conflict_and_final_check(self):
        for source in SOURCES:
            control, suppressed = completion_pair(source, "cancelled", at=120, cutoff=800)
            for visible, check in ((121, 140), (700, 700), (719, 720), (720, 720)):
                result, finish = recover_review(control, visible)
                self.assertEqual(finish, check)
                self.assertTrue(result.safe)
                self.assertEqual(list(result.delays.values()), [check - visible])
                lost, finish = recover_review(suppressed, visible)
                self.assertIsNone(finish)
                self.assertEqual(len(lost.missed), 1)

    def test_held_review_after_wait_requires_later_activity(self):
        for source in SOURCES:
            control, suppressed = completion_pair(source, at=730, cutoff=800)
            for trace, covered in ((control, True), (suppressed, False)):
                result, finish = recover_review(trace, 721, native_wait=True)
                self.assertEqual(finish, 720)
                self.assertEqual(result.safe, covered)
                self.assertEqual(len(result.missed), int(not covered))
                if covered:
                    self.assertEqual(list(result.delays.values()), [9])

    def test_substitute_recovers_the_same_request_and_deduplicates(self):
        for source in SOURCES:
            before, after = [recover_review(trace, 121)[0]
                             for trace in completion_pair(source, "delivered", at=120, cutoff=800)]
            self.assertTrue(before.safe and after.safe)
            self.assertEqual(list(before.delays.values()), [4])
            self.assertEqual(list(after.delays.values()), [4])
            self.assertEqual(len(before.dispatches), 1)

    def test_inline_and_grouped_decisions_wait_for_writer_and_require_trust(self):
        for source in SOURCES:
            for grouped_reply in (False, True):
                for trusted in (False, True):
                    control, candidate = completion_pair(source, "cancelled", at=6)
                    before, after = [decision_actions(t, grouped_reply, trusted) for t in (control, candidate)]
                    self.assertTrue(before.safe)
                    self.assertEqual(len(before.dispatches), int(trusted))
                    self.assertEqual(len(before.delays), (2 if grouped_reply else 1) if trusted else 0)
                    self.assertEqual(len(after.missed), len(before.delays))
                    self.assertFalse(after.dispatches)

    def test_unanswered_escalation_refreshes_index_and_gates_not_independent_review(self):
        threads = [decisions.thread(11)]
        writer = lambda user: user == "owner"
        original = triage_sweep.decision_view(REPO, pull(14), threads, writer, [])
        index = decisions.comment(original.render())
        threads.append(dict(decisions.thread(22), isResolved=True))
        self.assertEqual(triage_sweep.review_thread_counts(threads, writer), (2, ["PRRT_11", "PRRT_22"]))
        stopped = dict(pull(14), labels=[{"name": "sdd:needs-input"}])
        self.assertFalse(triage_sweep.gates_stale_since(stopped, threads, writer, []))
        for source in SOURCES:
            for eligible, trace in zip((True, False), completion_pair(source, "cancelled")):
                with patch.object(triage_sweep, "run_gh") as write, redirect_stdout(None):
                    for delivery, _ in trace.observations:
                        view = triage_sweep.decision_view(REPO, pull(14), threads, writer, [index])
                        triage_sweep.refresh_index(view, False)
                        if triage_sweep.gates_stale_since(pull(14), threads, writer, []):
                            cancelled = {"id": 91, "status": "completed", "event": "pull_request",
                                         "conclusion": "cancelled"}
                            with patch.object(triage_sweep, "gh_pages", return_value=[{"workflow_runs": [cancelled]}]), \
                                    patch.object(triage_sweep, "gh_text", side_effect=[delivery.result.head, "b" * 40]):
                                triage_sweep.refresh_gates(REPO, pull(14), False)
                                triage_sweep.refresh_gates(REPO, pull(14), False)
                    self.assertEqual(write.call_count, 2 if eligible else 0)
                    if eligible:
                        update, rerun = [call.args[0] for call in write.call_args_list]
                        self.assertIn("PATCH", update)
                        self.assertIn("E22", update[-1])
                        self.assertEqual(rerun, ["run", "rerun", "91", "--repo", REPO])

    def test_a_review_without_findings_refreshes_each_blocking_gates_run_once(self):
        def gates(number, created, conclusion="failure", **changes):
            return {"id": number, "status": "completed", "event": "pull_request", "conclusion": conclusion,
                    "created_at": f"2026-12-20T{created}Z", "run_started_at": f"2026-12-20T{created}Z", **changes}

        def review(at):
            return {"event": "reviewed", "id": at, "submitted_at": f"2026-12-20T{at}Z", "state": "commented",
                    "user": {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}}

        def sweep(runs, timeline, now, result="success", live=HEAD, **changes):
            """The runs one sweep reran; each gets `result` and a newer start, like a second attempt."""
            started = []

            def run_gh(args, dry_run):
                self.assertEqual(args[:2], ["run", "rerun"], "nothing is dispatched")
                run, = [run for run in runs if str(run["id"]) == args[2]]
                run.update(run_started_at=f"2026-12-20T{now}Z", conclusion=result)
                started.append(run["id"])

            def gh_text(args):
                if args[-1].startswith(f"repos/{REPO}/actions/runs/"):
                    return json.dumps(next(run for run in runs if args[-1].endswith(f"/{run['id']}")))
                return live

            pr = {**pull(14), **changes}
            with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14"}), \
                    patch.object(sys, "argv", ["triage_sweep.py"]), redirect_stdout(None), \
                    patch.object(triage_sweep, "select_prs", return_value=[pr]), \
                    patch.object(triage_sweep, "fetch_timeline", return_value=timeline), \
                    patch.object(triage_sweep, "fetch_threads", return_value=[]), \
                    patch.object(triage_sweep, "fetch_triage_runs", return_value=[]), \
                    patch.object(triage_sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(triage_sweep, "gh_pages", return_value=[{"workflow_runs": runs}]), \
                    patch.object(triage_sweep, "_review_head", return_value=HEAD), \
                    patch.object(triage_sweep, "gh_text", side_effect=gh_text), \
                    patch.object(triage_sweep, "run_gh", side_effect=run_gh):
                self.assertEqual(triage_sweep.main(), 0)
            return started

        first = [review("10:00:00")]
        runs = [gates(3, "09:03:00"), gates(1, "09:01:00"), gates(2, "09:02:00", "cancelled"),
                gates(4, "09:04:00", "success"), gates(5, "09:00:00", event="workflow_dispatch")]
        self.assertEqual(sweep(runs, [], "10:01:00"), [], "no review yet")
        swept = [sweep(runs, first, f"10:0{minute}:00", result)
                 for minute, result in enumerate(("success", "failure", "cancelled", "success"), 1)]
        self.assertEqual(swept, [[1], [2], [3], []], "oldest first, and a repeated failure waits for a new review")
        newer = [*first, review("11:00:00")]
        self.assertEqual([sweep(runs, newer, f"11:0{minute}:00") for minute in (1, 2, 3)], [[2], [3], []])

        failed = gates(1, "09:01:00")
        for label, others, changes in (
            ("draft", [], {"draft": True}),
            ("gates still run", [gates(2, "10:00:01", None, status="in_progress")], {}),
            ("moved head", [], {"live": "b" * 40}),
        ):
            with self.subTest(label=label):
                self.assertEqual(sweep([dict(failed), *others], first, "10:01:00", **changes), [])
        for label, runs in (("held", [gates(1, "09:01:00", "action_required")]),
                            ("passed", [gates(1, "09:01:00", "success")]), ("none", [])):
            with self.subTest(label=label):
                self.assertEqual(sweep(runs, first, "10:01:00"), [])

    def test_notice_and_dispatch_visibility_across_overlapping_checks(self):
        for source in SOURCES:
            for trace in completion_pair(source, "delivered"):
                for kind, expected in (("notice", ("ask", 0)), ("new review", ("dispatch", 5))):
                    actions = []
                    for _ in trace.observations:
                        result = publication((14, kind), bool(actions))
                        if result[0] != "skip":
                            actions.append(result)
                    self.assertEqual(actions, [expected])
        clock = [0]
        with patch.object(triage_sweep.time, "monotonic", side_effect=lambda: clock[0]):
            self.assertFalse(triage_sweep.wait_until_dispatched(
                lambda: [], 14, decisions.at(1), set(), lambda delay: clock.__setitem__(0, clock[0] + delay)))
        self.assertEqual(clock[0], 30)


COPILOT = {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}
ERROR_BODY = "Copilot encountered an error and was unable to review this pull request. You can try again."


def copilot_review(at, state="commented", body="", user=COPILOT):
    return {"event": "reviewed", "id": at, "submitted_at": f"2026-12-20T{at}Z", "state": state, "body": body,
            "user": user}


def gates_run(number, started, conclusion="failure", head=HEAD, **changes):
    return {"id": number, "status": "completed", "event": "pull_request", "conclusion": conclusion,
            "head_sha": head, "created_at": f"2026-12-20T{started}Z", "run_started_at": f"2026-12-20T{started}Z",
            **changes}


FORK_RUN = {"head_branch": "feature", "head_repository": {"full_name": "fork/repo"}}


class CheckpointRefreshTest(unittest.TestCase):
    def test_a_removed_copilot_request_is_not_pending_until_requested_again(self):
        def change(kind, at, reviewer=COPILOT):
            return {"event": kind, "created_at": f"2026-12-20T{at}Z", "requested_reviewer": reviewer,
                    "actor": {"login": "owner", "type": "User"}}

        def request(at, reviewer=COPILOT):
            return change("review_requested", at, reviewer)

        def removed(at, reviewer=COPILOT):
            return change("review_request_removed", at, reviewer)

        person = {"login": "owner", "type": "User"}
        for label, timeline, pending in (
            ("requested", [request("10:00:00")], "10:00:00"),
            ("removed", [request("10:00:00"), removed("10:01:00")], ""),
            ("removed in the same second", [request("10:00:00"), removed("10:00:00")], ""),
            ("requested again", [request("10:00:00"), removed("10:01:00"), request("10:02:00")], "10:02:00"),
            ("requested again in the same second", [request("10:00:00"), removed("10:01:00"), request("10:01:00")],
             "10:01:00"),
            ("a person's request removed", [request("10:00:00"), removed("10:01:00", person)], "10:00:00"),
            ("reviewed after the new request",
             [request("10:00:00"), removed("10:01:00"), request("10:02:00"), copilot_review("10:03:00")], ""),
        ):
            with self.subTest(label=label):
                self.assertEqual(triage_sweep.review_pending(timeline), pending and f"2026-12-20T{pending}Z")
                now = datetime(2026, 12, 20, 10, 10, tzinfo=timezone.utc)
                self.assertEqual(bool(triage_sweep.needs_waiter(timeline, 14, lambda since: [], now)), bool(pending))

    @staticmethod
    def sweep(argv, prs, timeline, runs, live=HEAD, latest=(), others=(), target="", *, threads=(), dispatches=()):
        """One sweep against a fake GitHub that only serves reads; returns its writes. `latest` holds runs that
        moved on while the list still shows their earlier attempt, `others` more pull requests from the fork's
        branch, `target` a manual run's pull request input, and `dispatches` maps run IDs to their PR input."""
        writes = []
        latest = {run["id"]: run for run in (*runs, *latest)}
        dispatches = dict(dispatches)

        def pages(path, **kwargs):
            if path == f"repos/{REPO}/pulls?state=open&per_page=100":
                return [prs]
            if path == f"repos/{REPO}/pulls?state=all&head=fork:feature&per_page=100":
                return [[*prs, *others]]
            if path.endswith("/timeline?per_page=100"):
                return [timeline]
            if path.startswith(f"repos/{REPO}/actions/workflows/sdd-gates.yml/runs?head_sha="):
                sha = path.split("head_sha=", 1)[1].split("&", 1)[0]
                return [{"workflow_runs": [run for run in runs if run["head_sha"] == sha]}]
            if match := re.fullmatch(rf"repos/{REPO}/actions/runs/(\d+)/attempts/1/jobs\?per_page=100", path):
                run_id = int(match[1])
                return [{"jobs": [{"name": "SDD gates", "run_id": run_id, "run_attempt": 1,
                                   "head_sha": latest[run_id]["head_sha"], "steps": [
                    {"name": f"Load the pull request (run {run_id}, PR {dispatches[run_id]})",
                     "status": "completed", "conclusion": "success"},
                    {"name": "Sync phase and needs-input labels", "status": "completed", "conclusion": "failure"},
                ]}], "total_count": 1}]
            raise AssertionError(f"unexpected read: {path}")

        def text(args, **kwargs):
            if args[:1] == ["api"] and args[2:] == ["--jq", ".head.sha"]:
                return live
            if args[:2] == ["api", "--paginate"]:
                return json.dumps(pages(args[-1]))
            if len(args) == 2 and args[1].startswith(f"repos/{REPO}/actions/runs/"):
                return json.dumps(latest[int(args[1].rpartition("/")[2])])
            if len(args) == 2 and args[0] == "api" and args[1].startswith(f"repos/{REPO}/pulls/"):
                return json.dumps(next(pr for pr in prs if args[1].endswith(f"/{pr['number']}")))
            raise AssertionError(f"unexpected read: {args}")

        forbidden = AssertionError("a check-only refresh entered triage")
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO}), patch.object(sys, "argv", argv), \
                redirect_stdout(None), patch.object(triage_sweep, "gh_pages", side_effect=pages), \
                patch.object(triage_sweep, "gh_text", side_effect=text), \
                patch.object(triage_sweep, "fetch_threads", return_value=list(threads)), \
                patch.object(triage_sweep, "_review_head", return_value=HEAD), \
                patch.object(triage_sweep, "fetch_triage_runs", return_value=[]), \
                patch.object(triage_sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(triage_sweep, "fetch_sweep_runs", side_effect=forbidden), \
                patch.object(triage_sweep, "dispatch_command", side_effect=forbidden), \
                patch.object(triage_sweep, "run_gh", side_effect=lambda args, dry_run: writes.append(args)):
            os.environ.pop("PR", None)
            os.environ.pop("HEAD_SHA", None)
            if "--sweep-one" in argv:
                os.environ["PR"] = str(prs[0]["number"])
            elif target:
                os.environ["PR"] = target
            assert triage_sweep.main() == 0
        return writes

    def test_only_a_completed_copilot_review_refreshes_gates(self):
        rerun = [["run", "rerun", "1", "--repo", REPO]]
        clean = copilot_review("10:00:00")
        for label, timeline, expected in (
            ("clean", [clean], rerun),
            ("approved", [copilot_review("10:00:00", "approved")], rerun),
            ("uppercase", [copilot_review("10:00:00", "COMMENTED")], rerun),
            ("error only", [copilot_review("10:00:00", body=ERROR_BODY)], []),
            ("error after a heading", [copilot_review("10:00:00", body=f"## Review\n\n> {ERROR_BODY}")], []),
            ("dismissed", [copilot_review("10:00:00", "dismissed")], []),
            ("changes requested", [copilot_review("10:00:00", "changes_requested")], rerun),
            ("a person's review", [copilot_review("10:00:00", user={"login": "owner", "type": "User"})], []),
            ("an error doesn't erase an earlier review", [clean, copilot_review("10:30:00", body=ERROR_BODY)], rerun),
        ):
            with self.subTest(label=label):
                runs = [gates_run(1, "09:01:00")]
                self.assertEqual(self.sweep(["triage_sweep.py", "--sweep-one"], [pull(14)], timeline, runs), expected)
        later = [gates_run(1, "10:10:00")]
        self.assertEqual(self.sweep(["triage_sweep.py", "--sweep-one"], [pull(14)],
                                    [clean, copilot_review("10:30:00", body=ERROR_BODY)], later), [],
                         "only the completed review's time selects runs")

    def test_ready_forks_only_rerun_their_own_failed_gates_run(self):
        fork = pull(15, head="f" * 40, repo="fork/repo")
        review = [copilot_review("10:00:00")]
        failed = gates_run(7, "09:01:00", head="f" * 40, **FORK_RUN)
        refresh = ["triage_sweep.py", "--refresh-forks"]
        self.assertEqual(self.sweep(refresh, [fork], review, [failed], "f" * 40),
                         [["run", "rerun", "7", "--repo", REPO]])
        for label, prs, timeline, runs, live in (
            ("no review", [fork], [], [failed], fork["head"]["sha"]),
            ("error review", [fork], [copilot_review("10:00:00", body=ERROR_BODY)], [failed], fork["head"]["sha"]),
            ("draft", [dict(fork, draft=True)], review, [failed], fork["head"]["sha"]),
            ("closed", [dict(fork, state="closed")], review, [failed], fork["head"]["sha"]),
            ("deleted fork", [dict(fork, head=dict(fork["head"], repo=None))], review, [failed], fork["head"]["sha"]),
            ("passed", [fork], review, [dict(failed, conclusion="success")], fork["head"]["sha"]),
            ("started after the review", [fork], review, [gates_run(7, "10:01:00", head="f" * 40, **FORK_RUN)],
             fork["head"]["sha"]),
            ("no run", [fork], review, [], fork["head"]["sha"]),
            ("run on another head", [fork], review, [dict(failed, head_sha="e" * 40)], fork["head"]["sha"]),
            ("moved head", [fork], review, [failed], "e" * 40),
            ("same repository", [pull(14)], review, [gates_run(1, "09:01:00")], HEAD),
        ):
            with self.subTest(label=label):
                self.assertEqual(self.sweep(refresh, prs, timeline, runs, live), [])
        self.assertEqual(self.sweep(["triage_sweep.py", "--sweep-one"], [fork], review, [failed]), [],
                         "a fork never enters the triage writer")

    def test_a_fork_reruns_only_a_gates_run_proven_to_be_its_own(self):
        head = "f" * 40
        fork = pull(15, head=head, repo="fork/repo")
        review = [copilot_review("10:00:00")]
        own = gates_run(7, "09:01:00", head=head, **FORK_RUN)
        linked = [{"number": 15}]
        rerun = [["run", "rerun", "7", "--repo", REPO]]

        def refresh(run, others=(), latest=()):
            return self.sweep(["triage_sweep.py", "--refresh-forks"], [fork], review, [run], head, latest, others)

        for label, run, others in (
            ("no link, only this pull request on the commit", own, ()),
            ("no link, the branch's other pull request is on another commit", own, [pull(9, repo="fork/repo")]),
            ("linked", dict(own, pull_requests=linked, head_branch=None, head_repository=None), ()),
            ("linked, shared commit", dict(own, pull_requests=linked), [pull(9, head=head, repo="fork/repo")]),
        ):
            with self.subTest(label):
                self.assertEqual(refresh(run, others), rerun)
        for label, run, others in (
            ("another pull request's link", dict(own, pull_requests=[{"number": 9}]), ()),
            ("both links", dict(own, pull_requests=[{"number": 9}, *linked]), ()),
            ("another branch", dict(own, head_branch="other"), ()),
            ("another repository", dict(own, head_repository={"full_name": "other/repo"}), ()),
            ("this repository", dict(own, head_repository={"full_name": REPO}), ()),
            ("a deleted repository", dict(own, head_repository=None), ()),
            ("unknown source", gates_run(7, "09:01:00", head=head), ()),
            ("shared commit, open", own, [pull(9, head=head, repo="fork/repo")]),
            ("shared commit, closed", own, [pull(9, head=head, repo="fork/repo", state="closed")]),
        ):
            with self.subTest(label):
                self.assertEqual(refresh(run, others), [])
        self.assertEqual(refresh(dict(own, pull_requests=linked), [pull(9, head=head, repo="fork/repo")],
                                 latest=[own]), [], "the link is gone when the run is read again")

    def test_overlapping_wake_ups_rerun_a_gates_run_once_per_review(self):
        failed = gates_run(7, "09:01:00", **FORK_RUN)
        review = [copilot_review("10:00:00")]
        rerun = [["run", "rerun", "7", "--repo", REPO]]
        going = dict(failed, status="in_progress", conclusion=None, run_started_at="2026-12-20T10:01:00Z")
        failed_again = dict(failed, run_started_at="2026-12-20T10:01:00Z")
        for argv, pr in ((["triage_sweep.py", "--refresh-forks"], pull(15, repo="fork/repo")),
                         (["triage_sweep.py", "--sweep-one"], pull(14))):
            with self.subTest(argv[1]):
                self.assertEqual(self.sweep(argv, [pr], review, [failed]), rerun, "the first wake-up")
                for label, listed, latest in (("visible attempt", going, ()), ("visible failure", failed_again, ()),
                                              ("stale list, attempt going", failed, [going]),
                                              ("stale list, attempt failed again", failed, [failed_again])):
                    with self.subTest(label):
                        self.assertEqual(self.sweep(argv, [pr], review, [listed], latest=latest), [])
                later = [*review, copilot_review("10:30:00")]
                self.assertEqual(self.sweep(argv, [pr], later, [failed_again]), rerun, "a later review")

    def refreshers(self):
        """The two callers of the same rule, each with its pull request and its own runs' source."""
        yield ["triage_sweep.py", "--refresh-forks"], pull(15, repo="fork/repo"), FORK_RUN
        yield ["triage_sweep.py", "--sweep-one"], pull(14), {}

    def test_an_outstanding_change_request_reruns_the_newest_stale_run_once(self):
        changes = copilot_review("10:00:00", "changes_requested")
        clean = copilot_review("09:30:00")
        copilot = {"event": "pull_request_review", "actor": COPILOT}
        for argv, pr, source in self.refreshers():
            def gates(number, created, conclusion="success", **changes_):
                return gates_run(number, created, conclusion=conclusion, **{**source, **changes_})

            stale = [gates(2, "09:40:00"), gates(1, "09:00:00"), gates(3, "09:20:00", "failure")]
            after = {"run_started_at": "2026-12-20T10:05:00Z"}
            for label, timeline, runs, expected in (
                ("passed", [clean, changes], stale, 2),
                ("failed", [clean, changes], [gates(1, "09:00:00"), gates(2, "09:40:00", "failure")], 2),
                ("cancelled", [clean, changes], [gates(1, "09:00:00"), gates(2, "09:40:00", "cancelled")], 2),
                ("no completed review", [changes], stale, 2),
                ("rerun already", [clean, changes], [gates(2, "09:40:00", "failure", **after), *stale[1:]], None),
                ("a later comment", [clean, changes, copilot_review("10:30:00")],
                 [gates(2, "09:40:00", "failure", **after), *stale[1:]], None),
                ("a later error", [clean, changes, copilot_review("10:30:00", body=ERROR_BODY)],
                 [gates(2, "09:40:00", "failure", **after), *stale[1:]], None),
                ("a newer run", [clean, changes], [*stale, gates(4, "10:01:00", "failure")], None),
                ("an active run", [clean, changes], [*stale, gates(4, "10:01:00", None, status="queued")], None),
                ("Copilot's failed review run is newer", [clean, changes],
                 [*stale, gates(4, "10:00:03", "failure", **copilot)], 2),
                ("Copilot's held review run is newer", [clean, changes],
                 [*stale, gates(4, "10:00:03", "action_required", **copilot)], 2),
                ("a run of Copilot's push is newer", [clean, changes],
                 [*stale, gates(4, "10:00:03", "failure", actor=COPILOT)], None),
                ("only a dispatched run", [clean, changes], [gates(4, "09:50:00", event="workflow_dispatch")], None),
                ("superseded by an approval", [clean, changes, copilot_review("10:30:00", "approved")],
                 [gates(2, "09:40:00")], None),
            ):
                with self.subTest(label, argv=argv[1]):
                    self.assertEqual(self.sweep(argv, [pr], timeline, runs),
                                     [["run", "rerun", str(expected), "--repo", REPO]] if expected else [])
            with self.subTest("moved head", argv=argv[1]):
                self.assertEqual(self.sweep(argv, [pr], [changes], stale, live="e" * 40), [])
            with self.subTest("stale list", argv=argv[1]):
                self.assertEqual(self.sweep(argv, [pr], [changes], stale,
                                            latest=[gates(2, "09:40:00", "failure", **after)]), [])
            with self.subTest("draft", argv=argv[1]):
                self.assertEqual(self.sweep(argv, [dict(pr, draft=True)], [changes], stale), [])

    def test_change_request_refresh_follows_escalation_refresh_even_without_label_sync(self):
        pr = pull(14)
        thread = decisions.thread(11)
        for comment, stamp in zip(thread["comments"], ("09:58:00", "09:59:00")):
            comment.update(url=f"https://github.com/{REPO}/pull/14#discussion_r{comment['databaseId']}",
                           createdAt=f"2026-12-20T{stamp}Z")
        changes = [copilot_review("10:00:00", "changes_requested")]
        passed = gates_run(2, "09:40:00", "success", pull_requests=[{"number": 14}])
        older = gates_run(1, "09:00:00", pull_requests=[{"number": 14}])
        dispatched = gates_run(3, "10:05:00", event="workflow_dispatch", run_attempt=1)
        unrelated = gates_run(4, "10:02:00", event="workflow_dispatch", run_attempt=1)
        rerun = lambda run: ["run", "rerun", str(run["id"]), "--repo", REPO]

        def sweep(pr, runs, dispatches=(), latest=()):
            with patch.object(triage_sweep, "refresh_index"):
                return self.sweep(["triage_sweep.py", "--sweep-one"], [pr], changes, runs,
                                  threads=[thread], dispatches=dispatches, latest=latest)

        for label, before, first_write, after, dispatches in (
            ("label synced", [passed], ["workflow", "run", "sdd-gates.yml", "--repo", REPO, "--ref", "feature",
                                       "-f", "pr=14"], [passed, dispatched], {}),
            ("label sync failed after dispatch", [passed, unrelated],
             ["workflow", "run", "sdd-gates.yml", "--repo", REPO, "--ref", "feature", "-f", "pr=14"],
             [passed, unrelated, dispatched], {3: 14, 4: 15}),
            ("label absent after rerun", [passed, older], rerun(older),
             [passed, dict(older, run_started_at="2026-12-20T10:05:00Z")], {}),
        ):
            with self.subTest(label):
                self.assertEqual(sweep(pr, before, dispatches), [first_write])
                current = dict(pr, labels=[{"name": "sdd:needs-input"}]) if label == "label synced" else pr
                self.assertEqual(sweep(current, after, dispatches), [rerun(passed)])
                refreshed = dict(passed, conclusion="failure", run_started_at="2026-12-20T10:10:00Z")
                self.assertEqual(sweep(current, [refreshed, *after[1:]], dispatches), [])
                self.assertEqual(sweep(current, after, dispatches, latest=[refreshed]), [])

    def test_a_dismissal_that_changes_the_decision_refreshes_gates_once(self):
        def dismissal(at, review, was):
            return {"event": "review_dismissed", "created_at": f"2026-12-20T{at}Z",
                    "actor": {"login": "owner", "type": "User"},
                    "dismissed_review": {"review_id": review["id"], "state": was}}

        dismissed = copilot_review("10:00:00", "dismissed")
        person = copilot_review("10:00:00", "dismissed", user={"login": "owner", "type": "User"})
        changes, approval = copilot_review("10:00:00", "changes_requested"), copilot_review("10:30:00", "dismissed")
        for argv, pr, source in self.refreshers():
            def gates(started, conclusion):
                return [gates_run(1, "09:01:00", conclusion=conclusion,
                                  **source, run_started_at=f"2026-12-20T{started}Z")]

            for label, timeline, runs, expected in (
                ("change request dismissed", [dismissed, dismissal("11:00:00", dismissed, "changes_requested")],
                 gates("10:05:00", "failure"), True),
                ("rerun already", [dismissed, dismissal("11:00:00", dismissed, "changes_requested")],
                 gates("11:05:00", "failure"), False),
                ("passed since", [dismissed, dismissal("11:00:00", dismissed, "changes_requested")],
                 gates("10:05:00", "success"), False),
                ("a comment dismissed", [dismissed, dismissal("11:00:00", dismissed, "commented")],
                 gates("10:05:00", "failure"), False),
                ("a person's change request dismissed", [person, dismissal("11:00:00", person, "changes_requested")],
                 gates("10:05:00", "failure"), False),
                ("the superseding approval dismissed", [changes, approval, dismissal("11:00:00", approval, "approved")],
                 gates("10:35:00", "success"), True),
                ("rerun after that", [changes, approval, dismissal("11:00:00", approval, "approved")],
                 gates("11:05:00", "failure"), False),
            ):
                with self.subTest(label, argv=argv[1]):
                    self.assertEqual(self.sweep(argv, [pr], timeline, runs),
                                     [["run", "rerun", "1", "--repo", REPO]] if expected else [])

    def test_a_fork_with_a_change_request_ignores_runs_that_may_be_another_pull_requests(self):
        head = "f" * 40
        fork = pull(15, head=head, repo="fork/repo")
        twin = pull(9, head=head, repo="fork/repo")
        changes = [copilot_review("10:00:00", "changes_requested")]
        linked = gates_run(7, "09:01:00", head=head, conclusion="success", **FORK_RUN,
                           pull_requests=[{"number": 15}])
        unclear = gates_run(8, "10:01:00", head=head, **FORK_RUN)
        rerun = [["run", "rerun", "7", "--repo", REPO]]
        for label, runs, others, expected in (
            ("another's newer run", [linked, dict(unclear, pull_requests=[{"number": 9}])], [twin], rerun),
            ("an unclear newer run", [linked, unclear], [twin], rerun),
            ("only unclear runs", [dict(linked, pull_requests=[])], [twin], []),
            ("another branch's newer run", [linked, dict(unclear, head_branch="other")], [], rerun),
            ("its own newer run", [linked, unclear], [], []),
        ):
            with self.subTest(label):
                self.assertEqual(self.sweep(["triage_sweep.py", "--refresh-forks"], [fork], changes, runs, head,
                                            others=others), expected)

        forks = [pull(number, head=head, repo="fork/repo") for number in (15, 16)]
        runs = [dict(linked, id=number, pull_requests=[{"number": number}]) for number in (15, 16)]
        self.assertEqual(self.sweep(["triage_sweep.py", "--refresh-forks"], forks, changes, runs, head, target="16"),
                         [["run", "rerun", "16", "--repo", REPO]], "a manual run reruns no other fork's gates")

    def test_a_manual_run_for_one_pull_request_refreshes_no_other_fork(self):
        head = "f" * 40
        forks = [pull(number, head=head, repo="fork/repo") for number in (15, 16)]
        runs = [dict(gates_run(number, "09:01:00", head=head, **FORK_RUN), pull_requests=[{"number": number}])
                for number in (15, 16)]
        review = [copilot_review("10:00:00")]
        reruns = {number: ["run", "rerun", str(number), "--repo", REPO] for number in (15, 16)}
        for target, expected in (("", [15, 16]), ("#15", [15]), ("016", [16])):
            with self.subTest(target=target):
                self.assertEqual(self.sweep(["triage_sweep.py", "--refresh-forks"], forks, review, runs, head,
                                            target=target), [reruns[number] for number in expected])
        workflow = WORKFLOW.read_text(encoding="utf-8")
        for step in ("--resolve", "--refresh-forks"):
            with self.subTest(step=step):
                env = workflow.split(f"triage_sweep.py {step}\n", 1)[0].rsplit("\n        env:\n", 1)[1]
                self.assertIn("          PR: ${{ inputs.pr }}\n", env)

    def test_fork_refresh_is_a_separate_check_only_job(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        job = workflow.split("\n  refresh-forks:\n", 1)[1]
        job = re.split(r"\n  (?=\w[\w-]*:\n)", job, maxsplit=1)[0]
        self.assertEqual(workflow.count("--refresh-forks"), 1)
        self.assertIn("run: python3 tooling/ci/triage_sweep.py --refresh-forks", job)
        self.assertIn("needs: resolve", job)
        self.assertIn("needs.resolve.result == 'success'", job)
        permissions = job.split("    permissions:\n", 1)[1].split("    steps:", 1)[0]
        self.assertEqual(sorted(permissions.split()), sorted(
            ["actions:", "write", "contents:", "read", "issues:", "read", "pull-requests:", "read"]))
        for text in ("persist-credentials: false", "ref: ${{ github.event.repository.default_branch }}",
                     "sparse-checkout: tooling/ci", "timeout-minutes:"):
            self.assertIn(text, job)
        self.assertIn("    concurrency:\n      group: sdd-refresh-fork-gates\n      cancel-in-progress: false\n"
                      "      queue: max\n", job, "one queue for every wake-up, whatever pull request it names")
        for forbidden in ("secrets.", "matrix", "environment:", "github.event.pull_request.head",
                          "pull_request_target", "workflow run"):
            self.assertNotIn(forbidden, job)


def pause_pair(source, first, last, overlap):
    return completion_pair(source, "delivered" if overlap else "same-source",
                           at=first, gap=last - first, cutoff=60)


def relay_actions(trace, used, stop=None):
    relay = Obligation(14, HEAD, "relay", "session-88", 0, 60, repo="o/r")
    observations = [d for d, _ in trace.observations]
    outcomes = []
    if observations:
        first, last = observations[0], observations[-1]
        at, session = shutdown(first.second, last.second if last != first else None, used, stop=stop,
                               event=first.result.event, last_event=last.result.event)
        if session is not None:
            if session != used + 1:
                raise AssertionError("Relay used the wrong continuation allowance")
            outcomes.append(Outcome(relay, at, f"session:{session}", delivery=first.occurrence))
    return match_actions([] if stop else [relay], outcomes, trace.workload.cutoff)


def recovery_actions(trace, coordinate, enabled, *, opt_out=False):
    """Project #185 writer admission only. CI recovery executes against the existing fake services."""
    case = ci_tests.SweepIntegrationTest()
    case.setUp()
    try:
        first = trace.workload.results[0]
        clean = first.conclusion == "success"
        incident = Obligation(7, HEAD, "clear" if clean else "retry", "run-101", first.second, repo=ci_tests.REPO)
        review = Obligation(7, HEAD, "coordinate", "ready", first.second, repo=ci_tests.REPO)
        expected = ([review] if coordinate else []) + ([incident] if enabled and not opt_out else [])
        if clean:
            # Both sides begin with the same outstanding retry, even when later opted out.
            case.assertEqual(case.sweep()[0], 0)
            case.ci.rerun("success")
        case.env["SDD_AUTO_FIX_CI"] = "on" if enabled else "off"
        case.variables["SDD_AUTO_FIX_CI"] = "on" if enabled and not opt_out else "off"
        writes = len(case.history.writes)
        outcomes = []
        pending_review = coordinate
        for d, _ in trace.observations:
            if pending_review and d.result.head == case.pr.pr["head"]["sha"]:
                outcomes.append(Outcome(review, d.second, f"writer:{d.occurrence}"))
                pending_review = False
            case.env["GITHUB_EVENT_NAME"] = d.result.event
            retries = len(case.retry.endpoints)
            updates = len(case.history.writes)
            case.assertEqual(case.sweep()[0], 0)
            if clean:
                case.assertEqual(len(case.retry.endpoints), retries)
                changed = len(case.history.writes) > updates and "passed" in case.history.comments[0]["body"]
            else:
                changed = len(case.retry.endpoints) > retries
            if changed:
                outcomes.append(Outcome(incident, d.second, f"ci:{d.occurrence}"))
        if not enabled or opt_out:
            case.assertEqual(len(case.history.writes), writes)
        case.assertFalse(case.relay_comments)
        case.assertLessEqual(len(case.retry.endpoints), 1)
        return match_actions(expected, outcomes, trace.workload.cutoff)
    finally:
        case.doCleanups()


def retry_deadline(trace, running, first_observation):
    case = ci_tests.NotificationTest()
    case.setUp()
    try:
        case.assertEqual(case.watch().outcome, "requested")
        if running:
            case.ci.run.update(status="in_progress", run_started_at="2026-12-10T11:05:00Z", run_attempt=2)
        start = datetime.fromisoformat(ci_tests.LATER.replace("Z", "+00:00"))
        stop = Obligation(7, HEAD, "stop", "run-101", first_observation, first_observation, ci_tests.REPO)
        outcomes = []
        deadline = 300 + 7200 if running else 1200
        for at in [deadline - 1, *(d.second for d, _ in trace.observations)]:
            alerts = len(case.alerts)
            case.watch((start + timedelta(seconds=at)).strftime("%Y-%m-%dT%H:%M:%SZ"))
            if len(case.alerts) > alerts:
                outcomes.append(Outcome(stop, at, f"alert:{at}"))
        case.assertEqual(len(case.retry.endpoints), 1)
        case.assertEqual(len(case.alerts), 1)
        return match_actions([stop], outcomes, trace.workload.cutoff)
    finally:
        case.doCleanups()


class ShutdownReplayTest(unittest.TestCase):
    def test_suppress_initial_observation_before_starting_either_waiter(self):
        for first, last, used in ((-146, -117, 2), (-36, -20, 7)):
            for source in SOURCES:
                for overlap in (False, True):
                    control, candidate = pause_pair(source, first, last, overlap)
                    before, after = [relay_actions(trace, used) for trace in (control, candidate)]
                    self.assertTrue(before.safe)
                    self.assertEqual(len(before.dispatches), 1)
                    self.assertEqual(after.safe, overlap)
                    self.assertEqual(len(after.dispatches), int(overlap))
                    self.assertEqual(len(after.missed), int(not overlap))

    def test_manual_takeover_new_head_human_gate_and_opt_out_before_recheck(self):
        for stop in ("manual", "head", "human", "off"):
            for trace in pause_pair("external", -36, -20, True):
                result = relay_actions(trace, 7, stop)
                self.assertTrue(result.safe)
                self.assertFalse(result.dispatches)

    def test_duplicate_cannot_restart_expired_wait(self):
        control, _ = pause_pair("CI", -600, -580, False)
        self.assertEqual(len(relay_actions(control, 2).missed), 1)


class RecoveryModeTest(unittest.TestCase):
    def test_coordination_and_ci_are_independent_for_failure_and_clean_completion(self):
        for source in SOURCES:
            for coordination in (False, True):
                for recovery in (False, True):
                    for conclusion in ("failure", "success"):
                        for substitute in ("delivered", "cancelled"):
                            pair = completion_pair(source, substitute, conclusion=conclusion)
                            before, after = [recovery_actions(t, coordination, recovery) for t in pair]
                            self.assertTrue(before.safe)
                            self.assertEqual(len(before.delays), int(coordination) + int(recovery))
                            if substitute == "delivered":
                                self.assertTrue(after.safe)
                                self.assertEqual(after.extra(before), {o: 5 for o in before.delays})
                            else:
                                self.assertEqual(after.missed, set(before.delays))

    def test_live_opt_out_prevents_retry_not_review_coordination(self):
        for trace in completion_pair("SDD gates", "delivered", conclusion="failure"):
            result = recovery_actions(trace, True, True, opt_out=True)
            self.assertTrue(result.safe)
            self.assertEqual([o.kind for o in result.delays], ["coordinate"])

    def test_next_observation_cannot_move_retry_deadlines(self):
        for source in SOURCES:
            for running, deadline in ((False, 1200), (True, 300 + 7200)):
                for offset in (0, 19):
                    at = deadline + offset
                    pair = completion_pair(source, "delivered", at=at, cutoff=at + 10)
                    before, after = [retry_deadline(t, running, at) for t in pair]
                    self.assertTrue(before.safe)
                    self.assertEqual(list(before.delays.values()), [0])
                    self.assertEqual(after.invalid, set(before.delays))


FILTERS = (
    ("checks", "external", "native", lambda d: d.result.event == "check_run"),
    *((name, name, "native", lambda d, name=name: d.result.event == "workflow_run" and d.result.producer == name)
      for name in CONTROL_WORKFLOWS),
    ("branch", "CI", "native", lambda d: d.result.event == "workflow_run"
     and fnmatchcase(d.result.branch or "", "feature/**")),
    ("no hints", "external", "job", lambda d: d.result.event == "check_run" and not d.pr_hints),
    ("app", "external", "job", lambda d: d.result.event == "check_run" and d.result.producer == "external"),
    ("unknown app", None, "job", lambda d: d.result.event == "check_run" and not d.result.producer),
    ("green check", "external", "job", lambda d: d.result.event == "check_run" and d.result.conclusion == "success"),
    ("green workflow", "CI", "job", lambda d: d.result.event == "workflow_run" and d.result.conclusion == "success"),
)


def matrix_pair(source, substitute, stage, predicate, gap=10):
    def result(name, at, run_id):
        event = "workflow_run" if name in CONTROL_WORKFLOWS else "check_run"
        return Completion(at, event, name, HEAD, "feature/topic", run_id=run_id, attempt=1, conclusion="success")

    first = result(source, 2, 41)
    second = result("external" if first.event == "workflow_run" else "CI", 2 + gap, 42)
    deliveries = (Delivery(1, first.second, first, ()),)
    if substitute != "absent":
        deliveries += (Delivery(2, second.second, second, (), cancelled_before_lookup=substitute == "cancelled"),)
    case = Workload(f"{source}/{substitute}", 80, (first, second), deliveries, ((14, "held"), (17, "held")))
    if stage == "native":
        return paired_replay(case, predicate)
    if stage != "job":
        raise ValueError("Unknown filter stage")
    control, candidate = paired_replay(case)
    return control, replace(candidate, skipped=frozenset(d.occurrence for d in candidate.created if predicate(d)))


def percentiles(values):
    ordered = sorted(values)
    return (median(ordered), ordered[ceil(.95 * len(ordered)) - 1]) if ordered else (None, None)


@dataclass
class Projection:
    cost: Accounting
    actions: Actions
    visibility: int = 0

    def timing(self):
        delays = self.actions.delays
        return len(delays), len(self.cost.workload.expected_actions), *percentiles(delays.values())

    def worst(self, control):
        return max(self.actions.extra(control.actions).values(), default=None)

    def qualifies(self, control):
        return (control.actions.safe and self.actions.safe and self.actions.delays.keys() == control.actions.delays.keys()
                and not self.actions.late(control.actions)
                and any((control.cost.saving(self.cost, key) or 0) > 0 for key in ("created", "starts")))

    def comparison(self, control):
        def totals(row):
            return (*(row.cost.total(k) for k in ("created", "executed", "starts", "seconds", "skipped",
                                                  "cancelled", "requests")),
                    len(row.actions.missed), len(row.actions.duplicates), row.visibility)

        left, right = totals(control), totals(self)
        delta = tuple(None if a is None or b is None else a - b for a, b in zip(left, right))
        denominator = self.cost.denominator
        rates = tuple(tuple(None if n is None or not denominator else n / denominator for n in row)
                      for row in (left, right, delta))
        return (left, right, delta, denominator, rates, control.timing(), self.timing(), self.worst(control))


def measure(trace, recovery):
    """Two held reviews on ordinary branches. Each job takes one synthetic second plus actual modeled waits."""
    expected = [Obligation(n, HEAD, "review", origin, i)
                for i, (n, origin) in enumerate(trace.workload.expected_actions, 1)]
    prs = {n: pull(n) for n in (14, 17)}
    for pr in prs.values():
        pr.update(labels=[], requested_reviewers=[])
        pr["head"]["ref"] = "feature/topic"
        pr["base"].update(ref="main", sha="b" * 40)
        for side in ("head", "base"):
            pr[side]["repo"]["id"] = 1
    pages = [[pr] for pr in prs.values()]
    outcomes = []
    dispatched = {}
    visibility = 0

    def jobs(d):
        nonlocal visibility
        lookup = SweepRequests([pages])
        with patch.object(triage_sweep, "gh_text", side_effect=lookup):
            numbers = triage_sweep.resolve_numbers(REPO, "", d.result.head)
        yield Execution(d.occurrence, "resolve", allocation=d.second, completed=d.second + 1, requests=lookup.count)
        end = d.second + 2
        listing = [{"workflow_runs": list(dispatched.values())}]
        for number in numbers:
            pr = prs[number]
            at = d.second + 2
            since = "2026-12-17T09:00:00Z"
            timeline = [{"event": "reviewed", "submitted_at": since, "user": {"login": "Copilot"}}]
            thread = {"comments": [{"author": {"login": "Copilot", "__typename": "Bot"}}]}
            reads = SweepRequests([listing, listing, listing, pr])
            with patch.object(triage_sweep, "gh_text", side_effect=reads):
                action, _, actor = triage_sweep.plan(pr, timeline, lambda: [thread],
                                                     lambda: triage_sweep.fetch_triage_runs(REPO),
                                                     lambda user: user == "owner")
                if action == "dispatch":
                    snapshot = triage_sweep.fetch_dispatched_triage_runs(REPO, since)
                    if triage_sweep.publication_blocker(REPO, pr, triage_sweep._runs_for(snapshot, number)):
                        raise AssertionError("Unexpected competing writer")
            requests = reads.count
            wait = 0
            if action == "dispatch":
                command = triage_sweep.dispatch_command(REPO, "main", number, pr["head"]["sha"], actor)
                with patch.object(subprocess, "run") as send:
                    triage_sweep.run_gh(command, False)
                context = json.loads(next(arg.removeprefix("aw_context=") for arg in send.call_args.args[0]
                                          if arg.startswith("aw_context=")))
                if (context["repo"], context["item_number"], context["pr_head_sha"]) != (REPO, str(number), HEAD):
                    raise AssertionError("Dispatch targeted the wrong PR or revision")
                run = {"id": number, "created_at": since, "display_title": f"SDD review triage: PR #{number}",
                       "status": "queued"}
                polls = SweepRequests([listing, [{"workflow_runs": [run]}]])
                clock = [0]
                with patch.object(triage_sweep, "gh_text", side_effect=polls), \
                        patch.object(triage_sweep.time, "monotonic", side_effect=lambda: clock[0]):
                    if not triage_sweep.wait_until_dispatched(
                            lambda: triage_sweep.fetch_dispatched_triage_runs(REPO, since),
                            number, since, {r["id"] for r in snapshot},
                            lambda delay: clock.__setitem__(0, clock[0] + delay)):
                        raise AssertionError("Dispatch never listed")
                dispatched[number] = run
                requests += send.call_count + polls.count
                wait = clock[0]
                visibility += wait
                obligation = next(o for o in expected if o.pr == number)
                outcomes.append(Outcome(obligation, at, f"{d.occurrence}:{number}", delivery=d.occurrence))
            yield Execution(d.occurrence, "writer", pr=number, allocation=at - 1, completed=at + wait, requests=requests)
            end = max(end, at + wait)
        if recovery:
            for number in numbers:
                read = SweepRequests([prs[number]])
                api = ci_tests.github.GitHub(REPO, read, triage_sweep)
                try:
                    api.snapshot(number)
                except ci_tests.recovery.Ineligible:
                    yield Execution(d.occurrence, "recover", pr=number, allocation=end, completed=end + 1,
                                    requests=read.count)
                else:
                    raise AssertionError("Ordinary branch unexpectedly eligible for automatic repair")

    cost = account(trace, jobs)
    return Projection(cost, match_actions(expected, outcomes, trace.workload.cutoff), visibility)


class CandidateMatrixTest(unittest.TestCase):
    def test_each_filter_with_overlap_missing_and_cancelled_substitutes(self):
        rows = {}
        for name, source, stage, predicate in FILTERS:
            for substitute in ("delivered", "absent", "cancelled"):
                for recovery in (False, True):
                    with self.subTest(name=name, substitute=substitute, recovery=recovery):
                        control, candidate = matrix_pair(source, substitute, stage, predicate)
                        self.assertEqual(control.results, candidate.results)
                        before, after = [measure(t, recovery) for t in (control, candidate)]
                        covered = substitute == "delivered"
                        self.assertEqual(before.timing(), (2, 2, 2.5, 3))
                        self.assertEqual(after.timing(), (2, 2, 12.5, 13) if covered else (0, 2, None, None))
                        self.assertEqual(after.worst(before), 10 if covered else None)
                        self.assertEqual(after.qualifies(before), covered)
                        self.assertEqual(after.actions.missed, set() if covered else set(before.actions.delays))
                        self.assertEqual(before.cost.saving(after.cost, "created"), int(stage == "native"))
                        self.assertEqual(before.cost.saving(after.cost, "starts"), 5 if recovery else 3)
                        self.assertEqual(before.cost.saving(after.cost, "skipped"), -int(stage == "job"))
                        self.assertEqual(after.cost.total("cancelled"), int(substitute == "cancelled"))
                        self.assertEqual(before.cost.denominator, 1 if substitute == "absent" else 2)
                        comparison = after.comparison(before)
                        extra = 2 if recovery else 0
                        self.assertEqual(comparison[2], (int(stage == "native"), 1, 3 + extra,
                                         (3 if covered else 13) + extra, -int(stage == "job"), 0,
                                         (4 if covered else 16) + extra, 0 if covered else -2, 0, 0 if covered else 10))
                        key = stage, substitute, "CI" if recovery else "no-CI"
                        self.assertEqual(rows.setdefault(key, comparison), comparison)
        for key, row in rows.items():
            print(*key, "control, variant, savings, N, rates, timing, worst:", *row)

    def test_no_credit_for_zero_saving_unknown_safety_or_late_delivery(self):
        before, same = [measure(t, False) for t in matrix_pair("external", "delivered", "job", lambda d: False)]
        self.assertFalse(same.qualifies(before))
        for gap in (60, 61):
            control, candidate = matrix_pair("external", "delivered", "native", lambda d: d.result.event == "check_run",
                                             gap=gap)
            before, after = [measure(t, False) for t in (control, candidate)]
            self.assertEqual(after.qualifies(before), gap == 60)
            after.actions.unknown.update(after.actions.delays)
            self.assertFalse(after.qualifies(before))

    def test_comparison_keeps_unknown_accounting_and_empty_workload_rates_undefined(self):
        before, after = [measure(t, False) for t in matrix_pair("external", "delivered", "native",
                                                                lambda d: d.result.event == "check_run")]
        after.cost.gaps.add("seconds")
        left, right, delta, denominator, rates, *_ = after.comparison(before)
        self.assertIsNotNone(left[3])
        self.assertIsNone(right[3])
        self.assertIsNone(delta[3])
        self.assertEqual(delta[2], before.cost.saving(after.cost, "starts"))
        self.assertEqual([row[3] for row in rates], [left[3] / denominator, None, None])
        empty = replace(after, cost=replace(after.cost, workload=replace(after.cost.workload, deliveries=())))
        self.assertEqual(empty.cost.denominator, 0)
        self.assertTrue(all(rate is None for row in empty.comparison(before)[4] for rate in row))

    def test_percentile_uses_nearest_rank_not_maximum(self):
        self.assertEqual(percentiles(range(1, 21)), (10.5, 19))
        self.assertEqual(percentiles([]), (None, None))

    def test_retained_workflow_matches_control_even_without_a_substitute(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'^\s*- cron: "([^"]+)"', workflow, re.M), ["8,23,38,53 * * * *"])
        self.assertIn("HEAD_SHA: ${{ github.event.workflow_run.head_sha || github.event.check_run.head_sha || '' }}",
                      workflow)
        recover, writer = workflow.split("\n  recover:\n")[1].split("\n  sweep:\n")
        self.assertIn("vars.SDD_AUTO_FIX_CI == 'on'", recover)
        self.assertIn("needs.sweep.result == 'success'", recover)
        self.assertIn("SDD_AUTO_CONTINUE: ${{ vars.SDD_AUTO_CONTINUE }}", writer)
        for block in (recover.split("    runs-on:")[0], writer.split("START_WAITER:")[1]):
            events = re.search(r"contains\(fromJSON\('(\[.*?\])'\), github.event_name\)", block)
            self.assertIsNotNone(events)
            self.assertTrue({"workflow_run", "check_run"} <= set(json.loads(events[1])))
        for source in (*SOURCES, None):
            for substitute in ("delivered", "absent", "cancelled"):
                control, _ = matrix_pair(source, substitute, "native", lambda d: False)
                integrated = workflow_trace(control.workload)
                self.assertEqual(integrated.created, control.created)
                self.assertEqual(integrated.observations, control.observations)
                for recovery in (False, True):
                    before, after = [measure(t, recovery) for t in (control, integrated)]
                    self.assertTrue(after.actions.safe)
                    self.assertEqual(after, before)
                    self.assertEqual(after.worst(before), 0)
