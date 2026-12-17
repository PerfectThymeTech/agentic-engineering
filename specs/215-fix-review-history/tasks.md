# Tasks: Consistent pending review decisions

Use the [plan](plan.md), [reader contract](contracts/review-history.md)
and [quickstart](quickstart.md). One commit per task. Except for the
first bug reproducer, write tests before the change in the same commit.
Record observed results in ledger history or the PR.

## Phase 1: Setup — reproduce the discrepancy

- [X] T001 Build the offline fixture from `specs/215-fix-review-history/research.md` in `tooling/tests/test_gates.py` using the real counter and pre-check adapters. Hold 35 resolved threads, all comment pages and writers fixed; model pagination rather than injecting only the final lock list. Compare provisional pending identities and 5/2/0 counts at 600/700/741 events, 28 full locks, zero escalations and the later-instruction control. Demonstrate the 5 versus 0 split with different coverage. Require gates to block explicitly on a clean-looking 600-event result contradicted by complete label history (SC-001).
  Check: `PYTHONPATH=tooling/tests python3 -m unittest -v test_gates.TriageSweepTest test_gates.TriageWorkflowTest` (quickstart). Only the new incomplete-read assertion should fail: gates currently publishes five instead. T002 restores green.

## Phase 2: Foundation — validate before counting

- [X] T002 Recheck #185 for overlapping changes, preserving separate finding checks. Extend `tooling/tests/test_gates.py` then implement conditional verification for `--count-review-threads` in `tooling/ci/triage_sweep.py` per `data-model.md` (Observation.coverage, Thread.comments, Boundary.L). Keep the REST timeline and grouped history; validate stable PR head, page progression and ordering. Determine sensitivity before filtering by visible locks. For decisive resolved cases corroborate the applicable starts via one paginated GraphQL label traversal, shared across threads. Fail with recovery before counts on missing or conflicting proof (FR-004).
  Check: `PYTHONPATH=tooling/tests python3 -m unittest -v test_gates.TriageSweepTest test_gates.TriageWorkflowTest` (quickstart) passes T001 unchanged, including full and silently short histories. Verify zero extra reads for open threads and invariant resolved cases.

## Phase 3: User Story 1 — agree on pending work (P1)

**Independent test:** On complete evidence compare pending identities, human
blockers and agent activation, including the 100/101-label boundary.

- [X] T003 [US1] Extend the Node pre-check and locked snapshot adapters in `tooling/tests/test_gates.py` first, then update both readers in `.github/workflows/sdd-review-triage.md` and regenerate `.github/workflows/sdd-review-triage.lock.yml`. Replace the recent-label window with full cursor traversal. Apply T002's rule with REST corroboration only for decisive boundaries; preserve author and trusted-reply checks. Cover a decision during a round, late locks 615/655/702/721, ties, resolved rejections, answered questions, handoffs and unprocessed instructions (FR-001, FR-002).
  Check: `PYTHONPATH=tooling/tests python3 -m unittest -v test_gates.TriageSweepTest test_gates.TriageWorkflowTest` (quickstart) finds the same one pending instruction at 100 and 101 labels, none on the complete baseline, and no agent for human-only escalation. `gh aw compile --validate --no-check-update` (Harness checks) reproduces the lock file.
- [X] T004 [US1] Test sweep and live validation in `tooling/tests/test_gates.py` and `tooling/tests/test_triage_decisions.py`, then reuse T002's verified observation in `tooling/ci/triage_sweep.py` before dispatch, grouped preparation and publication. Check the latest escalation separately from the latest reply. Preserve permission checks, grouped receipts, handoffs and unrelated merge blockers (FR-002, FR-005).
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks) passes; the full dry run skips, an undecided resolved escalation blocks for a human, and incomplete evidence cannot dispatch or publish.

## Phase 4: User Story 2 — recover from incomplete evidence (P1)

**Independent test:** Contrast a legitimate end with missing, conflicting
and restored evidence using the same PR head and permissions.

- [X] T005 [US2] Add failure and diagnostic assertions to `tooling/tests/test_gates.py` first. In `.github/workflows/sdd-gates.yml` expose the selected harness SHA without changing selection. In `tooling/ci/triage_sweep.py` and both readers in `.github/workflows/sdd-review-triage.md`, implement the reader contract's safe reporting and align unknown versus denied permissions. Regenerate `.github/workflows/sdd-review-triage.lock.yml`. Cover missing final pages, a genuine 600-event end, equal totals with different decisive starts, unavailable starts, broken cursors, changed head, hostile input and restoration (FR-003, FR-004).
  Check: `python3 -m unittest discover -s tooling/tests -v` and `gh aw compile --validate --no-check-update` (Harness checks) pass. Verify comparable revisions, read boundaries, coverage and counts, actionable errors without raw history or re-triage advice, no false no-work result, preserved cleanup, and normal results after restoration.

## Phase 5: Cross-cutting validation

- [X] T006 Document the incomplete-history diagnostic and recovery in `docs/process.md`. Follow `specs/215-fix-review-history/quickstart.md` and compare the two observations, distinguishing measured counts from unknown hosted evidence (SC-003, SC-004).
  Check: manually verify troubleshooting separates missing evidence from pending work. Run `python3 tooling/ci/check_action_pins.py`, `python3 -m unittest discover -s tooling/tests -v` and `gh aw compile --validate --no-check-update` (Harness checks); expect successful checks and no generated drift. Confirm CI workflow lint passes.

## Dependencies & execution order

T001 → T002 → T003 → T004 → T005 → T006. US1 establishes the
complete-history baseline; US2 verifies failure and recovery across it.
The same adapters and workflow sources are shared, so there are no
independently pushable parallel tasks. Within US1 the counter and Node
replays can run independently; within US2 compare the error outputs from
each reader independently.

## Implementation strategy

Demonstrate parity with the US1 fixture first. Both stories and the
cross-cutting checks are required before convergence; no intermediate
phase relaxes the merge criteria.

## Phase 6: Convergence

- [ ] T007 Reject incomplete author or ordering evidence for potentially competing grouped responses in `tooling/ci/triage_sweep.py` before selection, preparation or publication per FR-002, FR-004 (partial).
  Check: first extend `tooling/tests/test_triage_decisions.py` with a claimed apply followed by a competing resolve. Missing identity or ordering must block with safe recovery, never revive the earlier claim; retain known non-writer and valid claim controls.
- [ ] T008 Align validation of potentially decisive triage replies with missing author evidence in `tooling/ci/triage_sweep.py` and both readers in `.github/workflows/sdd-review-triage.md` per FR-002, FR-004 (partial).
  Check: first replay a resolved unanswered escalation in `tooling/tests/test_gates.py`. A trusted reply blocks for a human, unknown attribution blocks as incomplete before counts or no-work, and a known impersonator is not trusted. Regenerate the lock and verify `gh aw compile --validate --no-check-update`.
- [ ] T009 Reject malformed decisive timestamps consistently in the pre-check in `.github/workflows/sdd-review-triage.md` and the Python readers per FR-004 (partial).
  Check: first extend `tooling/tests/test_gates.py` with a February 30 label start that JavaScript normalizes to the March 2 REST start. All readers must block before counts or no-work; valid equivalent UTC offsets must agree. Regenerate the lock and verify `gh aw compile --validate --no-check-update`.
- [ ] T010 Check author eligibility since the latest escalation independently of the latest reply in both open-thread workflow readers in `.github/workflows/sdd-review-triage.md` per FR-002, FR-004 (partial).
  Check: first replay locks at 24/48, escalation at 25, decision at 30 and trusted update at 49 in `tooling/tests/test_gates.py`. Unavailable permission must block all readers; known permissions preserve normal results, with no independent lock read for open threads. Regenerate the lock and verify `gh aw compile --validate --no-check-update`.
- [ ] T011 Respect authenticated grouped completion when selecting decisive escalation boundaries in both workflow readers in `.github/workflows/sdd-review-triage.md`, matching `pending_escalation` in `tooling/ci/triage_sweep.py` per FR-002, FR-004, SC-003 (partial).
  Check: first extend the offline adapters in `tooling/tests/test_gates.py` and `tooling/tests/test_triage_decisions.py` with a resolved thread, inline rejection, escalation and later verified grouped application. No reader should require the superseded escalation's lock; unauthenticated receipts must not suppress a decisive check. Regenerate the lock, verify `gh aw compile --validate --no-check-update` and run `python3 -m unittest discover -s tooling/tests -v` with the CI fixtures; expect no drift and all tests passing.
