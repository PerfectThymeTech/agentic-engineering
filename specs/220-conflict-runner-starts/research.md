# Conflict scan starts: no demonstrated saving

**Stop before implementation.** Neither recorded trace contains a pending
scan that the proposed native policy would prevent from starting. Even
granting safe admission for the feature branch, it ties both baselines.
Leave [the direct #202 workflow](../../.github/workflows/sdd-conflicts.yml)
unchanged. No additional workflow, collector, lookup job or live trial.

## Recorded inputs and observations

Retain both [original traces, including job IDs and cancellations](../202-scope-conflict-scans/research.md#pass-4-replay-inputs).
Attempt 1, 2026-12-17, offsets from first workflow creation, not pickup.
No new recorded traces.

| Ref | Offsets (s) | Actions run IDs in order | Confirmed starts | Skips | Cancelled, allocation unknown | Known runner seconds |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `main` | 0, 105 | 50032420651, 50032734471 | 3 | 0 | 1 | 98 |
| `copilot/feature-sdd-conflict-scans` | 0, 98, 160 | 50034607834, 50034898895, 50035081100 | 2 | 3 | 1 | 41 |

These [observations](../202-scope-conflict-scans/research.md#live-observations-not-an-experiment)
are not matched before/after runs. Following [#201](../201-measure-actions-latency/research.md#run-and-job-boundaries),
a timestamp alone does not prove pickup. The cancelled jobs lack runner and
step evidence. Live reads, correlated notice delays and spare capacity are
unknown. Neither long waits nor matching runner labels establish equal capacity.

## Deterministic comparison

Use the [existing replay](../../tooling/tests/test_conflict_replay.py) with
the same fixture heads and PR states, initially idle independent FIFO runners,
20 s per conflict scan and 90 s per freshness check, including 15 s settling.
Drain each trace. Count runner seconds as the sum of job durations, not wall
time. Delay runs from fixture eligibility to publication at job end.

- **Original** (`d071f5d`, `baseline`): full scans; one pending job per
  group, with a newer arrival displacing that pending job only.
- **#202** ([merged #211](https://github.com/PerfectThymeTech/agentic-engineering/pull/211),
  `replay`): exact head/base discovery on non-default pushes, full default
  and manual scans, independent freshness. Each group keeps up to 100 pending jobs.
- **Proposal** (prediction, not run): give the [bounded caller](../202-scope-conflict-scans/research.md#historical-option-bounded-replacement-eligibility)
  the best case: one pending run per proven interchangeable non-default
  branch, no extra job or dispatch, otherwise #202. No such proof is assumed
  for deployment. Without proof every row stays at #202.

Triples are **original / #202 / proposal**. Workflow creations and notice
delays are the same across all three. Each push creates one workflow even
when cancelled; separate lookup jobs, extra workflows and active cancellations
are zero throughout. Reads are simulated API requests, not production counts.

| Workload, offsets (s) | Workflows | Jobs started | Pending cancellations | Skipped jobs | Reads | Runner seconds | Notices; delays (s) |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| Recorded `main` 0/105 | 2 | 4 / 4 / 4 | 0 / 0 / 0 | 0 / 0 / 0 | 21 / 23 / 23 | 220 / 220 / 220 | 2; 20, 20 |
| Recorded `copilot/*` 0/98/160 | 3 | 3 / 3 / 3 | 0 / 0 / 0 | 3 / 3 / 3 | 9 / 15 / 15 | 60 / 60 / 60 | 3; 20, 20, 20 |
| Synthetic `main` 0/30/60 | 3 | 5 / 6 / 6 | 1 / 0 / 0 | 0 / 0 / 0 | 26 / 35 / 35 | 240 / 330 / 330 | 2; 20, 20 |
| Synthetic `copilot/topic` 0/1/2 | 3 | 2 / 3 / 2 | 1 / 0 / 1 | 3 / 3 / 2 | 6 / 13 / 9 | 40 / 60 / 40 | 1; 18 |
| Synthetic `alpha`/`beta`/`other` 0/16/17 | 3 | 2 / 3 / 3 | 1 / 0 / 0 | 3 / 3 / 3 | 8 / 12 / 12 | 40 / 60 / 60 | 2; 20, 24 |

On recorded `main` both jobs finish by 90 s, before 105 s; full work is
also ineligible. On the recorded feature branch, scans finish at 20, 118
and 180 s. No freshness job holds the caller. There is no pending overlap
to remove. A job that checks for supersession has already cost a start.

The synthetic `main` regression is one **freshness** start. For the feature
burst, both single-slot policies keep the active scan and the last push.
The proposal cancels the middle workflow before job admission, not a
running job: only two freshness skips. Replaying the surviving 0/2 s pushes
with #202 discovery gives 9 reads. This saves one synthetic start versus
#202, **none versus the original**. For independent branches the original
full scan could cover `beta` after `other` displaced it; a targeted `other`
scan cannot. Preserving `beta` costs one start. The mixed fixture's 52 → 42
reads at 10 → 10 starts likewise do not demonstrate runner savings.

## Coverage and recovery

Reproduce from the repository root:

```sh
python3 -m unittest tooling.tests.test_conflict_replay tooling.tests.test_pr_state.ConflictNoticeTest tooling.tests.test_pr_state.HarnessNoticeTest
```

66 tests passed against the unchanged workflow. The fixtures check case
collisions, changing default roles, ambiguous refs, partial or failed lookups,
exact head and base matches, moving heads, writer serialization, independent
freshness and repeatable full/manual recovery. Overflow explicitly leaves
a gap until reconciliation. These tests do not certify the hypothetical
caller. Native group names ignore case; a check inside a job comes too late
to protect a distinct pending ref or role. Never replace uncertain work.

**Future observation only, separately authorized:** limit read-only review
to this repository's next 24 hours or 50 conflict runs, whichever comes first.
Use existing attempt, job and notice records; retain ref, role, revision,
timing and gaps. Replay identical inputs against both baselines. Report
unmatched capacity and incomplete coverage as inconclusive. Do not activate
without measured benefit, verified coverage and explicit maintainer approval.

**Rollback:** nothing to revert now. For any future authorized change, stop
on a missed, duplicate, stale or ineligible notice or reminder, unsafe
replacement, active cancellation or uncertain coverage. Restore #202's
non-replacing route, let active writers finish, then [run SDD conflicts
manually on the default branch](../../docs/setup.md#conflict-scans-and-recovery).
Verify both jobs and reconcile outstanding notices and reminders before retrying.
