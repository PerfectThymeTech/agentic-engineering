# Tasks: Review evidence and decisions

**Input**: [Spec](spec.md), [plan](plan.md), [contract](contracts/triage.md)
and [validation](quickstart.md). Paths are relative to the repository root.
Write each behavioral test and observe its failure before implementing its
change. Commit it with the working change and tick its task.

## Phase 1: Setup

Existing Python, `gh`, gh-aw and `unittest` infrastructure suffice. No setup
change or new package required.

## Phase 2: Foundational

Reuse the existing lock artifact, safe outputs, sweep serialization and gate
counts. There is no separate shared prerequisite to build.

## Phase 3: User Story 1 - See what was tested (P1, MVP)

**Goal and independent test**: Replay #144 round 9 with mocked jobs and a
later push. Show separate results without certifying the later patch.

- [X] T001 [US1] In `tooling/tests/test_gates.py` exercise starting-head job lookup, latest attempts, unavailable data, stale or ambiguous results and merge association. Capture `data-model.md` fields `Check.revision`, `Check.checkout`, `Check.result` and linked workflow/job identity in the lock snapshot in `.github/workflows/sdd-review-triage.md`; compile `.github/workflows/sdd-review-triage.lock.yml` (FR-002, SC-001).
- [X] T002 [US1] In `tooling/tests/test_gates.py` exercise mixed results and push/no-push rendering for the matching run and attempt. Update the finish annotation and agent instructions in `.github/workflows/sdd-review-triage.md` and `.github/agents/review-triager.agent.md` to separate local commands, prerequisite gaps and restoration impact from linked named results, require landed matching proof, and label pre-fix evidence. Compile `.github/workflows/sdd-review-triage.lock.yml` (FR-001, FR-002, FR-009, SC-001).
- [X] T003 [US1] Document local versus remote evidence, verification limits and the starting-revision example in `docs/process.md` and add an Unreleased note in `CHANGELOG.md` (FR-001, FR-002, FR-009).

## Phase 4: User Story 2 - Decide selected escalations on mobile (P1)

**Goal and independent test**: Refresh three escalations across rounds,
select two once, inspect both acknowledgments and leave the third undecided.

- [X] T004 [US2] In `tooling/tests/test_triage_decisions.py` cover paginated escalations, unchanged refresh, retired entries, copied comments, unavailable data and size limits. Implement `Entry.id` and `Index.code` from `data-model.md` and rendering in `tooling/ci/triage_decisions.py`, with one bot-owned comment refreshed through `tooling/ci/triage_sweep.py` (FR-003, FR-008, SC-002).
- [X] T005 [US2] Test in `tooling/tests/test_triage_decisions.py` and implement `data-model.md` fields `Response.source`, `Response.action`, `Response.selection`, `Response.reason`, `Response.winner` and `Index.code` consumption in `tooling/ci/triage_decisions.py`. Integrate the numeric source locator with `tooling/ci/triage_sweep.py`, covering stale unselected items, head changes, blocked authors, edits, malformed input, competing responses, ties, no fallback, partial publication, replay, dry runs and deduplicated dispatch (FR-004, FR-005, FR-008, SC-003).
- [X] T006 [US2] Exercise the real grouped path with mocked data in `tooling/tests/test_gates.py` and `tooling/tests/test_triage_decisions.py`. In `.github/workflows/sdd-review-triage.md`, route grouped hints to strong triage, validate fresh original comments and head before acting and publication using trusted default-branch logic, and block failed validation. Keep inline precedence, attempts and round limits. Compile `.github/workflows/sdd-review-triage.lock.yml` (FR-004, FR-006, FR-008, SC-003).
- [X] T007 [US2] Cover per-thread audit, partial publication, and resolved-thread gate parity in `tooling/tests/test_triage_decisions.py`. Implement authenticated association and completion handling in `tooling/ci/triage_sweep.py` and `tooling/ci/triage_decisions.py`, require attribution and verified resolve versus reasoned rejection in `.github/agents/review-triager.agent.md` and `.github/workflows/sdd-review-triage.md`, and recompile `.github/workflows/sdd-review-triage.lock.yml` (FR-005, FR-006, FR-009, SC-002, SC-003).

## Phase 5: User Story 3 - Finish a blocked decision (P1)

**Goal and independent test**: Replay one blocked decision three times,
then verify it only after a fresh inline recheck with matching proof.

- [X] T008 [US3] Test in `tooling/tests/test_triage_decisions.py` and `tooling/tests/test_gates.py` and implement `Handoff.key` and `Handoff.branch` from `data-model.md` in `tooling/ci/triage_decisions.py` and `tooling/ci/triage_sweep.py`. Keep blocked handoffs visible and deduplicated across manual resolution, a push alone and explicit recheck (FR-006, FR-007, FR-009, SC-004).
- [X] T009 [US3] Carry the existing handoff and original branch into the snapshot, and specify one actionable escalation, safe suggestion, linked source and inline recheck in `.github/agents/review-triager.agent.md` and `.github/workflows/sdd-review-triage.md`. Exercise the snapshot in `tooling/tests/test_gates.py` and compile `.github/workflows/sdd-review-triage.lock.yml` (FR-007, FR-009, SC-004).

## Phase 6: Polish and cross-cutting concerns

- [X] T010 Document grouped commands, stale or rejected input, the mobile layout and handoff lifecycle in `docs/process.md` and `CHANGELOG.md`. Run `specs/154-review-evidence-decisions/quickstart.md` and record outcomes in `specs/154-review-evidence-decisions/research.md` (SC-001 through SC-004).

## Dependencies and execution order

T001 -> T002 -> T003; T004 -> T005 -> T006 -> T007; T007 and T002 ->
T008 -> T009; T003 and T009 -> T010. T004 can be designed independently
of the evidence calculation. Deliver in phase order because the integration
shares workflow and test files. Never enable grouped processing without
validation; a dispatch hint alone cannot authorize action.

### Parallel opportunities

For US1, review the local evidence example alongside the job fixture. For
US2, exercise independent invalid input cases alongside layout fixtures.
For US3, verify inline rechecks alongside the deduplication cases. No
independently committable parallel tasks share a phase.

## Implementation strategy

Ship evidence as the first reviewable increment; then add the index and
decision path, handoff lifecycle and final documentation. Preserve inline
commands throughout. Run focused regressions after each increment.

## Phase 7: Convergence

- [ ] T011 In `tooling/tests/test_triage_decisions.py`, reproduce an older apply winning when permission lookup for a newer competing resolve returns HTTP 503. In `tooling/ci/triage_sweep.py` and `tooling/ci/triage_decisions.py`, distinguish confirmed denial or blocklisting from missing or failed permission data. Stop authorization with visible uncertainty before dispatch, preparation and publication rather than falling back to an older command. Preserve the authorized winner when a newer author is definitively ineligible. Verify with the decision and sweep suites per FR-006, FR-008 and SC-003 (partial).
