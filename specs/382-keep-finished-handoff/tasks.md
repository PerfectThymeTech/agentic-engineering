# Tasks: Keep a finished result when a temporary folder stays

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Reproduce

- [X] T001 Reproduce the lost FR-010 behavior (`specs/233-cowork-research-shared-saves/spec.md#FR-010`) with `cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_a_finished_handoff_survives_a_failed_cleanup`; expected failure: `could not prepare the private handoff`; fix task T002. Add the whole file with its nine cases for AC-001 to AC-008. Verify: run the named test on unchanged code and see this message with `Directory not empty`.

## Phase 2: Fix

- [X] T002 Fix FR-010 (`specs/233-cowork-research-shared-saves/spec.md#FR-010`) in `tools/workbench.py` as planned in items 1 to 3 and the table (AC-001 to AC-008), then rerun `cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_a_finished_handoff_survives_a_failed_cleanup`. Verify: the named test and the other eight cases pass, with the test file unchanged since T001.
- [X] T003 Explain the warning in `skills/arch-orchestrator/commit-modes.md`, `docs/operating-guide.md` and `CHANGELOG.md` (AC-009). Verify: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills` passes, and `commit-modes.md` tells a failed refresh (keep both folders) from a failed cleanup (delete the named folder).

## Phase 3: Finish

- [X] T004 Run the complete local checks on the final code (AC-001 to AC-009): `python -m unittest discover -s cowork/architecture-workbench/tests`, `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

T001 before T002, T002 before T003, T003 before T004.
