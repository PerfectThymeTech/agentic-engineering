# Feature Specification: Expanded SDD gate details

**Feature Branch**: `marvinbuss-expanded-sdd-gate-details`

**Issue**: #189

**Created**: 2026-12-16

**Status**: Draft

**Input**: "Keep the compact summary and show the full gate table expanded below it."

## Clarifications

### Session 2026-12-16

- Q: Should the full gate table start open with an option to collapse it, or stay visible without a toggle? → A: Option A. Put Gate details directly below the compact summary, expanded by default with a collapse toggle.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the next action and every gate (Priority: P1)

As a maintainer reading an SDD pull request on a phone or desktop, I want to
see what to do next, then read the full ledger without opening anything.

**Why this priority**: The summary identifies the next action, but only the
ledger shows the state of all seven gates and the counts behind them.

**Independent Test**: Open a generated description with a clarification in
progress, pending gates and open questions. Read both tables without clicking.

**Acceptance Scenarios**:

1. **Given** a new feature or bug description, **When** I read SDD status,
   **Then** the compact summary comes first and the expanded Gate details
   table follows immediately, before evidence, links and questions.
2. **Given** a narrow screen, **When** I scroll down, **Then** I can read
   the state icons, labels and complete notes, including zero counts, and
   reach the evidence, artifacts and instructions for answering questions.
3. **Given** the open ledger, **When** I collapse Gate details, **Then**
   the summary and supporting information remain visible and I can reopen
   the same ledger.

### User Story 2 - Keep the layout across refreshes (Priority: P1)

As a reviewer, I want the automatically refreshed description to present the
same two tables as a newly generated one without losing the author's notes.

**Why this priority**: A refresh must not hide the ledger again or leave an
outdated second copy of it.

**Independent Test**: Refresh a previously collapsed status with surrounding
author text twice, then change the active gate and refresh again.

**Acceptance Scenarios**:

1. **Given** an eligible older description, **When** its status refreshes,
   **Then** one compact summary and one expanded ledger replace the old
   layout, and an identical refresh leaves the description unchanged.
2. **Given** a new gate state, **When** the status refreshes, **Then** the
   summary and ledger agree with the current state and the author's title,
   notes and checklist remain intact.

### Edge Cases

- Missing checks, partial results, missing artifacts and no open questions
  must not hide a gate or add empty sections between the tables.
- Long notes, multi-digit counts and links must not truncate a value, split
  a row into extra columns or make a question look like a ledger entry.
- A description that is not safe to refresh stays untouched. Existing
  advisory text on eligible older descriptions remains available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Generated SDD feature and bug descriptions MUST start their
  status section with the existing Field and Status table, preserving Stage,
  Tasks, Next and Changes in that order, their values and their links.
- **FR-002**: Gate details MUST follow immediately, separated only by its
  label and spacing. Both tables MUST be visible by default without a click.
  Readers MUST be able to collapse and reopen Gate details independently
  of the compact summary, evidence, artifact links and questions.
- **FR-003**: The second table MUST retain Gate, State and Notes, and the
  rows Clarify loop, Plan, Tasks, Analyze loop, Approval to implement,
  Implement and Converge loop in order. Preserve all state icons and text,
  rounds, passes, accepted risks and other notes from the current ledger.
- **FR-004**: Preserve applicable revision and check links, unavailable or
  partial evidence notices, artifact links, questions, reply instructions,
  continuation guidance and advisories after the two tables.
- **FR-005**: Initial generation and automatic refresh MUST use the same
  layout. Repeated refreshes MUST preserve existing ownership boundaries,
  skip conditions, issue references, attribution and author content.
- **FR-006**: Both tables MUST remain readable on mobile and desktop. User
  guidance MUST describe the order and how to find evidence and questions
  without requiring a reader to expand the ledger.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At 320-pixel and 1280-pixel viewport widths a reader can name
  the next action and read all four summary rows and seven gate rows with
  zero clicks, no clipped text and no horizontal page scrolling.
- **SC-002**: In examples with zero and nonzero loop counts, all seven states
  and notes match the ledger. Every applicable supporting link, question and
  instruction remains available below the tables even when Gate details is
  collapsed. Reopening it restores all seven rows unchanged.
- **SC-003**: Two consecutive refreshes with identical inputs yield identical
  descriptions with one of each table. A subsequent gate change updates both
  views without changing author content.
- **SC-004**: Assessment descriptions and descriptions previously skipped
  by refresh have no observable changes.

## Assumptions

- This presentation change builds on the compact summary from #187. It
  supersedes only the initial visibility and placement of Gate details
  for future SDD generation and eligible refreshes.
- The existing ledger and evidence remain authoritative. Gate decisions,
  automatic triggers, assessments and the dashboard are unchanged. No
  migration, prior specification edits or release changes are included.
