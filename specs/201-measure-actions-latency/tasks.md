# Tasks: Measure Actions and SDD handoff latency

**Input:** [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/report.md) and [quickstart](quickstart.md).

All paths are repository-relative. In every code task, write the named
test first, observe the missing behavior, implement, then commit both green
with the task ticked. Use synthetic evidence and mocked reads, not live CI.

## Phase 1: Setup

- [X] T001 Test valid and hostile CLI inputs in `tooling/tests/test_actions_latency.py`, then add argument and UTC window parsing in `tooling/repo/actions_latency.py` per FR-001/010 and `data-model.md` (`Window.repo`, `Window.start`, `Window.end`, `Window.observed_at`).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) accepts one or two windows and rejects invalid bounds, traversal and incompatible modes with exit 2 and no input leakage.

## Phase 2: Foundational reads and coverage

- [X] T002 Test paged responses, repeated pages, caps, timeout, denial and rate limits in `tooling/tests/test_actions_latency.py`, then implement bounded GET-only reads, partial coverage and sanitized errors in `tooling/repo/actions_latency.py` (FR-008/010).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) verifies fixed endpoints, no shell, writes or logs, preserved good pages and no raw errors.
- [X] T003 Test offline and supplemental input in `tooling/tests/test_actions_latency.py`, then implement contract validation, scoped source references, deduplication and conflict handling in `tooling/repo/actions_latency.py` per `data-model.md` (`Event.kind`, `Event.id`, `Event.at`, `Action.kind`, `Action.id`, `Action.at`, `Action.trigger_id`, `Action.obligation`, `Action.final`, `Coverage.complete`).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) verifies replay makes no calls, invalid files fail safely and supplied facts never silently replace live ones.

## Phase 3: User Story 1 — Locate a delay (P1, MVP)

**Goal and independent test:** Inspect one window of two-stage sweeps with
retries and non-starts. Reproduce SC-001 and SC-002 without PR evidence.

- [X] T004 [US1] Test paginated runs and attempt jobs in `tooling/tests/test_actions_latency.py`, then collect and group them in `tooling/repo/actions_latency.py` per FR-001–003 and `data-model.md` (`Run.id`, `Run.workflow_id`, `Run.created_at`, `Attempt.number`, `Job.id`).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) keeps both waiter titles together, preserves repeated job names and retries, splits capped searches, flags remaining gaps and assigns spillover once.
- [X] T005 [US1] Test status and interval boundaries in `tooling/tests/test_actions_latency.py`, then compute counts, pickup, execution and unioned wait steps in `tooling/repo/actions_latency.py` per FR-003–005 and `data-model.md` (`Attempt.created_at`, `Job.created_at`, `Job.started_at`, `Job.completed_at`).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) yields 12/30/8/5 seconds, separates queued, running, held, skipped and both cancellation cases, and never reports 20 parallel runner-seconds as elapsed time.
- [X] T006 [US1] Test grouped distributions, missing data and single-window output in `tooling/tests/test_actions_latency.py`, then connect live and replay reads to the Markdown baseline in `tooling/repo/actions_latency.py` (FR-008–010).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) shows 4/5, median 15 and p95 90 seconds, preserves zero, rejects reversed intervals and distinguishes empty, partial and unreadable history (exit 1 for unusable primary history).

## Phase 4: User Story 2 — Verify handoffs (P1)

**Goal and independent test:** Replay linked requests out of order and
check each endpoint independently against Story 2 and SC-003.

- [X] T007 [US2] Test live PR discovery, review threads, relay trust and session links in `tooling/tests/test_actions_latency.py`, then extract eligible requests and source-linked actions in `tooling/repo/actions_latency.py` (FR-006/010).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) matches verified replies and relays, rejects spoofed markers and unrelated runs, and retains gaps for denied or missing links without disclosing bodies.
- [X] T008 [US2] Test duplicate delivery, separate obligations, spillover and incomplete outcomes in `tooling/tests/test_actions_latency.py`, then report four independent intervals and evidence-backed outcomes in `tooling/repo/actions_latency.py` (FR-006–008).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) yields 180/480 and 60/300 seconds, retains independently supported endpoints, distinguishes actionable, no-op, duplicate, outstanding and unknown, and counts only the explicit final miss.

## Phase 5: User Story 3 — Compare equivalent workloads (P1)

**Goal and independent test:** Replay the quickstart comparison twice,
then remove denominator evidence. Verify reproducibility and SC-004.

- [X] T009 [US3] Test windowed push, review and completed-task identities in `tooling/tests/test_actions_latency.py`, then collect events and compute all nine rates with coverage in `tooling/repo/actions_latency.py` (FR-009).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) gives 3 jobs per push on both sides, deduplicates completions and omits only unsupported rates for zero or partial inputs.
- [X] T010 [US3] Add `tooling/tests/fixtures/actions_latency/comparison.json` and test full CLI replay in `tooling/tests/test_actions_latency.py`, then render paired summaries, matched groups, workload warnings and safe outliers in `tooling/repo/actions_latency.py` (FR-009–011).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` (plan.md) verifies deterministic table order, samples, gaps, spillover, labelled provenance and safe links despite hostile labels or shuffled pages.

## Phase 6: Polish and cross-cutting checks

- [X] T011 Document live and offline usage, evidence limits, interpretation and retain/revert steps in `docs/actions-latency.md` (FR-011).
  Check: repeat the replay command in `quickstart.md` twice for identical Markdown and the documented rates, verify missing evidence makes no savings claim, and run `python3 -m unittest discover -s tooling/tests -v` (.github/workflows/ci.yml, Harness checks) for a green suite with CI prerequisites. Record results in ledger history.

## Dependencies and implementation strategy

T001 → T002 → T003 → US1 (T004–T006) → US2 (T007–T008) → US3
(T009–T010) → T011. Deliver the one-window baseline first. Extend it with
handoff rows before pairing windows. Work in ID order: all code tasks share
the CLI and test module, so no independent parallel pushes are marked.
Parallel checks within stories can compare queue and execution arithmetic
(US1), review and continuation links (US2), or rates and layout (US3).

## Phase 7: Convergence

- [X] T012 [US2] Test conflicting deliveries alongside a final miss in `tooling/tests/test_actions_latency.py`, then retain obligation-level ambiguity through deduplication and handoff classification in `tooling/repo/actions_latency.py` per FR-007/008 (partial).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` reports unknown, not missed, for conflicting publication timestamps and a final miss for that same obligation, in either order. Preserve independent dispatch timing and unrelated obligations.
- [X] T013 [US1] Test jobs crossing the observation cutoff in `tooling/tests/test_actions_latency.py`, then preserve evidenced as-of job state in `tooling/repo/actions_latency.py` per FR-001/003 (partial).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` counts a verified start before observation with a finish after it as running and outstanding, retains pickup, and excludes future execution and conclusion. A start after observation must not count as started.
- [X] T014 [US3] Test window-local conflicts in `tooling/tests/test_actions_latency.py`, then scope gaps and rate suppression to affected windows in `tooling/repo/actions_latency.py` per FR-008/009 (partial).
  Check: `python3 -m unittest tooling.tests.test_actions_latency -v` with conflicting timestamps for one push entirely inside the baseline withholds its rates but preserves 6/2 = 3 started jobs per push in the comparison. Conflicts spanning both windows or lacking a reliable time must not imply complete coverage.
