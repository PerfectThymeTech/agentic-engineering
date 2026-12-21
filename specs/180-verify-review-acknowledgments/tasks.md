# Tasks: Verify review acknowledgments in batches

**Input:** [Spec](spec.md), [plan](plan.md), [publication contract](contracts/publication.md).
Paths are repository-relative. Each task is one push. For each behavior
change write its failing test first, then restore green in the same task.
Record results in ledger history or the PR, not here.

> **Superseded (2026-12-21):** These tasks cover the deferred integration
> analyzed at `352f56e` and are not approved. Do not start them. Delivery 1
> tasks follow its plan after clarify round 2.

**Workflow check** for every task editing `.github/workflows/sdd-review-triage.md`:
include `.github/workflows/sdd-review-triage.lock.yml` in that commit using
`gh aw compile --validate --no-check-update` and run
`python3 tooling/ci/check_action_pins.py` (Harness checks in `.github/workflows/ci.yml`).
Expect reproducible locks, pinned actions and unchanged permissions.
Focused `unittest` commands below use [quickstart](quickstart.md) and the
same harness discovery targets.

## Phase 1: Setup

- [ ] T001 Verify #185 is integrated and compare its merged finding, receipt and blocker rules and #181's edit sequence with `specs/180-verify-review-acknowledgments/research.md`. Check #165 writer and #206 refresh boundaries. Record the comparison in ledger history. Manual check: name the integrated revision and confirm no duplicate mirror outcome, lost body-only blocker or competing writer; stop for affected gates if the design must change.

## Phase 2: Foundational prerequisites

- [ ] T002 In `tooling/tests/test_triage_decisions.py` exercise authenticated instructions, then implement validation and inline binding round trips in `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py` without live writes (FR-002, FR-004).
  Validate the original [data-model.md](data-model.md) `Instruction.repo`, `Instruction.pr`, `Instruction.branch`, `Instruction.head`, `Instruction.sourceId`, `Instruction.sourceUrl`, `Instruction.createdAt`, `Instruction.actor`, `Instruction.action`, `Instruction.reason` and `Instruction.rootIds`.
  Match [data-model.md](data-model.md) `InlineBinding.indexId`, `InlineBinding.sourceId`, `InlineBinding.threadId`, `InlineBinding.rootId`, `InlineBinding.head` or the full selection in `GroupClaim.indexId`, `GroupClaim.issuedAt`, `GroupClaim.nonce`, `GroupClaim.code`, `GroupClaim.sourceId`, `GroupClaim.contextDigest` and `GroupClaim.selectedIds`.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` accepts current sources only; edits, unauthorized or blocked authors, missing or mismatched retry bindings, duplicates, ties, replay, incomplete pages and changed unselected context cannot authorize any member.
- [ ] T003 Add prior-verdict and receipt vectors to `tooling/tests/test_triage_decisions.py` and parse them in `tooling/ci/triage_decisions.py` (FR-003, FR-005, FR-006).
  Validate [data-model.md](data-model.md) `FixProof.threadId`, `FixProof.rootId`, `FixProof.reviewId`, `FixProof.reviewUrl`, `FixProof.landedCommit`, `FixProof.testedHead`, `FixProof.workflowId`, `FixProof.runId`, `FixProof.attempt` and `FixProof.jobIds`.
  Match [data-model.md](data-model.md) `Effect.instruction`, `Effect.threadId`, `Effect.rootId`, `Effect.kind`, `Effect.runId`, `Effect.attempt`, `Effect.state`, `Effect.replyId`, `Effect.replyUrl` and `Effect.resolutionEvidence`.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` distinguishes genuine linked proof from forged footers, wrong bots, edited replies, handoffs, green checks alone, merge checkouts and other patches.

## Phase 3: User Story 1 - Acknowledge fixes together (P1, MVP)

**Independent test:** Run each six-fix case in quickstart step 1 and the mixed group in fixtures only. Keep normal live routing through T007.

- [ ] T004 [US1] Exercise reservation and mixed proof in `tooling/tests/test_triage_decisions.py`, then partition only fully valid claims and guard residual targets in `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py` (FR-001–003, FR-007).
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` permits only outstanding members after proven effects, preserves whole-group authorization, rejects an extra target or resolve push, and keeps 30+1 overflow pending.
- [ ] T005 [US1] Test and implement the guarded routing and locked classifier in `tooling/tests/test_gates.py` and `.github/workflows/sdd-review-triage.md`. Bind trusted default-branch dispatch, opening gate, attempt, history, access, evidence and writer exclusions to the T002–T004 vectors. Keep the new route inactive until T008 (FR-001–004).
  Check: workflow check and `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest` show no recursive dispatch, no activation on unsafe input, matching classifier results and cleanup even on failure.
- [ ] T006 [US1] Exercise publication boundaries first in `tooling/tests/test_gates.py`, then implement the publisher in `.github/workflows/sdd-review-triage.md` reachable only by offline fixtures. Require confirmed inline bindings, revalidate before each effect, confirm attributed replies before resolutions, skip both models when finished and bind snapshot, guards and safe outputs to residual capacity only (FR-001–005, FR-007, FR-010).
  Check: workflow check and `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest tooling.tests.test_triage_decisions` prove no live trigger enables the new publisher. Fixtures show 6 replies, 6 resolutions, 6 verified fixes, no model or push requests for each six-fix case; explicit dismissals count separately, five proven outcomes precede one fallback, edits and explanations keep normal routing, no duplicate or over-limit writes.

## Phase 4: User Story 2 - Recover without losing a decision (P1)

**Independent test:** Interrupt publication, replay twice, then repeat with a competing writer (quickstart steps 2–3).

- [ ] T007 [US2] Test in `tooling/tests/test_triage_decisions.py` and `tooling/tests/test_gates.py`, then reconstruct only same-instruction effects and retain pending blockers in `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py`, including the `--count-review-threads` reader (FR-002, FR-004–006).
  Preserve the T002 bindings across index refreshes. Reconcile [data-model.md](data-model.md) `InlineBinding.head`, `Effect.state`, `Effect.replyId`, `Effect.replyUrl` and `Effect.resolutionEvidence` even when no reply exists.
  Check: `python3 -m unittest tooling.tests.test_triage_decisions tooling.tests.test_gates.TriageSweepTest` preserves confirmed writes, rejects unexplained deltas or lost bindings, and blocks missing or uncertain replies even on closed threads without breaking existing rejection exceptions.
- [ ] T008 [US2] Test automatic and manual retries in `tooling/tests/test_gates.py`, then implement [inline revision binding](contracts/publication.md#inline-revision-binding) and retry eligibility in `tooling/ci/triage_sweep.py` and pre-check, lock, readback and cleanup in `.github/workflows/sdd-review-triage.md` (FR-004–007).
  Save and confirm [data-model.md](data-model.md) `InlineBinding.indexId`, `InlineBinding.sourceId`, `InlineBinding.threadId`, `InlineBinding.rootId` and `InlineBinding.head` before inline thread writes. Route new unbound inline work through the sweep; never recreate a missing retry binding. Recheck live authority and `Effect.state` before each write.
  Enable the trusted route and publisher only after T007 reader and T008 retry fixtures pass. Replace T006's inactivity assertion with trusted-route-only coverage and rerun the same checks.
  Check: workflow check and `python3 -m unittest tooling.tests.test_triage_decisions tooling.tests.test_gates.TriageWorkflowTest tooling.tests.test_gates.TriageSweepTest` leave one confirmed reply and resolution per initially open thread after interruption before the first reply, partial replies, lost confirmation and failed resolution; a second replay adds none. Unconfirmed index writes, head, access, reason, proof, competing response or writer changes stop stale writes.
- [ ] T009 [US2] Test and render the four states, separate dismissals, counts, revision, human-first ordering, next steps and source/proof/reply links in `tooling/tests/test_triage_decisions.py`, `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py` (FR-008).
  Check: `python3 -m unittest tooling.tests.test_triage_decisions` updates one bounded index, escapes hostile text, preserves stable IDs, makes every pending item discoverable and never offers a stale or partial code.

## Phase 5: User Story 3 - Keep operational updates off the branch (P1)

**Independent test:** Replay the round-three ledger conflict and a legitimate material commit (quickstart step 4).

- [ ] T010 [US3] Reproduce #216 using temporary Git histories in `tooling/tests/test_gates.py`. In `.github/workflows/sdd-review-triage.md` and `tooling/ci/triage_sweep.py` forbid operational commits in normal triage and guard every proposed push's actual commit series after detection and before safe outputs, including ungrouped rounds (FR-009).
  Check: workflow check and `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest` reproduce the old conflict, preserve the concurrent author edit with zero attempted acknowledgment pushes, refuse a standalone ledger commit even inside a series, fail closed on unreadable patches and allow necessary same-commit ledger changes without altering design approvals.
- [ ] T011 [US3] Exercise counters in `tooling/tests/test_gates.py` and `tooling/tests/test_triage_decisions.py`, then derive [data-model.md](data-model.md) `OperationalSummary.pr`, `OperationalSummary.round`, `OperationalSummary.runId`, `OperationalSummary.attempt`, `OperationalSummary.effectKeys`, `OperationalSummary.requestCounts` and `OperationalSummary.writeCounts` in `tooling/ci/triage_decisions.py`, `tooling/ci/triage_sweep.py` and `.github/workflows/sdd-review-triage.md` for the index, lock and finish summary (FR-009–010).
  Check: workflow check and `python3 -m unittest tooling.tests.test_triage_decisions tooling.tests.test_gates.TriageWorkflowTest` deduplicate retries and mixed rounds, keep explanation and autonomous limits intact, distinguish actual requests, pushes, verified fixes, dismissals and unknown counts from workflow starts.
- [ ] T012 [US3] Test in `tooling/tests/test_pr_state.py` and adapt `tooling/ci/status_block.py` to present authenticated operational status without advertising old ledger counts as live (FR-009–010).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` shows matching live totals or explicit unavailable history for feature and assessment PRs, with unchanged design gates and author prose.

## Phase 6: Polish and cross-cutting checks

- [ ] T013 Update `docs/process.md` and `docs/assessment.md` for prior proof, single-use recovery, index actions, limits and legacy ledger semantics. Manually compare both with `specs/180-verify-review-acknowledgments/contracts/publication.md`: no new command, automatic cross-revision retry or counter-only commit guidance.
- [ ] T014 Run `specs/180-verify-review-acknowledgments/quickstart.md` end to end including `python3 -m unittest discover -s tooling/tests -v` (Harness checks). Inspect `.github/workflows/sdd-review-triage.lock.yml` for unchanged trust boundaries and compare SC-001–004 traces. Expect all tests green and no missing, duplicate or stale effects; log actual counts in ledger history.

## Dependencies and execution order

T001 → T002–T003 → US1 → US2 → US3 → T013–T014. Work in ID order:
readers must understand each new effect before enabling the writer.
US1 demonstrates the publisher in fixtures only. T008 enables it after
recovery checks pass. All three stories are required before convergence.

**Parallel opportunities:** No independent `[P]` pushes: the workflow,
fixtures and readers overlap. Within US1 compare inline and grouped traces;
within US2 run interruption and stale-head cases independently; within
US3 compare the conflict control and material-change case independently.
