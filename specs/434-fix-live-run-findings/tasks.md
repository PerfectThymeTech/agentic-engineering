# Tasks: Fix the findings of the live run of 2026-12-29

**Input**: [Plan](plan.md) and [specification](spec.md). Paths without a
folder are under `cowork/architecture-workbench/`.

Observed results go to the ledger history, not here.

## Phase 1: Tests

- [ ] T001 Add `tests/test_live_run_findings.py` with the cases for AC-001 to AC-007: the date and title through the real command line (no pack, existing pack, after the last review, one value only, wrong values, no open cycle), through handoff, import and commit and through a manual draft, a finding closed in the last round before a commit, the order in the Stop or Continue card, and the texts for AC-003 to AC-005 and AC-007. Verify: every case for changed behavior fails on the unchanged code for its own reason.

## Phase 2: Code and texts

- [ ] T002 Add `--date` and `--title` to `meeting` in `tools/workbench.py` as planned in design item 1, and use them in step 1 of `skills/arch-meeting/SKILL.md`, in `docs/operating-guide.md` and in `docs/implementation-design.md` (AC-001). Verify: the cases for AC-001 pass, and wrong values change no file.
- [ ] T003 Take date and title over from `meeting.json` in `_overlay` in `tools/workbench.py` as planned in design item 2 (AC-002). Verify: the cases for AC-002 pass, and the digests at preflight and import are equal.
- [ ] T004 Remove the findings table from `skills/arch-meeting/templates/agenda.template.md` and change step 2 of `skills/arch-meeting/SKILL.md` as planned in design item 3 (AC-003). Verify: the cases for AC-003 pass, and open and carried-forward findings are still on the agenda.
- [ ] T005 Sort both lists in `round_summary` and extend the error of `cycle preflight` in `tools/workbench.py` as planned in design items 4 and 6 (AC-004, AC-006). Verify: the cases for AC-006 and `tests/test_visible_state.py` pass.
- [ ] T006 Change `skills/arch-orchestrator/commit-modes.md`, one sentence in `skills/arch-orchestrator/SKILL.md`, `skills/arch-discovery/SKILL.md`, `skills/_shared/interaction-standard.md`, `skills/arch-clarify/SKILL.md`, `skills/arch-clarify/question-contract.md`, `tests/contract-tests/default-unknown.test.md` and `docs/operating-guide.md` as planned in design items 4, 5 and 7 (AC-004, AC-005, AC-007). Verify: the text cases pass, no text still asks again after a returned card without a choice, and `arch-orchestrator/SKILL.md` isn't longer than before.
- [ ] T007 Update `docs/platform-verification.md` and add one entry to `CHANGELOG.md` as planned in design item 8 (AC-008). Verify: the wording of the prompt equals the one in issue #434, and the limits are named.

## Phase 3: Finish

- [ ] T008 Run the complete local checks on the final code (AC-001 to AC-008): every `cowork/architecture-workbench/tests/test_*.py` file with `python -m unittest`, at most four files at once, and `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` from `cowork/architecture-workbench/tools/`. Verify: every command exits with 0; record the counts in the ledger and the points for the live test in the pull request.

## Dependencies

T001 before T002, T002 before T003, T003 before T004, T004 before T005, T005
before T006, T006 before T007, T007 before T008.
