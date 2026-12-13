# Feature Specification: Budget note on pushes

**Feature Branch**: `copilot/issue-133-add-session-time-note`

**Created**: 2026-12-13

**Issue**: #133

**Status**: Draft

**Input**: User description: "Issue #133: [Test] Post-merge check for #130: budget note on pushes. Maintainers who follow a session from GitHub Mobile can't tell how much of the session's time is left. Add one short sentence saying that each push's result carries the session time left, so a reader knows where to look."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the minutes left of a running session (Priority: P1)

As a maintainer following a running cloud agent session on my phone, I read the documentation and learn that each push's result in the session log carries the session time left, so I know where to look for it.

**Why this priority**: It is the only outcome the issue asks for; without it a reader has no pointer to the minutes-left note.

**Independent Test**: A reader who opens the chosen document finds one short statement that each push's result shows the session time left.

**Acceptance Scenarios**:

1. **Given** the chosen document, **When** a maintainer reads it, **Then** it states in one or two sentences that each push's result carries the session time left.
2. **Given** the change, **When** a reviewer compares it with the default branch, **Then** only those one or two sentences were added to the documentation (besides this feature's own directory).

### Edge Cases

- A session without a recorded start (a local or live session) shows no minutes-left note; the sentence must not promise a note there.
- Under the reserve, the note becomes a stop notice; the sentence needn't describe that, and must not contradict it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The documentation MUST state, in one or two sentences, that each push's result in a cloud agent session carries the session time left.
- **FR-002**: The sentence MUST go in [NEEDS CLARIFICATION: which document — `README.md` or `docs/devices.md`?].
- **FR-003**: The change MUST NOT alter anything else: no other documentation edits and no change to the budget hook.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer who reads the chosen document can say where the session's minutes left appear, in under one minute.
- **SC-002**: The documentation diff outside `specs/133-budget-note-docs/` adds at most two sentences and changes nothing else.

## Assumptions

- The note described is the existing one from #130: while time remains, each push's result shows the minutes left; it appears only in cloud agent sessions that recorded a session start.
- Changing the budget hook itself is out of scope.
- This is a throwaway post-merge check for #130; it will be closed without merging.
