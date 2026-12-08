# Feature Specification: Link the review guidelines from the README

**Feature Branch**: `copilot/link-review-guidelines-readme`

**Created**: 2026-12-08

**Issue**: #81

**Status**: Draft

**Input**: User description: "Issue #81: [Feature]: Link the review guidelines from the README"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the review guidelines in the documentation table (Priority: P1)

As a new contributor, I open the README's documentation table and find the review guidelines next to the other process documents, without having to spot them in the repository layout block.

**Why this priority**: It is the only scenario in the issue. Today the review guidelines are discoverable only through the repository layout block.

**Independent Test**: Open the README, scan the documentation table, and confirm it has a "Review guidelines" row that links to the review guidelines document with a one-line description; follow the link and confirm it opens the review guidelines.

**Acceptance Scenarios**:

1. **Given** the README's documentation table, **When** a reader scans it, **Then** it has a "Review guidelines" row whose first column links the review guidelines document (`REVIEW.md`) and whose second column is a one-line description.
2. **Given** the README before and after the change, **When** the two are compared, **Then** the only difference is the added table row.

### Edge Cases

- The link must resolve from the README's location (the repository root) both on GitHub and in a local checkout.
- The description must stay on one line so the table still renders as a two-column table.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The README's documentation table MUST contain a row whose first column is a link labeled "Review guidelines" that targets the review guidelines document (`REVIEW.md`).
- **FR-002**: That row's second column MUST be a one-line description of the review guidelines, in the style of the other rows.
- **FR-003**: The row MUST follow the table's existing format: a link in the first column and a short description in the second.
- **FR-004**: No other README content MUST change; the added row is the only difference.

### Out of scope

Changes to `REVIEW.md` itself or to any other document, including the README's repository layout block.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A reader finds a link to the review guidelines in the README's documentation table on the first scan, with no need to read the repository layout block.
- **SC-002**: The link opens the review guidelines document from the README on GitHub (0 broken links).
- **SC-003**: The README diff for this change contains exactly one added line and no removed or modified lines.

## Assumptions

- The review guidelines document stays at the repository root as `REVIEW.md`.
- The description summarizes what `REVIEW.md` already says: guidelines that every reviewer (people, Copilot code review, and the spec-conformance reviewer) applies.
- The row's position in the table is a presentation choice that does not change the acceptance criteria; a sensible default is near the other process documents.
