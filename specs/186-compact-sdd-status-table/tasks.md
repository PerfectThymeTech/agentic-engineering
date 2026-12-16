# Tasks: Compact SDD status table

**Input**: [Spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [contract](contracts/status-summary.md)
and [quickstart](quickstart.md).

**Prerequisites**: Human approval in the ledger before implementation.
Each task is one independently verified push with only its checkbox ticked.

## Phase 1: Setup

Use the existing Python harness and GitHub Markdown preview. No new setup
or dependency changes are required.

## Phase 2: Foundational

The shared formatter, ownership checks and mocked PR lifecycle already
exist. No separate infrastructure change is needed.

## Phase 3: User Story 1 - Read the next action on a phone (P1, MVP)

**Goal**: Read all four values without opening the ledger.
**Independent test**: Inspect new feature and bug proposals and measure the
rendered table with Gate details closed.

- [ ] T001 [US1] In `tooling/tests/test_pr_state.py`, replace bullet-specific expectations and test the [table contract](contracts/status-summary.md) first for both creation modes and the shared formatter. Cover the [Stage, Tasks, Next and Changes fields](data-model.md), open rounds, empty and unavailable states, review links, paused commands, automatic continuation, literal pipes, adjacent backslashes and CR/LF/CRLF. Assert evidence, artifacts and safe questions stay outside the closed ledger and assessments do not gain this table. Then change only the final formatting in `feature_summary` in `tooling/ci/status_block.py` (FR-001, FR-002, FR-004; SC-002).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` (quickstart) fails on the old bullets before the change, then passes with exactly two columns and four ordered data rows, intact links and no extra rows from punctuation.
- [ ] T002 [US1] Render the generated examples from `specs/186-compact-sdd-status-table/quickstart.md` at 320 and 1280 CSS pixels, including review with a long action, pending questions, paused work and escaped text. Correct any presentation defects in `tooling/ci/status_block.py` with regression coverage first in `tooling/tests/test_pr_state.py` (FR-002 through FR-004; SC-001, SC-002).
  Check: follow the quickstart browser measurements; expect no clipping or horizontal overflow, intact visible values and links, and the full ledger after one expansion. Rerun `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` (quickstart) if code changes; expect all green. Log measurements in ledger history with `gates.py log`; keep rendered comparisons only in session files.

## Phase 4: User Story 2 - Keep the layout after refresh (P1)

**Goal**: Replace the old layout once and keep author edits.
**Independent test**: Replay a managed bullet description through the
mocked CLI with identical and changed inputs.

- [ ] T003 [US2] Extend `StatusBlockTest.refresh` scenarios in `tooling/tests/test_pr_state.py` for preview and automatic refresh from old bullets, repeated table refresh and a change from paused to automatic continuation. Exercise custom text and checklists, legacy boundaries, missing or ambiguous markers and concurrent edits. If needed, fix only table formatting in `tooling/ci/status_block.py` after reproducing a failure (FR-001, FR-004, FR-005; SC-002, SC-003).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` (quickstart) passes; preview matches the first update, one table replaces the bullets, identical input causes no second write, changed guidance replaces the stale command, author text survives and unsafe edits produce no writes.

## Phase 5: Polish and cross-cutting concerns

- [ ] T004 Update section 3 of `docs/process.md` to explain the visible Field and Status table, the order of the four rows, evidence and questions below, and the initially collapsed Gate details (FR-006; SC-004).
  Check: compare the reading instructions with the quickstart creation and refresh previews. Expect the same order and disclosure, no obsolete four-line guidance and no instruction to edit generated content.

## Dependencies and execution order

T001 enables T002 and T003. Finish the mobile story before the refresh
story, then verify the documentation against both. No parallel code
pushes: the stories share a formatter and test module. Within US1 the two
viewport checks can run independently; within US2 the legacy and marked
footer fixtures can be replayed independently.

## Implementation strategy

Deliver the shared table with its tests first, verify real rendering,
then prove repeated refresh and align the reading guide. No live writes to
example PRs are required.
