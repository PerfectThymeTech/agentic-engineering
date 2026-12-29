# Tasks: Save from Cowork without a zip

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Tests

- [X] T001 Add `tests/test_direct_upload.py` with the cases for AC-001 to AC-009 as described under *Checks* in the plan, and replace the zip cases of #430 in `tests/test_visible_state.py` and the `localPath` case in `tests/test_review_fixes.py`. Keep the cases of #430 that still apply: ready without empty folders, sources registered, a transfer isn't a save. Verify: every case for changed behavior fails on the unchanged code for its own reason.

## Phase 2: Helper

- [X] T002 Add the list with its comparison, `upload prepare` without commands and `upload check` to `tools/workbench.py` as planned in design items 1 to 3 (AC-002, AC-006). Verify: the cases for the list pass, and paths outside the folder are refused.
- [ ] T003 Use the list in `import_draft`, `_overlay` and `prepare_handoff`, and accept the cycle folder next to the record in `resolve_draft` in `tools/workbench.py` as planned in design items 4 and 5 (AC-005). Verify: import, stage and preflight name missing, changed and additional files and leave no working copy or lock, and `tests/test_sparse_handoff.py` passes.
- [ ] T004 Store the PC path in `init`, `upload prepare` and the import in `tools/workbench.py` as planned in design item 8 (AC-008). Verify: the cases for AC-008 pass, and no stored value contains a profile name or a temporary folder.
- [ ] T005 Add `confirm-access` to `tools/workbench.py` as planned in design item 6 (AC-007). Verify: its file passes the existing check for a shared and a synced test record; No, another answer, no terminal and a synced target write nothing.
- [ ] T006 Print the blocks in `upload prepare` and `cycle handoff` in `tools/workbench.py` as planned in design item 7 (AC-006, AC-007). Verify: on Windows the blocks for a cycle and for a new project run in PowerShell with an apostrophe in path and name, a second run registers no source twice, and no block has a placeholder.

## Phase 3: Texts

- [ ] T007 Change `skills/arch-orchestrator/commit-modes.md` as planned in design items 9 and 10 (AC-001 to AC-004, AC-009). Verify: the text cases pass, and `skills/arch-orchestrator/SKILL.md` is unchanged.
- [ ] T008 Change steps 4, 6, 8 and 9 and fallback A4 of `skills/arch-onboarding/SKILL.md` as planned in design items 9 and 10 (AC-001 to AC-004, AC-006, AC-009). Verify: the text cases pass, and no command for the person has a placeholder.
- [ ] T009 Change `docs/operating-guide.md`, `docs/platform-verification.md`, `docs/implementation-design.md` and `CHANGELOG.md` as planned in design item 11 (AC-001, AC-009, AC-010). Verify: no text asks for a zip to save, all links work, and the limits of the live runs are named.

## Phase 4: Finish

- [ ] T010 Run the complete local checks on the final code (AC-001 to AC-010): every `cowork/architecture-workbench/tests/test_*.py` file with `python -m unittest`, at most four files at once, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger and the points for the live test in the pull request.

## Dependencies

T001 before T002, T002 before T003, T003 before T004, T004 before T005, T005
before T006, T006 before T007, T007 before T008, T008 before T009, T009 before
T010.
