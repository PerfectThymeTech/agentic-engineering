# Tasks: Reduce Actions queue delays

**Input**: [Spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [contract](contracts/sweep.md) and [quickstart](quickstart.md).

Write each regression before the matching change and push them together
with the task ticked. Run the quickstart actionlint command for every YAML
change. No live dispatch or change outside this dedicated feature.

## Phase 1: Setup

Existing harness, test runner and local fixture conventions suffice. No
dependency or scaffolding change.

## Phase 2: Foundation

Use the existing mocked `gh` boundary and controlled clock. Freeze the
baseline with the first replay task below, before changing the workflow.

## Phase 3: User Story 1 - Preserve real work during bursts (P1)

**Goal and independent test:** Replay overlapping evaluations while a writer
is active. Only one equivalent follow-up starts; distinct work survives.

- [X] T001 [US1] Freeze the baseline replay in `tooling/tests/test_sweep_replay.py` with timed bursts, different heads, independent decisions, no-match and no-op events, shared revisions, known targets, queue completions, late reviews and both shutdown races. Track `Replay record` fields from [data-model.md](data-model.md) and explicit effect identities per [contract](contracts/sweep.md#measurement) (FR-008). Check: `python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v` (quickstart) reproduces baseline counts and detects a missing effect.
- [X] T002 [US1] Test first in `tooling/tests/test_sweep_replay.py`, then coalesce only equivalent activity in `.github/workflows/sdd-triage-sweep.yml`; isolate filtered, manual, review and handoff runs and serialize all writers without pending replacement. Scope `.github/actionlint.yaml` to the pinned queue diagnostic; independently validate the exact queue setting. Cover `Activity hint.source run ID` and `Activity hint.head` in [data-model.md](data-model.md) (FR-001, FR-005). Check: `python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v` (quickstart) shows one pending equivalent recheck, no active cancellation and no lost distinct work; pinned actionlint passes.
- [X] T003 [US1] Add stale-head, active-triage, notice and delayed-dispatch cases in `tooling/tests/test_gates.py` and adapt `tooling/tests/test_auto_continue.py` fixtures as needed. Revalidate `Sweep target.head repository`, `Sweep target.branch` and `Sweep target.revision` from [data-model.md](data-model.md) before publication in `tooling/ci/triage_sweep.py` (FR-005). Check: `python3 -m unittest discover -s tooling/tests -p 'test_gates.py' -k TriageSweepTest` and `python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py'` (quickstart) show no stale or duplicate effects and unchanged priority and visibility guards.

## Phase 4: User Story 2 - Remove redundant triggers (P1)

**Goal and independent test:** Compare created workflows and admitted jobs
for synthetic queue, closed, irrelevant and sole recovery events.

- [X] T004 [US2] Extend `tooling/tests/test_sweep_replay.py` before narrowing `.github/workflows/sdd-triage-sweep.yml` subscriptions and job conditions per [contract](contracts/sweep.md#admission). Keep skipped events out of eligible groups; prove CI-independent, failed, late, missed-request, trusted reply, manual and scheduled recovery (FR-002, FR-003). Check: `python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v` (quickstart) distinguishes no run from no allocation and preserves every genuine effect.

## Phase 5: User Story 3 - Route a known PR directly (P1)

**Goal and independent test:** One allocation per direct check and complete
paginated fallback for ambiguous and shared heads.

- [X] T005 [US3] Test direct eligibility, bad inputs, skipped dependencies, failed waits, fork exclusions, drafts, multiple pages and independent targets in `tooling/tests/test_sweep_replay.py`, `tooling/tests/test_gates.py` and `tooling/tests/test_continuation_wait.py`. Feed the same trusted writer matrix directly or via read-only discovery in `.github/workflows/sdd-triage-sweep.yml` and validate scope in `tooling/ci/triage_sweep.py` per `Activity hint.PR number`, `Sweep target.PR number` and `Paused handoff.digest` in [data-model.md](data-model.md) (FR-004, FR-005). Check: `python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v` plus the quickstart sweep and continuation suites give one direct allocation, all matches and no broadening.

## Phase 6: User Story 4 - Avoid unnecessary waiting (P1)

**Goal and independent test:** Fake time proves less runner-held waiting,
20-second review pickup, and timely trusted continuation without cron.

- [X] T006 [US4] Test out-of-order native and recovery arrivals first in `tooling/tests/test_gates.py` and `tooling/tests/test_sweep_replay.py`. In `tooling/ci/triage_sweep.py` and `.github/workflows/sdd-triage-sweep.yml` isolate recovery groups and waiter coverage by `Review request.PR` and `Review request.recovery request time` per [data-model.md](data-model.md). Confirm `Review request.recognized reviewer`, `Review request.latest request time`, `Review request.latest review time` and `Review request.wait creation time` per [data-model.md](data-model.md) before early exit. Keep stale-timeline protection, legacy names, ineligibility checks, ten-minute deadline, 20-second pickup and timeout sweep (FR-006). Check: `python3 -m unittest discover -s tooling/tests -p 'test_gates.py' -k TriageSweepTest` and the quickstart replay pass early, delayed, stale, overlapping and never-landed cases without displacing a newer wait.
- [X] T007 [US4] Extend `tooling/tests/test_continuation_wait.py` first, then exclude disabled and rerun attempts in `.github/workflows/sdd-continuation-wait.yml` and observe shutdown during verification before sleeping in `tooling/ci/continuation_wait.py`. Preserve `Paused handoff.digest` and `Paused handoff.latest dynamic session ID` from [data-model.md](data-model.md), ownership, five-minute bound, trusted manual precedence and separate lock (FR-007). Check: `python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py'` (quickstart) shows no unnecessary final sleep, one relay per race within 60 seconds and none on stale or blocked work.

## Phase 7: Cross-cutting evidence and operator guidance

- [X] T008 Compare actual routing and helper decisions against the fixed baseline in `tooling/tests/test_sweep_replay.py`. Document raw totals, proposed 75% and 50% evaluations, exclusions, visibility and capacity limits, upgrade and recovery in `docs/setup.md`, `docs/process.md` and `CHANGELOG.md` (FR-008, SC-001 through SC-005). Check: `python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v` and `python3 tooling/ci/check_action_pins.py` (quickstart) pass; reconcile printed totals and every required effect with the documentation. Run the quickstart workflow and broader harness checks and report any unavailable prerequisites.

## Dependencies and execution order

T001 precedes T002 and the other routing comparisons. T002 precedes T004
and T005 so filters and direct jobs share the same safe groups. T003 protects
both routes before T005. T004 and T005 precede T006 because they touch the
same workflow. T007 can be verified independently of T006, but push each
task separately. T008 follows all behavior. No parallel pushes: the stories
share routing, fixtures or the ledger. Independent checks can run together:
burst replay and stale publication (US1), filter replay and lint (US2),
discovery and continuation (US3), review and shutdown clocks (US4).

## Implementation strategy

US1 is the first testable increment, not a substitute for the other three.
Respect the phase limit, re-read the ledger at each resume and converge only
after all four stories and their evidence are complete.

## Phase 8: Convergence

- [ ] T009 Correct the upgrade instructions in `docs/setup.md` and the unreleased guidance in `CHANGELOG.md` per FR-008 / T008 (partial). After the upstream grouped-decision change, copying only the three named helpers omits `triage_decisions.py`, imported at startup. Direct operators to upgrade the matching `tooling/ci/` helpers together, including that module. Check: compare the guidance with the imports in `tooling/ci/triage_sweep.py` and run `python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v` (quickstart); the documented set must include all local imports and preserve the nine replay outcomes.
