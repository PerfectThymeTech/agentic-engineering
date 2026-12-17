"""SDD conflicts admission and simulated scheduling, not live runner timings."""

import os
import re
import subprocess
import textwrap
import unittest
from collections import Counter
from contextlib import redirect_stdout
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from tooling.ci import notify


GITHUB = Path(__file__).resolve().parents[2] / ".github"
WORKFLOW = GITHUB / "workflows/sdd-conflicts.yml"
CALLER = GITHUB / "workflows/sdd-conflicts-push.yml"


def job_script(job):
    return textwrap.dedent(job.rsplit("run: |\n", 1)[1])


def route(job, branch, default="main", event="push", deleted="false", ref=None, deadline="480"):
    """Run the actual last step with the notifier and real waits stubbed out."""
    env = dict(GITHUB_EVENT_NAME=event, GITHUB_REF=f"refs/heads/{branch}",
               PUSH_REF=f"refs/heads/{branch}" if ref is None else ref, DEFAULT_BRANCH=default,
               DELETED=deleted, SDD_CONFLICT_DEADLINE=deadline)
    stubs = 'python3() { printf "%s\\n" "$@"; }\nsleep() { :; }\n'
    return subprocess.run(["bash", "-c", stubs + job_script(job)], env=env, capture_output=True, text=True)


class ConflictWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.workflow = WORKFLOW.read_text(encoding="utf-8")
        self.conflicts, self.harness = self.workflow.split("\n  conflicts:\n")[1].split("\n  harness:\n")

    def test_complementary_branch_only_routes_and_local_call(self):
        caller = CALLER.read_text(encoding="utf-8")
        self.assertEqual(caller.split("\non:\n")[1].split("\n\n")[0],
                         '  push:\n    branches:\n      - "[a-z0-9]+"')
        self.assertEqual(self.workflow.split("\non:\n")[1].split("\n\n")[0],
                         '  push:\n    branches-ignore:\n      - "[a-z0-9]+"\n'
                         '      - "gh-readonly-queue/**"\n  workflow_dispatch:\n  workflow_call:')
        self.assertEqual(caller.split("\njobs:\n")[1].strip(), "scan:\n    uses: ./.github/workflows/sdd-conflicts.yml")
        for workflow in (caller, self.workflow):
            self.assertEqual(re.findall(r"^ +([\w-]+: (?:read|write))$", workflow, re.M),
                             ["contents: read", "pull-requests: write", "issues: write"])
            self.assertEqual(workflow.count("permissions:"), 1)

    def test_only_eligible_equivalent_pushes_can_replace_pending_work(self):
        caller = CALLER.read_text(encoding="utf-8")
        group = " ".join(caller.split("\nconcurrency:\n")[1].split("\njobs:")[0].split())
        self.assertEqual(group, "group: >- ${{ github.actor && github.actor != 'dependabot[bot]' && "
                         "toJSON(github.event.deleted) == 'false' && github.event.ref && "
                         "github.event.ref == github.ref && github.event.repository.default_branch && "
                         "format('sdd-conflicts-push-{0}-{1}', github.ref, "
                         "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)) || "
                         "format('sdd-conflicts-isolated-{0}', github.run_id) }} cancel-in-progress: false")
        self.assertNotIn("\nconcurrency:", self.workflow)

    def test_independent_writer_queues_and_lint_exception(self):
        self.assertEqual(re.findall(r"^\s*queue: (.*)$", self.workflow, re.M), ["max", "max"])
        self.assertNotIn("needs:", self.workflow)
        for job, group in ((self.conflicts, "sdd-conflicts"), (self.harness, "sdd-harness-freshness")):
            self.assertIn("    concurrency:\n      group: " + group +
                          "\n      cancel-in-progress: false\n      queue: max\n", job)
            self.assertIn("    timeout-minutes: 10\n", job)
            self.assertIn("          persist-credentials: false\n", job)
            self.assertIn("github.actor != 'dependabot[bot]' && github.event.deleted != true", job)
            self.assertNotIn("${{", job_script(job))
        self.assertIn("github.event_name == 'workflow_dispatch' ||", self.harness)
        self.assertNotIn("github.ref == format(", self.conflicts)
        lint = (GITHUB / "actionlint.yaml").read_text(encoding="utf-8")
        self.assertIn('  .github/workflows/sdd-conflicts.yml:\n    ignore:\n'
                      '      - \'^unexpected key "queue" for "concurrency" section\\. '
                      'expected one of "cancel-in-progress", "group"$\'\n', lint)

    def test_exact_scope_and_freshness_even_when_actions_ignores_case(self):
        for key, expression in (("DEFAULT_BRANCH", "github.event.repository.default_branch"),
                                ("PUSH_REF", "github.event.ref"), ("DELETED", "toJSON(github.event.deleted)")):
            self.assertIn(f"{key}: ${{{{ {expression} }}}}", self.workflow)
        for branch, default, event, full in (
            ("main", "main", "push", True), ("Main", "main", "push", False),
            ("main", "Main", "push", False), ("release/1", "release/1", "push", True),
            ("fix", "main", "push", False), ("Fix", "main", "push", False),
            ("topic/$USER;echo'\"&", "main", "push", False), ("-dash", "main", "push", False),
            ("topic", "", "workflow_dispatch", True),
        ):
            with self.subTest(branch=branch, default=default, event=event):
                for job, mode in ((self.conflicts, "conflict"), (self.harness, "harness")):
                    result = route(job, branch, default, event)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    expected = ["tooling/ci/notify.py", mode]
                    if not full:
                        expected = expected + [f"--branch={branch}"] if mode == "conflict" else []
                    self.assertEqual(result.stdout.splitlines(), expected)

    def test_uncertain_push_never_becomes_full(self):
        for missing in (dict(default=""), dict(ref=""), dict(ref="refs/heads/other"), dict(deleted="null"),
                        dict(event="unexpected")):
            for job in (self.conflicts, self.harness):
                with self.subTest(missing=missing, job=job.splitlines()[0]):
                    result = route(job, "main", **missing)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Actions → SDD conflicts → Run workflow", result.stdout)
                    self.assertNotIn("notify.py", result.stdout)

    def test_checkout_and_settling_share_the_deadline(self):
        self.assertNotEqual(route(self.conflicts, "main", deadline="").returncode, 0)
        before_checkout = self.conflicts.split("uses: actions/checkout")[0]
        self.assertIn('python3 -c \'import time; print(f"SDD_CONFLICT_DEADLINE={time.monotonic() + 480}")\''
                      ' >> "$GITHUB_ENV"', before_checkout)
        for event, now, deadline, remaining in (("push", 20, "480", 445), ("workflow_dispatch", 20, "480", 460),
                                                 ("push", 465, "480", None), ("push", 481, "480", None),
                                                 ("push", 20, "nan", None), ("push", 20, "", None)):
            with self.subTest(event=event, now=now, deadline=deadline):
                def settle(seconds):
                    nonlocal now
                    now += seconds

                with (
                    patch.dict(os.environ, GITHUB_REPOSITORY="o/r", GITHUB_EVENT_NAME=event,
                               SDD_CONFLICT_DEADLINE=deadline),
                    patch.object(notify.time, "sleep", side_effect=settle) as sleep,
                    patch.object(notify.time, "monotonic", side_effect=lambda: now),
                    patch.object(notify, "gh", return_value="[[]]") as gh,
                    redirect_stdout(StringIO()) as output,
                ):
                    code = notify.main(["conflict"])
                if remaining is None:
                    self.assertEqual(code, 1)
                    self.assertIn("Actions → SDD conflicts → Run workflow", output.getvalue())
                    sleep.assert_not_called()
                    gh.assert_not_called()
                else:
                    self.assertEqual(code, 0)
                    self.assertEqual(sleep.call_count, int(event == "push"))
                    self.assertEqual(gh.call_args.kwargs["timeout"], remaining)


@dataclass(frozen=True)
class Push:
    second: int
    branch: str = "main"
    opens: tuple[int, str] | None = None
    deleted: bool = False


FIRST = (11, "a" * 40)
SECOND = (12, "b" * 40)
STAGGERED = (Push(0, opens=FIRST), Push(30, opens=SECOND), Push(60))
JOB_SECONDS = {"conflicts": 20, "harness": 90}


class Replay:
    def __init__(self, events):
        self.runs = len(events)
        self.starts = {"conflicts": [], "harness": []}  # (run number, start second)
        self.replaced = []
        self.skipped = []
        self.reads = {"conflicts": Counter(), "harness": Counter()}
        self.posts = []
        self.delays = []


def baseline(events):
    """Chronological branch pushes, one independent runner per old job group."""
    result = Replay(events)
    for job, duration in JOB_SECONDS.items():
        starts = result.starts[job]
        for run, push in enumerate(events, 1):
            if push.deleted or (job == "harness" and push.branch.lower() != "main"):
                result.skipped.append((job, run))
                continue
            # Only the last reservation can still be pending. A replacement
            # inherits its slot without delaying or cancelling the active job.
            if starts and starts[-1][1] > push.second:
                pending, _ = starts.pop()
                result.replaced.append((job, pending))
            available = starts[-1][1] + duration if starts else 0
            starts.append((run, max(push.second, available)))

    # Single-page fixtures: local PRs into main stay conflicted from opening.
    # Sample after push settling and model publication at conflict job end.
    opened = {push.opens: push.second for push in events if push.opens}
    notified = set()
    for job, starts in result.starts.items():
        reads = result.reads[job]
        for _, start in starts:
            reads["pulls"] += 1
            if job == "harness":
                # All three watched paths share one change; no ancestry comparisons.
                reads.update(repo=1, commits=3)
            for key, since in opened.items():
                if since > start + 15:
                    continue
                reads["detail"] += 1
                if job == "harness":
                    continue
                reads["comments"] += 1
                if key not in notified:
                    notified.add(key)
                    published = start + JOB_SECONDS[job]
                    result.posts.append((key, published))
                    result.delays.append(published - since)
    return result


class ConflictBaselineTest(unittest.TestCase):
    def test_staggered_default_pushes_replace_only_pending_freshness(self):
        result = baseline(STAGGERED)
        self.assertEqual(result.runs, 3)
        self.assertEqual(result.starts["conflicts"], [(1, 0), (2, 30), (3, 60)])
        self.assertEqual(result.starts["harness"], [(1, 0), (3, 90)])
        self.assertEqual(result.replaced, [("harness", 2)])
        self.assertEqual(result.skipped, [])
        self.assertEqual(result.reads["conflicts"], {"pulls": 3, "detail": 5, "comments": 5})
        self.assertEqual(result.reads["harness"], {"repo": 2, "commits": 6, "pulls": 2, "detail": 3})
        self.assertEqual(result.posts, [(FIRST, 20), (SECOND, 50)])
        self.assertEqual(result.delays, [20, 20])

    def test_skips_do_not_displace_pending_conflicts_or_consume_reads(self):
        result = baseline((Push(0, "feature", FIRST), Push(16, "other", SECOND), Push(17, "feature"),
                           Push(18, "obsolete", deleted=True)))
        self.assertEqual(result.runs, 4)
        self.assertEqual(result.starts["conflicts"], [(1, 0), (3, 20)])
        self.assertEqual(result.starts["harness"], [])
        self.assertEqual(result.replaced, [("conflicts", 2)])
        self.assertCountEqual(result.skipped, [("harness", i) for i in range(1, 5)] + [("conflicts", 4)])
        self.assertEqual(result.reads["conflicts"], {"pulls": 2, "detail": 3, "comments": 3})
        self.assertEqual(result.reads["harness"], {})
        self.assertEqual(result.posts, [(FIRST, 20), (SECOND, 40)])
        self.assertEqual(result.delays, [20, 24])
