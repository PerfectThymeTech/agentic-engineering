# Tasks: Scope SDD conflict scans (#202)

**Input**: [Spec](spec.md), [plan](plan.md), [contract](contracts/conflict-scan.md),
[model](data-model.md), [research](research.md) and [quickstart](quickstart.md).
Paths are repository-relative. Each task is one green push. Write and run
the failing cases before the fix within that task. Record observed results
in ledger history, not here.

## Phase 1: Setup

Reuse the existing Python harness; no project scaffolding or dependencies.

- [X] T001 Capture the pre-change scheduling baseline from `d071f5d` in `tooling/tests/test_conflict_replay.py`. Use a deterministic clock and separate runs, started jobs, pending replacements, skips, reads, posts and delay per `data-model.md` (`Replay.events`, `Replay.observations`). Check: `python3 -m unittest -v tooling.tests.test_conflict_replay` (quickstart) reproduces three runs, three conflict starts and two freshness starts for the staggered default burst in `research.md`.

## Phase 2: Foundation

Protect existing full and single-PR callers before adding branch mode.

- [X] T002 In `tooling/tests/test_pr_state.py` first simulate malformed/absent pages, partial pagination, failed or slow reads, missing eligibility fields, contradictory results and 24 unknown PRs followed by a confirmed conflict using a simulated clock.
  In `tooling/ci/notify.py` validate conflict-only reads and implement the [shared rounds and deadline](contracts/conflict-scan.md#polling-and-deadline) for FR-004. Check every candidate before waiting; retry only unresolved PRs. Bound API timeouts and aggregate failures with manual recovery.
  Use `data-model.md`: `Scan.repository`, `Scan.scope`, `Scan.deadline`, `Candidate.number`, `Candidate.polls`, `CurrentPR.state`, `CurrentPR.draft`, `CurrentPR.head_repository`, `CurrentPR.mergeability`.
  Check: `python3 -m unittest tooling.tests.test_pr_state.ConflictNoticeTest tooling.tests.test_pr_state.HarnessNoticeTest` (quickstart) distinguishes complete empty from incomplete, sends the known notice before any polling sleep, verifies the shared wait and per-PR limits, reports exhaustion and preserves harness behavior.

## Phase 3: US1 — Check only affected PRs (P1)

**Independent test**: Exercise branch mode with multiple head and base matches
and then an empty lookup. No workflow activation yet.

- [X] T003 [US1] Test first in `tooling/tests/test_pr_state.py`, then implement `conflict --branch=REF` in `tooling/ci/notify.py` per FR-001–004. Cover encoded hostile refs, case, pagination, overlapping results, forks, drafts, closed or renamed PRs, one failed direction, invalid selectors and unfiltered fallback prevention.
  Use `data-model.md`: `Scan.repository`, `Scan.scope`, `Scan.deadline`, `Candidate.number`, `CurrentPR.state`, `CurrentPR.draft`, `CurrentPR.head_repository`, `CurrentPR.head_ref`, `CurrentPR.base_ref`.
  Check: `python3 -m unittest tooling.tests.test_pr_state.ConflictNoticeTest tooling.tests.test_pr_state.HarnessNoticeTest` (quickstart) verifies the exact union, no detail reads for no match, and unchanged full and `--number` scope.

## Phase 4: US2 — Publish one current notice (P1)

**Independent test**: Advance PR state between reads and interleave branch
and full runs. Verify current conflicts, trusted history and queue isolation.

- [X] T004 [US2] In `tooling/tests/test_pr_state.py` first simulate changed head/base/recipients, closure, reopening, clearance, stale scope, missing recipients, late or forged markers, unreadable history and ambiguous or refused posts. Include both revision SHAs in valid fixtures and test missing revisions and repeated changes near the deadline.
  Update `tooling/ci/notify.py` to revalidate before posting and return changed candidates to the remaining shared rounds without resetting the deadline or counters. Preserve recipient fallback, unique mentions and actual-base recovery text per FR-004–006.
  Recheck `data-model.md`: `Scan.scope`, `Scan.deadline`, `Candidate.polls`, `Candidate.preparations`, `CurrentPR.state`, `CurrentPR.draft`, `CurrentPR.head_repository`, `CurrentPR.head_ref`, `CurrentPR.base_ref`, `CurrentPR.head_sha`, `CurrentPR.base_sha`, `CurrentPR.mergeability`, `CurrentPR.closing_issue`, `CurrentPR.author`.
  Deduplicate per `data-model.md`: `Notice.repository`, `Notice.number`, `Notice.head_sha`, `Notice.marker`.
  Check: `python3 -m unittest tooling.tests.test_pr_state.ConflictNoticeTest tooling.tests.test_pr_state.HarnessNoticeTest` (quickstart) sends only current actionable notices, never blindly retries and fails incomplete work before job timeout.
- [X] T005 [US2] Test the admission table and writer policy first in `tooling/tests/test_conflict_replay.py`. Wire `.github/workflows/sdd-conflicts.yml` and `.github/workflows/sdd-conflicts-push.yml` together per `contracts/conflict-scan.md` and `data-model.md` (`Scan.repository`, `Scan.event`, `Scan.scope`, `Scan.deadline`). Establish the conflict deadline before checkout and pass it through push settling. Assert complementary triggers, safe argument passing, exclusions, exact default detection, manual scope, separate freshness, timeouts, permissions, no active cancellation and both non-replacing job queues. Pair the exact path-specific `queue` compatibility rule in `.github/actionlint.yaml` with assertions on count, location and value (FR-001–005, FR-007). Check: `python3 -m unittest -v tooling.tests.test_conflict_replay`, `python3 tooling/ci/check_action_pins.py` and `go run github.com/rhysd/actionlint/cmd/actionlint@914e7df21a07ef503a81201c76d2b11c789d3fca -color .github/workflows/sdd-conflicts*.yml` (quickstart) pass with no routing overlap, dropped non-equivalent pending work or lint errors.

## Phase 5: US3 — Recover and measure (P2)

**Independent test**: Compare the same inputs before and after, suppress a
branch signal and recover separately by default push and manual dispatch.

- [X] T006 [US3] Extend `tooling/tests/test_conflict_replay.py` to exercise actual workflow guards and notifier calls with mocked paginated responses and clock per `data-model.md` (`Replay.events`, `Replay.expected_notices`, `Replay.observations`, `Scan.deadline`) and FR-004, FR-007–008. Include redundant, distinct and mixed pushes, interleaved full runs, case collisions, rename/deletion, supersession, conflicts appearing and clearing, reopen, retries, overflow, legacy jobs and manual recovery.
  Replay the 24 unknowns followed by a confirmed conflict and a separate deadline exhaustion case from `quickstart.md`. Verify one notice before the first shared wait, no polling of resolved PRs, no operations started after expiry and manual recovery instructions for unfinished work.
  Check: `python3 -m unittest -v tooling.tests.test_conflict_replay` (quickstart) verifies SC-001–005 against independent expected notices, no missing freshness reminders, lower mixed reads and fewer redundant starts. Record separate workload totals and timing limitations in ledger history; compare with #201 if available.
- [X] T007 [US3] Update `docs/setup.md` and `docs/process.md` for both routes, residual runs versus allocations, queue bounds, old branches, unknown results, recovery without PR events, upgrade and paired rollback (FR-004, FR-007–008). Manually trace the quickstart admission and recovery cases against both documents: a maintainer can identify skipped versus failed work, dispatch full recovery and restore the previous behavior without cancelling writers.

## Phase 6: Cross-cutting verification

- [X] T008 Follow `specs/202-scope-conflict-scans/quickstart.md` end to end. Check: focused tests, pins and actionlint pass, then `python3 -m unittest discover -s tooling/tests -v` (Harness checks in `.github/workflows/ci.yml`) passes with its fixture. Record results and unavailable evidence in ledger history and verify the diff leaves review triage, required checks and merge policy unchanged.

## Dependencies and implementation strategy

T001 → T002 → T003 → T004 → T005 → T006 → T007 → T008 → T009 → T010 →
T011 → T012. Historical implementation phases are complete. T010 implements
the approved single-route behavior with test-first coverage and records
modeled costs. T011 documents the resulting behavior and costs. T012 runs the
complete checks. No tasks are parallel because the workflow change, measured
costs and recovery guidance depend on each other.

Tasks T001–T009 retain completion history from the earlier scope. Their
results are not evidence that the deferred SC-005 runner-allocation target
has been met.

## Phase 7: Convergence

- [X] T009 Prevent a branch-only push from replacing a pending full scan across a case-only default change per FR-005 (partial).
  First extend `tooling/tests/test_conflict_replay.py` to vary the payload default per event and exercise the caller's case-insensitive group and both exact job guards. With an active run and a pending default `main` push, another `main` push after the default becomes `Main` must not evict full conflict or freshness coverage. Check the reverse and an ordinary default change too.
  Correct admission in `.github/workflows/sdd-conflicts-push.yml` within the approved contract: isolate uncertain roles, keep exact feature scope, no active cancellation or extra runner, and retain savings for equivalent work. Check `python3 -m unittest -v tooling.tests.test_conflict_replay` and the quickstart pin and actionlint checks pass, with no missed or duplicate notices and fewer redundant starts. Record results in ledger history.

## Phase 8: One direct, non-replacing route (US1, US2)

**Goal**: Preserve exact targeted discovery and full recovery without an
additional caller or pending-run replacement.

**Independent Test**: Exercise every push/ref role and manual dispatch;
confirm one direct scan route, exact scope, all expected notices and
freshness reminders, with no pending or active work discarded.

- [X] T010 [US1] First extend `tooling/tests/test_conflict_replay.py` to cover direct routing for all supported branches, full/default and manual scans, exact non-default scope, case-collisions and default-role changes, non-replacing queues, overflow recovery and independent notice/freshness oracles. Replay the recorded `main` and `copilot/*` pushes against the `d071f5d` baseline and candidate under identical modeled runner conditions. Then update `.github/workflows/sdd-conflicts.yml`, remove the forwarding `.github/workflows/sdd-conflicts-push.yml`, and update `.github/actionlint.yaml` only as needed. Use `data-model.md`: `Run.push_ref`, `Run.default_branch`, `Run.route`, `Run.queue_policy`, `Replay.events`, `Replay.expected_notices`, `Replay.observations`.
  Check: `python3 -m unittest -v tooling.tests.test_conflict_replay`, `python3 tooling/ci/check_action_pins.py` and the pinned actionlint command in `quickstart.md` pass. Record baseline/candidate workflow starts, job starts, API reads, notices and burst costs for `main` and `copilot/*` separately in `research.md` and ledger history; do not claim SC-005 or runner-allocation savings.

## Phase 9: Cost and recovery guidance (US3)

**Independent Test**: A maintainer can distinguish targeted-read savings from
workflow/job counts, understand burst costs and perform full recovery and
rollback without a PR event.

- [X] T011 [US3] Update `docs/setup.md` and `docs/process.md` for the single direct route, non-replacing queues, job costs and burst regressions reported in `research.md`, plus manual full recovery, rollout and rollback. Check: manually trace every admission, exclusion and recovery case in `quickstart.md` against both guides; each describes the same scan scope and makes no runner-savings claim.

## Phase 10: Cross-cutting verification

- [X] T012 Run `python3 -m unittest tooling.tests.test_pr_state.ConflictNoticeTest tooling.tests.test_pr_state.HarnessNoticeTest`, `python3 -m unittest -v tooling.tests.test_conflict_replay`, `python3 tooling/ci/check_action_pins.py`, pinned actionlint from `quickstart.md`, and `python3 -m unittest discover -s tooling/tests -v` with the CI dependency-review fixture. Check: all checks pass and review triage, required checks, merge policy and active-writer behavior remain unchanged.

Historical implementation tasks T001–T009 are complete. The open tasks
implement targeted discovery with one non-replacing route and report its
costs. Runner-allocation optimization and pending-run replacement are deferred
to #220; they are not tasks or gates for #202. No live trial, activation or
setting change is authorized by this plan.
