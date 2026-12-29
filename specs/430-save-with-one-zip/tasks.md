# Tasks: Save with one zip and one confirmation

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Tests

- [ ] T001 Add the cases for AC-001 to AC-006 to `tests/test_visible_state.py`: the texts of the sources and of both packages, and a project case for a shared project and a local test record. Each is created, gets a copied source file and a source list, is zipped, unpacked in another folder with and without its empty folders, gets its sources registered, is checked with `readiness --write` and started with `cycle start`. Verify: the source file and the registered source are both there after unpacking and in the working copy, every text case fails on the unchanged texts for its own reason, and the project case passes.

## Phase 2: Texts

- [ ] T002 Change `skills/arch-orchestrator/commit-modes.md` as planned in design items 1 to 4 and 6 (AC-001, AC-002, AC-004 to AC-006). Verify: the cases for this file pass, and `tests/test_mediated.py` still passes.
- [ ] T003 Change steps 4 to 9 and the A4 fallback of `skills/arch-onboarding/SKILL.md` as planned in design item 5 (AC-001 to AC-004, AC-006). Verify: the cases for this file pass, the zip is made after step 8 and before step 9, and no text asks for an upload of single project files.
- [ ] T004 Add the section to `docs/operating-guide.md` with both links as planned in design item 7, and one entry to `CHANGELOG.md` (AC-001 to AC-006). Verify: all cases in `tests/test_visible_state.py` pass, and the new section doesn't touch the parts that #428 changes.

## Phase 3: Finish

- [ ] T005 Run the complete local checks on the final texts (AC-001 to AC-006): every `cowork/architecture-workbench/tests/test_*.py` file with `python -m unittest`, at most four files at once, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger and the points for the live test in the pull request.

## Dependencies

T001 before T002, T002 before T003, T003 before T004, T004 before T005.
