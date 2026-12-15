"""Deterministic queue accounting, not a prediction of GitHub runner availability.

The baseline is sdd-triage-sweep.yml at c698dfee. Each burst starts with a
running check. The other events arrive while it is publishing, and all their
lookups finish before its lock is released. Separate bursts do not overlap.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import unittest


WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/sdd-triage-sweep.yml"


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
    resolve: int = 0
    sweep: int = 0
    redundant: int = 0
    waits: Counter = field(default_factory=Counter)
    effects: list = field(default_factory=list)

    @property
    def jobs(self):
        """Runner allocations for the sweep family, excluding upstream and downstream workflows."""
        return self.resolve + self.sweep + self.waits["review_jobs"] + self.waits["shutdown_jobs"]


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


def replay(admit=baseline, *, replace_pending=True):
    counts = Counts()
    for burst in BURSTS:
        # Upstream harness workflows exist even if their completion is ignored.
        counts.runs += sum(e.source in ("gates", "ci", "queue") for e in burst)
        counts.runs += len(burst)
        admitted = admit(burst)
        counts.resolve += len(admitted)
        writers = defaultdict(list)
        seen = {}
        for event in admitted:
            if event.source == "review":
                counts.waits["review_jobs"] += 1
                counts.waits["review_seconds"] += event.wait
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
                        if change[0] == pr and change not in counts.effects:
                            counts.effects.append(change)
                            if change[1] != "notice":
                                counts.runs += 1  # one downstream triage run, listed on the first retry
                                counts.waits["visibility_seconds"] += 5

    # The two shutdown timelines exercised end-to-end in test_continuation_wait.
    # The first observation schedules a waiter; the second finds it listed.
    for pr, first, last, used in ((21, -146, -117, 2), (22, -36, -20, 7)):
        counts.runs += 2  # upstream harness checks
        counts.waits["shutdown_jobs"] += 1
        counts.runs += 1  # separate waiter
        now = first
        while now < 0:
            now += 30
        counts.waits["shutdown_seconds"] += now - first
        for second in (first, last, now):
            counts.runs += 1
            counts.resolve += 1
            counts.sweep += 1
            if second >= 0:
                counts.effects.append((pr, f"relay {used + 1}"))
    return counts


class SweepReplayTest(unittest.TestCase):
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
