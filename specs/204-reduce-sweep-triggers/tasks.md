# Tasks: Audit SDD sweep completion triggers

**Input:** [Spec](spec.md), [plan](plan.md), [data model](data-model.md),
[comparison contract](contracts/comparison.md) and [quickstart](quickstart.md).
Paths are repository-relative; `research.md` is this feature's report.
After approval, write the failing assertion first for each behavior change,
then make it pass within the same task. Keep the existing protections green.

## Phase 1: Setup

- [X] T001 Pin the pre-change sweep revision, active subscriptions, existing exclusions and #185 integration state in `specs/204-reduce-sweep-triggers/research.md` (FR-001, FR-007).
  Check: compare the recorded revision manually to `.github/workflows/sdd-triage-sweep.yml`
  and the #185 proposal. Distinguish live and modeled behavior. Run
  `python3 -m unittest tooling.tests.test_sweep_replay -v` (quickstart);
  confirm all nine #172 effects, recording the control totals in `research.md`.

## Phase 2: Foundational replay

- [X] T002 Test and add paired traces in `tooling/tests/test_sweep_replay.py` (FR-002).
  Use `Workload.policy revision`, `Workload.cutoff`, `Workload.expected actions`,
  `Delivery.Unique occurrence`, `Delivery.run/check ID`, `Delivery.attempt`,
  `Delivery.head SHA` and `Delivery.PR hints`
  from [data-model.md](data-model.md). Freeze the current control separately
  from #172's historical baseline. Verify parity with actual subscriptions
  and admission. Vary notification delivery without deleting external facts.
  Check: `python3 -m unittest tooling.tests.test_sweep_replay -v` (quickstart)
  reproduces the control twice; removing one of two same-head deliveries
  leaves both results visible at their original times and upstream runs intact.

## Phase 3: US1 — Identify useful completions (P1, MVP)

**Goal and independent test:** Attribute a known effect and distinguish it
from an unknown producer or outcome without claiming a saving.

- [X] T003 [US1] Complete the observed inventory in `specs/204-reduce-sweep-triggers/research.md` using #201 coverage rules (FR-001, FR-004, SC-001).
  Map external, Actions and unknown checks plus CI, gates and triage
  separately to eligible consumers, observed effects, substitutes and gaps.
  Check: run the offline #201 command in [quickstart.md](quickstart.md);
  both rates are three starts per push. Manually trace both issue windows
  to their sources and exclusions; neither implies an allocation or a saving.
- [X] T004 [US1] Test and implement comparison accounting in `tooling/tests/test_sweep_replay.py` per [contracts/comparison.md](contracts/comparison.md) (FR-004).
  Use `Execution.Workflow/run ID`, `Execution.attempt`, `Execution.PR`, `Execution.allocation`,
  `Execution.cancellation` and `Execution.request counts` from [data-model.md](data-model.md).
  Count mocked sweep requests including pages and retries, not report reads.
  Check: `python3 -m unittest tooling.tests.test_sweep_replay -v` (quickstart)
  distinguishes non-creation, execution, job skip, pending replacement,
  cancellation before/after start, holds and missing evidence. Confirm raw
  counts, runner time and rates use the same original workload on both sides.

## Phase 4: US2 — Preserve timely recovery (P1)

**Goal and independent test:** Reject lost, late or unauthorized effects
even when totals look better. Run each candidate against the same histories.

- [X] T005 [US2] Test and add per-action matching and timing in `tooling/tests/test_sweep_replay.py` (FR-005, SC-002–003).
  Follow [data-model.md](data-model.md) for `Obligation.PR number`,
  `Obligation.current revision`, `Obligation.action kind`,
  `Obligation.originating decision/review/session/incident ID`, `Obligation.eligible time`,
  `Obligation.applicable deadline`, `Outcome.Obligation`, `Outcome.action time`
  and `Outcome.dispatch identity`. Distinguish retries, batches, duplicates,
  missing actions and incomplete evidence before aggregating.
  Add a regression: two distinct replies on the same PR revision plus a
  duplicate delivery of one reply must yield exactly two actions, one per
  reply. Missing metadata must remain unknown, not zero or inferred.
  Check: `python3 -m unittest tooling.tests.test_sweep_replay -v` (quickstart)
  accepts +60 but rejects +61 seconds on one unbounded action despite a better
  median, excludes external queue time only and grants no extra deadline grace.
- [X] T006 [US2] Test notification loss and discovery in `tooling/tests/test_sweep_replay.py` (FR-002–003, FR-007).
  Exercise successful and failed external checks with absent, malformed or
  misleading hints, multiple pages of same-head PRs, forks, changed heads,
  queue branches and merge groups. Include duplicate, reordered, cancelled
  and sole signals, coalescing behind an active writer and empty/failed reads.
  Check: `python3 -m unittest tooling.tests.test_sweep_replay -v` (quickstart)
  covers every eligible PR once, no stale or unauthorized writes or displaced
  useful work, and detects a deliberately lost only signal.
- [ ] T007 [US2] Test timed review and decision recovery in `tooling/tests/test_sweep_replay.py` using existing triage helpers (FR-003, FR-005, FR-007).
  Cover conflict resolution after a missed request, held and late reviews
  inside and outside the wait, trusted inline/grouped replies during triage,
  untrusted replies, gate refresh, index changes, notices and lost substitutes.
  Check: `python3 -m unittest tooling.tests.test_sweep_replay tooling.tests.test_gates.TriageSweepTest -v`
  (quickstart) preserves the 20-second check, ten-minute cap and final check,
  independent reviews, active writer, dispatch visibility and human stops.
- [ ] T008 [US2] Test both shutdown races and recovery modes in `tooling/tests/test_sweep_replay.py` using the existing continuation and CI fixtures (FR-003, FR-005, FR-007).
  Apply suppression to the initial pause observations too. Cross inactive
  and opted-in #185 coordination with optional CI off/on, including clean
  results closing incidents, retry deadlines, manual takeover and opt-outs.
  Check: run the sweep, continuation and CI suites in [quickstart.md](quickstart.md).
  Each eligible race relays once within one minute, never early or after
  extending the five-minute wait. Preserve the first applicable observation
  at 20 minutes/two hours, no disabled writes and no lost coordination.

## Phase 5: US3 — Adopt or decline a reduction (P1)

**Goal and independent test:** Demonstrate correct accounting for a job-only
filter and reject a cheaper but unsafe policy. Verify the integrated result.

- [ ] T009 [US3] Test and run the candidate matrix in `tooling/tests/test_sweep_replay.py` and publish projected rows in `specs/204-reduce-sweep-triggers/research.md` (FR-002–006, SC-001–004).
  Compare whole check removal first, each named workflow separately, narrower
  supported filters and any proposed combination. Include normal overlap
  and missed/cancelled substitutes on both sides without cron or manual help.
  Check: `python3 -m unittest tooling.tests.test_sweep_replay -v` (quickstart)
  reproduces all [contract](contracts/comparison.md) metrics including sample
  sizes, median/p95, worst delay, uncovered obligations and both avoided counts.
  Reject zero saving and unknown coverage; a job skip prevents no creation.
- [ ] T010 [US3] Bind the final decision to `.github/workflows/sdd-triage-sweep.yml` with regression tests in `tooling/tests/test_sweep_replay.py` and record the integrated comparison in `specs/204-reduce-sweep-triggers/research.md` (FR-005–008, SC-001–004).
  Recheck the base and #185. Only if proven, test first and apply the smallest
  reduction, preferring checks and native filtering; align grouping with
  admission. Otherwise leave the workflow untouched, test the required
  retention and name missing producer/PR/revision/consumer handoffs for #205.
  Check: run the focused suites and applicable CI checks in [quickstart.md](quickstart.md).
  Confirm each decision matches the deployed rules under test, all nine and
  additional effects survive, controls and schedule are unchanged and any
  shipped filter has a positive replay saving and a timely substitute or
  proof of irrelevance.

## Phase 6: Operator guidance and cross-cutting validation

- [ ] T011 Document retained triggers, actual decision, fallback, manual recovery, regression signals and rollback in `docs/setup.md` (FR-008, SC-005).
  Check: repeat [quickstart.md](quickstart.md) and log outcomes with
  `gates.py log`. Manually follow the guide to distinguish skips from
  prevented runs, find a targeted recheck and restore the prior policy
  by reviewed revert, or confirm no workflow rollback is needed.

## Dependencies and implementation strategy

T001 → T002 → US1 (T003–T004) → US2 (T005–T008) → US3 (T009–T010)
→ T011. Deliver the inventory and accounting first; they authorize no filter.
Tasks share the report or replay and are sequenced for one push each.
Parallelize read-only verification instead: compare observed sources with
fixture rates for US1, run recovery and triage suites separately for US2,
and compare operator guidance with the integrated replay for US3.
