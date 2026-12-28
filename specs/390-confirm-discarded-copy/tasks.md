# Tasks: Confirm that a discarded working copy is gone

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Reproduce

- [X] T001 Reproduce the lost FR-011 behavior (`specs/233-cowork-research-shared-saves/spec.md#FR-011`) with `cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_does_not_report_an_unreadable_copy_as_removed`; expected failure: `the working copy was removed`; fix task T002. Add three cases for AC-001 to AC-003, with a folder that can't be read as Python 3.14 reports it. Verify: run the named test on unchanged code and see exit code 0 with this message.

## Phase 2: Fix

- [X] T002 Fix FR-011 (`specs/233-cowork-research-shared-saves/spec.md#FR-011`) in `tools/workbench.py` as planned in items 1 and 2 and the table (AC-001 to AC-004), then rerun `cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_does_not_report_an_unreadable_copy_as_removed`. Add one sentence to `CHANGELOG.md`. Verify: the named test and all other cases of the file pass with Python 3.13 and 3.14, with the test file unchanged since T001.

## Phase 3: Finish

- [ ] T003 Run the complete local checks on the final code (AC-001 to AC-004): every test file in `cowork/architecture-workbench/tests`, one process per file, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger.

## Dependencies

T001 before T002, T002 before T003.
