# Tasks: Verify the opening SDD gates dispatch

**Input:** [Spec](spec.md), [plan](plan.md), [dispatch contract](contracts/dispatch.md).
One green push per task after approval. Use offline fixtures only.

## Phase 1: Setup

The existing `TriageWorkflowTest` harness and CI compiler suffice. No setup change.

## Phase 2: Foundational baseline

- [ ] T001 Exercise the current opening step from `.github/workflows/sdd-review-triage.md` with a fake `gh` and clock in `tooling/tests/test_gates.py` (SC-002). Capture the original request counts and elapsed discovery time in `specs/200-gate-dispatch-ids/research.md`. Keep a reusable offline harness and a passing single-run characterization, not a requirement to poll.
  Check: `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest -v` (quickstart) passes; immediate visibility costs one list and five simulated seconds before the watch. Separate label, validation and completion work.

## Phase 3: User Story 1 — Follow the right attempt (P1, MVP)

**Independent test:** In either ordering of two same-second dispatches, only
the returned ID is watched and linked. An earlier green result is never inferred to have changed.

- [ ] T002 [US1] First reproduce the collision and assert versioned request, summary order, completion wait, verified success/failure and a skipped snapshot on missing proof in `tooling/tests/test_gates.py`. Before implementing the parser, add tests for invalid run IDs, hostile or mismatched API and browser URLs, duplicate JSON keys and conflicting identity fields (including mismatched targets). Assert that rejected responses never enable the snapshot or expose untrusted links.
  Replace only the opening search in `.github/workflows/sdd-review-triage.md` with the contract’s single request, identity checks, bounded watch, final run and live PR checks. Require positive verification for the snapshot, otherwise skip the agent with recovery guidance. Regenerate `.github/workflows/sdd-review-triage.lock.yml` from source (FR-001–FR-005, SC-001–SC-003).
  Apply [data-model.md](data-model.md): `Target.repository`, `Target.pr`, `Target.branch`, `Target.sha`, `Target.path`, `Target.event`; `Receipt.target`, `Receipt.workflow_run_id`, `Receipt.run_url`, `Receipt.html_url`; `Observation.id`, `Observation.repository`, `Observation.head_repository`, `Observation.path`, `Observation.event`, `Observation.head_branch`, `Observation.head_sha`, `Observation.run_attempt`, `Observation.status`, `Observation.conclusion`; `Decision.verified`.
  Check: `gh aw compile --validate --no-check-update` (CI pin) and `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest -v` (quickstart) pass. Compare with T001 in `specs/200-gate-dispatch-ids/research.md`: zero extra ID discovery calls or delay; report verification and watch costs separately.

## Phase 4: User Story 2 — Recover safely (P1)

**Independent test:** Lose the response to an accepted dispatch. Even with
an unchanged head and another matching run, skip the agent and release the lock.

- [ ] T003 [US2] In `tooling/tests/test_gates.py` exercise legacy/empty responses, unavailable PR associations, transport errors, moved heads before and after dispatch, replaced attempts, cancellation and watch timeout. Assert source and lock routing, safe summary text, no blind retry and normal cleanup. First expose any missing handling, then complete the contract in `.github/workflows/sdd-review-triage.md` and regenerate `.github/workflows/sdd-review-triage.lock.yml` for any source change (FR-002–FR-005, SC-003).
  Check: `gh aw compile --validate --no-check-update` (CI pin) and `python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest -v` (quickstart) pass. Identical observations are harmless; missing optional associations alone do not block. Unprovable runs never emit [data-model.md](data-model.md) `Decision.verified=true`; recovery names the current checks and active runs to inspect before a new round.

## Phase 5: Cross-cutting validation

- [ ] T004 Verify parity against `specs/200-gate-dispatch-ids/quickstart.md` and record results in `specs/200-gate-dispatch-ids/research.md` (FR-005–FR-006, SC-004). Compare source and generated lock against the base for unchanged permissions, pre-lock evidence, independent review, closing dispatch and rerun eligibility, human gates, branch protection and queue checks. If #185 is present, verify default-off and opt-in sweep behavior; otherwise record its absence.
  Check: `python3 -m unittest discover -s tooling/tests -v`, `python3 tooling/ci/check_action_pins.py` and `gh aw compile --validate --no-check-update` (Harness checks) pass with no generated drift. No live runs or settings changes.

## Dependencies and implementation strategy

T001 → T002 → T003 → T004. Test first within each implementation commit;
do not push an incomplete workflow/lock pair. No parallel pushes: both
stories share the same step and fixtures. Independent fixture cases can
run in parallel within US1 (run ordering versus invalid receipts) and US2
(transport errors versus changed heads). T002 demonstrates the MVP; both stories are required to ship.
