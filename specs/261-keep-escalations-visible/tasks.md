# Tasks: Keep pending decisions visible on resolved threads

Use the [spec](spec.md), [plan](plan.md) and [quickstart](quickstart.md).
Record test results in ledger history or the pull request, never here.

## Phase 1: Setup

None. The harness and the test fixtures exist, and nothing blocks both
stories, so there is no foundational phase either.

## Phase 2: US1 - See which pending decisions GitHub hides (P1)

**Independent test:** render one index with open and resolved escalations;
only the resolved, undecided entry has the new state text.

- [X] T001 [US1] Add the failing regression test `test_resolved_undecided_entry_says_resolving_is_not_a_decision` to `tooling/tests/test_triage_decisions.py`, using the existing fixtures. In one index, assert the full state text of a resolved undecided thread (FR-001) and of an open undecided thread, a resolved thread with `triage: apply`, a resolved thread with `triage: explain` and a resolved handoff (FR-002). Assert that the resolved undecided ID stays in `view.selectable`.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` (quickstart step 1) fails only in this test, because the resolved undecided entry reads `undecided · Next: maintainer`. T002 makes it pass.
- [X] T002 [US1] In `View.render()` in `tooling/ci/triage_decisions.py`, use the FR-001 state text when an entry has no decision and `thread["isResolved"]` is true. Leave the claimed, handoff and resolution-pending branches, `digest` and `selectable` unchanged. Add one `CHANGELOG.md` entry under `[Unreleased]` for the index text (#261).
  Check: the T001 command passes, with no existing test edited.

## Phase 3: US2 - Accurate guidance about who resolves threads (P2)

**Independent test:** read both passages; they name the re-review as the
usual cause and don't limit it to outdated threads.

- [X] T003 [US2] Correct "once a push makes them outdated" in `docs/process.md` (the inline replies paragraph), `docs/setup.md` (the `SDD gates` counting rules) and the `undecided_resolutions` docstring in `tooling/ci/triage_sweep.py`: Copilot code review resolves its own threads when a re-review finds them addressed, outdated or not (FR-004). In `docs/process.md`, also say that the index marks such an entry as `resolved on GitHub, not a decision`. Leave `docs/versioning.md` and released changelog entries unchanged.
  Check: `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py` (Harness checks in `.github/workflows/ci.yml`) pass, and quickstart steps 3 and 4 hold (FR-003, FR-005).

## Phase 4: US1 - Keep near-limit indexes whole (P1)

**Independent test:** an index that fit before the marker still lists every
entry and reply option within 60,000 UTF-8 bytes.

- [X] T004 [US1] Add the failing regression `test_marked_index_that_fit_before_stays_whole` to `tooling/tests/test_triage_decisions.py`, using the existing fixtures. Build one index whose render without markers fits the limit but whose full render with markers doesn't, with at least two marked entries whose excerpts contain multibyte characters, plus an open undecided and a decided entry. Assert that the view stays complete, the rendered body is at most `LIMIT` UTF-8 bytes, `selectable` is unchanged, every entry keeps its ID link, state text and escalation link, marked entries' excerpts are prefixes of their full excerpts, and unmarked entries' lines are unchanged (contract steps 1 and 2). In a second index whose marked entries' excerpts are too short to make room, assert that the render equals the text without markers and every ID stays selectable (contract step 3).
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` fails only in this test, because the index falls back to `Incomplete or oversized index`. T005 makes it pass.
- [X] T005 [US1] In `View.render()` in `tooling/ci/triage_decisions.py`, apply the [size boundary](contracts/decision-index.md#size-boundary) when the full render exceeds `LIMIT`. Leave `LIMIT`, the check in `__init__`, `digest`, `code`, `selectable` and `choose()` unchanged. Extend the #261 entry in `CHANGELOG.md` to say that marked entries' excerpts may be shortened near the size limit.
  Check: the T004 command passes with no existing test edited, and `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py` pass.

## Dependencies and strategy

T001 → T002 → T003 → T004 → T005. US1 is the smallest useful increment.
T003 describes the text that T002 adds, and T004 and T005 change the same
method and test file, so nothing runs in parallel.

## Phase 5: Convergence

- [ ] T006 [US1] In `View.render()` in `tooling/ci/triage_decisions.py`, shorten marked entries' excerpts only when the index fits `LIMIT` without markers. Otherwise return that unmarked text, so the unchanged check in `__init__` applies the inline-only fallback, per FR-001 and the spec's size boundary edge case ("An index that was already over the limit keeps the existing inline-only fallback"; Q5) (contradicts). First add a failing regression to `tooling/tests/test_triage_decisions.py`: an index over the limit without markers, where shortening a marked entry's excerpts would make it fit, keeps `complete` false and `selectable` empty.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py -v` fails only in the new test before the fix and passes after it with no existing test edited. `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py` pass. Record the observed results in the ledger history (`gates.py log`).
