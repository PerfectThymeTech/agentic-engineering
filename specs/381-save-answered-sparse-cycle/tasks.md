# Tasks: Save a cycle whose answers end the sparse context

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Reproduce

- [X] T001 Reproduce the lost FR-003 behavior (`specs/233-cowork-research-shared-saves/spec.md#FR-003`) with `cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_cycle_is_saved_after_answers_end_the_sparse_context`; expected failure: `record the effective mode and sparse flag at the post-discovery handoff`; fix task T002. Add the whole file with its nine cases for AC-001 to AC-006. Verify: run the named test on unchanged code and see exactly this message.

## Phase 2: Fix

- [X] T002 Fix FR-003 (`specs/233-cowork-research-shared-saves/spec.md#FR-003`) in `tools/workbench.py` as planned in items 1 to 6 (AC-001 to AC-006), then rerun `cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_cycle_is_saved_after_answers_end_the_sparse_context`. Verify: the named test and the other eight cases pass, with the test file unchanged since T001.
- [ ] T003 Describe the same order in `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/modes.md`, `skills/arch-orchestrator/commit-modes.md`, `docs/operating-guide.md`, `docs/implementation-design.md` and `CHANGELOG.md` (AC-007). Verify: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills` passes, and a search for `--handoff`, "never overwrite" and "Never replay" in these files finds no text that forbids or omits the refresh.

## Phase 3: Finish

- [ ] T004 Run the complete local checks on the final code (AC-001 to AC-007): `python -m unittest discover -s cowork/architecture-workbench/tests`, `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

T001 before T002, T002 before T003, T003 before T004.
