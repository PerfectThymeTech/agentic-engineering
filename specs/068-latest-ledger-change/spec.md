# Feature Specification: Show the latest ledger change in gates.py status

**Feature Branch**: `copilot/show-latest-ledger-change`

**Created**: 2026-12-08

**Issue**: #68

**Status**: Draft

**Input**: User description: "Issue #68: Show the latest ledger change in gates.py status"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the latest ledger change in the status output (Priority: P1)

As a maintainer checking a feature (for example, from a phone), when I run the
gate ledger's status command for a feature, I see the newest history entry of
that feature's ledger under the gates, so I know when the ledger last changed
and why without opening the ledger file.

**Why this priority**: This is the whole feature: the status output is the
maintainer's quick view, and today it omits the latest history entry.

**Independent Test**: Run the status command on a ledger whose history has
several entries and confirm the output contains one `Last change:` line with
the newest entry.

**Acceptance Scenarios**:

1. **Given** a ledger whose history has one or more entries, **When** a
   maintainer runs the status command, **Then** the output contains exactly
   one `Last change:` line, placed after the gates, that shows the newest
   history entry (its date and message).
2. **Given** a ledger whose history section has no entries, **When** a
   maintainer runs the status command, **Then** the output contains no
   `Last change:` line and is otherwise unchanged.

---

### User Story 2 - See the latest change in the pull request status block (Priority: P2)

As a maintainer reading a feature pull request, the `sdd-status` block shows
the same `Last change:` line, because the block is built from the same status
output.

**Why this priority**: It follows from User Story 1 without extra work, but it
is the view most people see on GitHub.

**Independent Test**: Refresh a pull request status block for a ledger with
history and confirm the block contains the `Last change:` line.

**Acceptance Scenarios**:

1. **Given** a feature whose ledger has history, **When** the pull request
   status block is refreshed, **Then** the block shows the `Last change:` line
   with the newest history entry.

### Edge Cases

- The ledger has no `## History` section at all: no `Last change:` line.
- The `## History` section exists but only holds comments or blank lines: no
  `Last change:` line.
- The newest entry is the last entry listed, because new entries are appended
  at the end of the history.
- Content after the history section (for example, another heading) is not
  treated as a history entry.
- Both ledger kinds (feature ledgers and idea assessment ledgers) share the
  same history format.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The status command's human-readable output MUST include a line
  that starts with `Last change:` followed by the newest history entry of the
  ledger (its date and message) when the ledger's history has at least one
  entry.
- **FR-002**: The status command MUST NOT print a `Last change:` line when the
  ledger has no history entries (no history section, or a history section
  without entries).
- **FR-003**: The `Last change:` line MUST appear after the gate table, and at
  most once.
- **FR-004**: The ledger file format, the other ledger commands, and the
  existing status output lines MUST stay unchanged.
- **FR-005**: Automated tests MUST cover a ledger with history (line shown
  with the newest entry) and a ledger without history (no line).

### Key Entities

- **Gate ledger**: The per-feature `gates.md` file. Its front matter records
  the gate states; its `## History` section lists dated entries, one per line,
  oldest first.
- **History entry**: One dated line in the history section, such as
  `- 2026-12-07 — clarify passed after 1 round(s)`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For any ledger with history, a maintainer can tell the date and
  reason of the latest ledger change from the status output alone, without
  opening the ledger file.
- **SC-002**: For a ledger without history, the status output is identical to
  today's output.
- **SC-003**: The pull request status block of an active feature shows the
  latest ledger change after its next refresh.

## Assumptions

- The newest history entry is the last entry in the history section, because
  the log command appends entries at the end.
- The line shows the entry as written in the ledger, without its leading list
  marker.
- The machine-readable (JSON) status output is out of scope; the issue asks
  only for the printed `Last change:` line.
- Idea assessment ledgers get the same line, because they use the same status
  command and history format.
- The change is made in the tooling source of the ledger helper; the generated
  copy is updated the way this repository keeps generated copies in sync.
- Python 3 standard library only (issue constraint and constitution).
