# Tasks: Show what is open, explained and saved

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Reproduce

- [X] T001 Reproduce the lost FR-008 behavior (`specs/169-stabilize-cowork-handoff/spec.md#FR-008`) with `cowork/architecture-workbench/tests/test_visible_state.py::VisibleState::test_the_dialog_shows_why_known_facts_and_sources`; expected failure: `Why it matters` not found in the question; fix task T002. Add the whole file `tests/test_visible_state.py` with at least one case for each of AC-001 to AC-010, including the cases that must stay allowed (a question without context, no major finding, "has not committed to a date", an agenda of another pack, an option of an existing decision point). Verify: run the file on unchanged code; the named test fails with this message, and every case for changed behavior fails for its own reason.

## Phase 2: Fix

- [X] T002 Fix FR-008 (`specs/169-stabilize-cowork-handoff/spec.md#FR-008`): put the context, the explanation, the open points and the save state in the question in `tools/workbench.py` and `schemas/question.schema.json` as planned in design items 1 to 3 (AC-001 to AC-004), then rerun `cowork/architecture-workbench/tests/test_visible_state.py::VisibleState::test_the_dialog_shows_why_known_facts_and_sources`. Update the Explain calls and the card contract in the existing tests. Verify: the named test and the cases for AC-001 to AC-004 pass, with `tests/test_visible_state.py` unchanged since T001.
- [X] T003 Correct the status page, the page check with the CP8 line, the agenda proof and both refusals in `tools/workbench.py` as planned in design items 5 to 9 (AC-006 to AC-010). Verify: all cases in `tests/test_visible_state.py` pass, and a commit test shows an unchanged brief and agenda and a verified read-back.
- [X] T004 Correct the skill texts, `skills/arch-meeting/templates/cycle-summary.template.md`, `docs/implementation-design.md`, `docs/platform-verification.md` and `CHANGELOG.md` for all points, including the target path (design item 4, AC-001 to AC-010). Verify: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills` passes, the case for AC-005 passes, and no text still asks for a second post of the sources or for `--choice 5` without `--text`.

## Phase 3: Finish

- [X] T005 Take in the base with the change for #382, then run the complete local checks on the final code (AC-001 to AC-010): every `cowork/architecture-workbench/tests/test_*.py` file with `python -m unittest`, at most four files at once, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger and the points for the live retest in the pull request.

## Dependencies

T001 before T002, T002 before T003, T003 before T004, T004 before T005. T005
also needs the merge of #387.
