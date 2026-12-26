# Tasks: Workbench commands finish or explain why

**Input**: [Plan](plan.md), [specification](spec.md) and
[quickstart](quickstart.md). Paths are under `cowork/architecture-workbench/`.

Commit each failing test with its fix, or just before it. Record observed
results in the ledger history, not here.

## Phase 1: User Story 1 - Plan routes and add questions (P1, MVP)

**Independent test**: Run both commands through the real command line with and
without evidence.

- [X] T001 [US1] Add failing tests to `tests/test_research_saves.py` that call `route --root` and `question add` through the command line on a private record without evidence and on a shared record with and without evidence (FR-001, FR-002).
- [X] T002 [US1] Add `--mapping-evidence` to `route` and pass it on in `question add` in `tools/workbench.py` (FR-001, FR-002, FR-006).

## Phase 2: User Story 2 - Start a cycle where a folder can't be renamed (P1)

**Independent test**: Refuse directory renames and compare every file before
and after.

- [X] T003 [US2] Add failing tests to `tests/test_workbench.py` and `tests/test_research_saves.py` for a refused rename in `cycle start` (message, working alternative, lock, record and earlier copy unchanged, nothing left), for the message when no alternative can be named, for `cycle import` and `cycle handoff`, and for a rename that Windows blocks only briefly (FR-003, FR-004, FR-005, FR-006).
- [X] T004 [US2] Add the rename helper to `tools/workbench.py` and use it for working copies and handoffs, as planned in design items 2 to 4 (FR-003, FR-004, FR-005, FR-006).

## Phase 3: Finish

- [X] T005 Update `CHANGELOG.md` and `docs/operating-guide.md`, then run every quickstart check (FR-005, SC-001, SC-002, SC-003).

## Phase 4: Review follow-up - never lose the earlier copy (P1)

**Independent test**: Refuse only the final rename and compare every file
before and after.

- [X] T006 [US2] Add failing tests to `tests/test_workbench.py` for a working copy that replaces an earlier one: only the final rename is refused, the earlier copy can't get its name back, and the earlier copy can't be deleted at the end (FR-003, FR-005).
- [X] T007 [US2] Keep the earlier copy next to the target until the new one is in place in `tools/workbench.py`, as planned in design item 3, then run every quickstart check again (FR-003, FR-005, FR-006, SC-002).

## Dependencies

T001 before T002, T003 before T004, both stories before T005, T006 before T007.
