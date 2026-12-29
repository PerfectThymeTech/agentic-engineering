# Tasks: One PowerShell block per save

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Tests

- [X] T001 Add `tests/test_save_block.py` with the cases for AC-002 to AC-010 as described under *Checks* in the plan. Verify: every case for changed behavior fails on the unchanged code for its own reason.
- [X] T002 Change the cases for the printed blocks in `tests/test_direct_upload.py` to one block, and add the text cases for AC-001 and AC-011 there. Verify: they fail on the unchanged code, and the cases for the list, the paths and the names stay.

## Phase 2: Helper

- [X] T003 Continue an own interrupted run in `_stage` in `tools/workbench.py` as planned in design item 10 (AC-007, AC-008). Verify: a run that was stopped after the lock continues with `cycle import` and `cycle start`; a lock of another person, without a marker, or with a marker of another record or path is refused as before.
- [X] T004 Split the output from the work in `confirm-access`, `readiness`, `add` and the commit checks in `tools/workbench.py` so that `save` can use them, as planned in design items 6 and 7 (AC-002 to AC-004). Verify: the existing tests of these commands pass unchanged.
- [X] T005 Add the check value and `savedLine` in `tools/workbench.py` as planned in design item 8 (AC-005). Verify: both sides build the same line, also after a PC path was added later, and another upload gives another one.
- [X] T006 Add `save` for a cycle in `tools/workbench.py` as planned in design items 1, 3, 4, 5, 6 and 9 (AC-002, AC-003, AC-006, AC-007, AC-009). Verify: Yes, No, No after an interrupted question with an unchanged and a changed working copy, no terminal, expired access evidence, a changed state, an open blocker and every interruption behave as specified, and no output contains JSON.
- [X] T007 Add `save` for a new project in `tools/workbench.py` as planned in design item 7 (AC-004, AC-007). Verify: it works for a shared and a test project, with and without sources, and a second run after each step registers nothing twice.
- [X] T008 Delete leftovers and name what can be deleted in `tools/workbench.py` as planned in design item 11 (AC-010). Verify: only folders with this record's marker go, and a commit with a warning deletes nothing.
- [X] T009 Print one block in `tools/workbench.py` as planned in design item 2 (AC-001). Verify: on Windows the block runs in PowerShell with an apostrophe in path and name, and the logic of the earlier blocks is gone.

## Phase 3: Texts

- [ ] T010 Change `skills/arch-orchestrator/commit-modes.md` and `skills/arch-orchestrator/checkpoints.md` as planned in design item 12 (AC-001, AC-005, AC-011). Verify: the text cases pass, step 3 of *Upload the files* and `skills/arch-orchestrator/SKILL.md` are unchanged, and neither file gets longer.
- [ ] T011 Change steps 6, 8 and 9 of `skills/arch-onboarding/SKILL.md` as planned in design item 12 (AC-001, AC-004, AC-005). Verify: the text cases pass, and the file doesn't get longer.
- [ ] T012 Change `docs/operating-guide.md`, `docs/implementation-design.md` and `CHANGELOG.md` as planned in design item 12 (AC-001, AC-007, AC-010). Verify: no text tells people to run a first and a second block, and all links work.

## Phase 4: Finish

- [ ] T013 Run the complete local checks on the final code (AC-001 to AC-011): every `cowork/architecture-workbench/tests/test_*.py` file with `python -m unittest`, at most four files at once, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger and the points for the live test in the pull request.

## Dependencies

T001 and T002 before T003, then in order up to T013.
