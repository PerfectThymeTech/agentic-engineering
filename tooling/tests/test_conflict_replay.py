"""Simulated SDD conflicts scheduling at d071f5d, not live runner timings."""

import unittest
from collections import Counter
from dataclasses import dataclass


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
