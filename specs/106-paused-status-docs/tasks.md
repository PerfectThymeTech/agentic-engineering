# Tasks: Paused status in the device and process docs

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)

**Tests**: none (documentation only; the issue says no tests are needed). Each
task's acceptance check is in [plan.md](plan.md#verification).

The sentence for both tasks, word for word:

> While a session is paused, the pull request's status block shows ⏸️ **Paused** and the task count.

## Phase 1: Device docs (User Story 1, P1)

- [ ] T001 [US1] Add the sentence as its own paragraph (blank line before and after) directly after the *Two kinds of cloud sessions* table, whose last row is *Time limit*, and before "Both kinds can run the full SDD pipeline" in docs/devices.md (FR-001, FR-003)

## Phase 2: Process docs (User Story 2, P2)

- [ ] T002 [US2] Append the sentence on a new line at the very end of the first paragraph of section 7 (Implement and converge), after "analyzed and approved again before anything else is built.", in docs/process.md (FR-002, FR-003)
