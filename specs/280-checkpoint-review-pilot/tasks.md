# Tasks: Checkpoint review pilot (temporary synthetic test)

**Input**: Design documents from `specs/280-checkpoint-review-pilot/`

**Prerequisites**: plan.md, spec.md, quickstart.md

## Phase 1: User Story 1 - Read a synthetic sample catalog (Priority: P3)

**Goal**: One synthetic document that satisfies FR-001, FR-002 and FR-003.

**Independent Test**: The three checks in quickstart.md.

- [X] T001 [US1] Add `specs/280-checkpoint-review-pilot/sample-catalog.md` with a synthetic-data notice, records SYN-001 to SYN-003 and the line `Total records: 3` (FR-001, FR-002, FR-003).
  Check: run the three checks in `quickstart.md` before and after adding the
  file. They fail before and give the expected output after. Record the
  observed results in ledger history with `gates.py log`.
