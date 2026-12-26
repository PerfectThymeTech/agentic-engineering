# Feature Specification: Workbench commands finish or explain why

**Feature Branch**: `marvinbuss-fix-workbench-command-crashes`

**Created**: 2026-12-26

**Status**: Draft

**Input**: Issue #328, "Workbench route, question add and cycle start stop with a traceback"

Restores FR-001 of `specs/233-cowork-research-shared-saves` (work on a shared
record through a verified mapping) and FR-020 of
`specs/274-preserve-discovery-answers` (existing controls keep working).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Plan routes and add questions (Priority: P1)

An architect asks the Workbench for the route plan of the open findings, or
adds a question, on a private record or on a shared one with current mapping
evidence.

**Why this priority**: Both commands always fail today, so review findings
can't be routed and new questions can't be saved.

**Independent Test**: Run both commands as a person would type them, on a
private record without evidence and on a shared record with evidence.

**Acceptance Scenarios**:

1. **Given** a private record, **When** the architect asks for the route plan
   without mapping evidence, **Then** the plan is returned.
2. **Given** an open working copy, **When** the architect adds a valid
   question without mapping evidence, **Then** the question is saved.
3. **Given** a shared record and current mapping evidence, **When** the
   architect runs either command with that evidence, **Then** the command uses
   it.
4. **Given** a shared record without evidence, **When** the architect runs
   either command, **Then** the existing request for evidence is shown, not a
   crash.

### User Story 2 - Start a cycle where a folder can't be renamed (Priority: P1)

An operator starts a cycle, imports a draft or prepares a handoff in a folder
whose file system refuses to rename a directory, as some Cowork session
folders do.

**Why this priority**: The operator can't continue and the current message
doesn't say what to do.

**Independent Test**: Make the folder refuse the rename, run each command and
compare the record, its lock and the target folder with their earlier state.

**Acceptance Scenarios**:

1. **Given** a folder that refuses directory renames, **When** the operator
   starts a cycle there, **Then** the command stops with a message that says
   why, that nothing was started and which folder to use instead.
2. **Given** that refusal, **When** the operator repeats the command with a
   new folder in the named location, **Then** the cycle starts.
3. **Given** an earlier, finished working copy in the target folder, **When**
   the rename is refused, **Then** that copy is still there and unchanged.
4. **Given** a reviewed working copy, **When** the operator prepares a handoff
   in such a folder, **Then** the same kind of message is shown and no handoff
   folder is left.

### Edge Cases

- No alternative can be confirmed, or the refused folder is already in the
  suggested location: the message describes the kind of folder needed and
  names none.
- The suggested location is itself in a synced folder: it isn't suggested.
- A rename that is only briefly blocked still succeeds after the existing
  retries.
- The command is killed before the new working copy is in place: an earlier
  copy is still complete, in its place or under another name next to it.
- Someone passes evidence to a command that doesn't need it: it still works.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The route plan for a record MUST work without mapping evidence
  where none is required, and MUST use the evidence when it is supplied.
- **FR-002**: Adding a question MUST work without mapping evidence where none
  is required, and MUST use the evidence when it is supplied.
- **FR-003**: When the working folder refuses the final rename, starting,
  importing or staging a cycle MUST stop with a clear message. The record, its
  lock and any earlier working copy MUST stay as they were, and no partial
  working copy may remain. One exception: if the folder also refuses to give
  the earlier working copy its name back, that copy MUST stay complete under
  another name next to it, and the message MUST name that folder.
- **FR-004**: When the output folder refuses the final rename, preparing a
  handoff MUST stop with a clear message and leave no output folder.
- **FR-005**: That message MUST say that the folder can't be renamed, that
  nothing was started or handed off, and which option to change. It MUST name a
  location only after confirming that renaming a folder works there and that it
  isn't in a synced folder.
- **FR-006**: Features, question content, approvals, evidence checks and the
  retry of a briefly blocked rename MUST stay unchanged.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Both commands succeed in every tested case with and without
  evidence, run as a person would type them.
- **SC-002**: In every tested refusal, the record and earlier files are
  byte-for-byte unchanged and nothing new is left behind. In the one exception
  in FR-003, the earlier copy is byte-for-byte unchanged under its new name.
- **SC-003**: An operator can continue after a refusal by following the
  message once.

## Assumptions

- A working copy or a handoff in a temporary location is acceptable. Such a
  location may not outlast the session, so the guidance says so.
- Creating a new record was checked and isn't affected.
- An open cycle can only be resumed by the build that started it. This
  existing rule stays.
