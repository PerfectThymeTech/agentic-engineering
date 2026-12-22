# Tasks: Keep pending decisions visible on resolved threads

Use the [spec](spec.md), [plan](plan.md) and [quickstart](quickstart.md).
Record test results in ledger history or the pull request, never here.

## Phase 1: Setup

None. The harness and the test fixtures exist, and nothing blocks both
stories, so there is no foundational phase either.

## Phase 2: US1 - See which pending decisions GitHub hides (P1)

**Independent test:** render one index with open and resolved escalations;
only the resolved, undecided entry has the new state text.

- [ ] T001 [US1] Add the failing regression test `test_resolved_undecided_entry_says_resolving_is_not_a_decision` to `tooling/tests/test_triage_decisions.py`, using the existing fixtures. In one index, assert the full state text of a resolved undecided thread (FR-001) and of an open undecided thread, a resolved thread with `triage: apply`, a resolved thread with `triage: explain` and a resolved handoff (FR-002). Assert that the resolved undecided ID stays in `view.selectable`.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` (quickstart step 1) fails only in this test, because the resolved undecided entry reads `undecided · Next: maintainer`. T002 makes it pass.
- [ ] T002 [US1] In `View.render()` in `tooling/ci/triage_decisions.py`, use the FR-001 state text when an entry has no decision and `thread["isResolved"]` is true. Leave the claimed, handoff and resolution-pending branches, `digest` and `selectable` unchanged. Add one `CHANGELOG.md` entry under `[Unreleased]` for the index text and the corrected docs (#261).
  Check: the T001 command passes, with no existing test edited.

## Phase 3: US2 - Accurate guidance about who resolves threads (P2)

**Independent test:** read both passages; they name the re-review as the
usual cause and don't limit it to outdated threads.

- [ ] T003 [US2] Correct "once a push makes them outdated" in `docs/process.md` (the inline replies paragraph), `docs/setup.md` (the `SDD gates` counting rules) and the `undecided_resolutions` docstring in `tooling/ci/triage_sweep.py`: Copilot code review resolves its own threads when a re-review finds them addressed, outdated or not (FR-004). In `docs/process.md`, also say that the index marks such an entry as `resolved on GitHub, not a decision`. Leave `docs/versioning.md` and released changelog entries unchanged.
  Check: `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py` (Harness checks in `.github/workflows/ci.yml`) pass, and quickstart steps 3 and 4 hold (FR-003, FR-005).

## Dependencies and strategy

T001 → T002 → T003. US1 is the smallest useful increment. T003 describes the
text that T002 adds, so nothing runs in parallel.
