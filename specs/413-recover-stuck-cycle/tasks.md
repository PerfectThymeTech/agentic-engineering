# Tasks: Recover a cycle that got stuck

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Reproduce

- [X] T001 Reproduce the lost FR-003 behavior (`specs/233-cowork-research-shared-saves/spec.md#FR-003`) with `cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_a_failed_review_can_be_retried_in_every_round`; expected failure: `C001: missing or unsuccessful review handoff`; fix task T002. In the same file, add one test each for a successful retry (AC-001, AC-002), a draft with a failed review (AC-003), lost empty folders (AC-004) and the creation time and cycle (AC-005). Verify: run the five tests on unchanged code; each one fails for the reason that spec.md describes.

## Phase 2: Fix

- [X] T002 Fix FR-003 (`specs/233-cowork-research-shared-saves/spec.md#FR-003`) in `tools/workbench.py` as planned in items 1 to 4 (AC-001 to AC-005), then rerun `cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_a_failed_review_can_be_retried_in_every_round`. Verify: all cases of the file pass, with the test file unchanged since T001.
- [ ] T003 Correct the instructions in `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md` as planned (AC-001, AC-006) and add one entry to `CHANGELOG.md`. Verify: read the changed paragraphs against the plan, and `lint-artifacts.py --skills` passes.

## Phase 3: Finish

- [ ] T004 Run the complete local checks on the final code (AC-001 to AC-006): every test file in `cowork/architecture-workbench/tests`, one process per file, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

T001 before T002, T002 before T003, T003 before T004.
