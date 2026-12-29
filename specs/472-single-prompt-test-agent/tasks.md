# Tasks: One prompt per upload, test agent only, and a cycle that goes on

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Tests

- [X] T001 Add `tests/test_test_projects.py` with the cases for AC-001, AC-002, AC-003 and AC-009 as described under *Checks* in the plan. Verify: each case for changed behavior fails on the unchanged code for its own reason.
- [X] T002 Add the cases for AC-005 to AC-008 to `tests/test_review_fixes.py` and `tests/test_save_block.py`. Verify: they fail on the unchanged code, and the cases without a new source, with a changed copy and with another person's lock pass before and after.
- [X] T003 Add the cases for AC-004 to `tests/test_direct_upload.py`. Verify: they fail on the unchanged code.

## Phase 2: Helper

- [X] T004 Write "Test agent" in `tools/workbench.py` as planned in design items 1 and 2 (AC-001, AC-002). Verify: the new cases pass; existing cases change only where they expect another name or response type in a test project.
- [X] T005 Replace the real person in `tests/golden-projects/` and in the tests as planned in design item 3 (AC-003). Verify: a search for the name finds only the author line of the two design documents, and the affected tests pass.
- [X] T006 Return the upload rule from `cycle handoff` and `upload prepare` in `tools/workbench.py` as planned in design item 4 (AC-004). Verify: both texts are the same and name the number of listed files.
- [X] T007 Compute the review limit in `tools/workbench.py` and remove the maximum in the four schemas as planned in design item 5 (AC-005). Verify: a new source allows three more reviews and keeps answers, approvals and counts; public documentation, a late answer and a source that was never approved don't; withdrawing an approved source doesn't lower the limit.
- [X] T008 Say in `add SRC` what a new source repeats, in `tools/workbench.py` as planned in design item 6 (AC-006). Verify: the text appears only for a cycle with a review.
- [X] T009 Replace an unchanged older copy in `save` in `tools/workbench.py` as planned in design item 7 (AC-007). Verify: a changed copy and one of another cycle stay.
- [ ] T010 Report what `cycle discard` did in `tools/workbench.py` as planned in design item 8 (AC-008). Verify: every result in the plan has a case, and only the person's own lock is released.
- [ ] T011 Add the test note to every page in `tools/workbench.py` as planned in design item 9 (AC-009). Verify: every page of a finished test cycle has it once, a real project has none, and the review reports no change.

## Phase 3: Texts

- [ ] T012 Shorten the skills as planned in design items 4, 6 and 10 (AC-001, AC-004, AC-005, AC-006). Verify: no changed skill file gets longer, and the text cases pass.
- [ ] T013 Change `docs/`, the READMEs of the examples and `CHANGELOG.md` as planned in design item 10 (AC-001, AC-005, AC-008). Verify: no text names a fixed limit of three reviews per cycle, and all links work.

## Phase 4: Finish

- [ ] T014 Run every `tests/test_*.py` file with at most four at once and low priority, and the three lint commands of the plan. Verify: no failure.

## Dependencies

T001 to T003 come first. T005 follows T004. T008 follows T007. T012 and T013
follow Phase 2. T014 is last.
