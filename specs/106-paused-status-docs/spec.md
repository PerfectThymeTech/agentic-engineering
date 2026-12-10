# Feature Specification: Paused status in the device and process docs

**Feature Branch**: `copilot/feature-live-test-automatic-continuation`

**Created**: 2026-12-09

**Issue**: #106

**Status**: Draft

**Input**: User description: "Issue #106: [Feature]: Live test of automatic continuation (throwaway)"

> Throwaway live test of automatic continuation (`SDD_AUTO_CONTINUE`, #105).
> The issue and its pull request will be closed without merging.

## Clarifications

### Session 2026-12-10

- Q: Section 7's first paragraph in `docs/process.md` already mentions ⏸️ **Paused** and the task count, and it ends after the converge text; should the sentence still go word for word at the very end of that paragraph? → A: Yes (Option A): at the very end, after "...analyzed and approved again before anything else is built.", accepting the repetition.
- Q: Should the sentence in `docs/devices.md` be its own paragraph directly after the *Two kinds of cloud sessions* table? → A: Yes (Option A): its own paragraph, separated by blank lines, before the paragraph that starts "Both kinds can run the full SDD pipeline".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Learn about the paused state from the devices page (Priority: P1)

A maintainer who follows SDD pull requests on GitHub Mobile reads the devices
page and learns, right after the table that lists the session time limit,
that a paused implementation session is visible in the pull request's status
block.

**Why this priority**: The devices page is where phone users look first; the
time limit is what causes a pause.

**Independent Test**: Open `docs/devices.md` and confirm the sentence appears
directly after the table that lists the time limit, with the rest of the page
unchanged.

**Acceptance Scenarios**:

1. **Given** `docs/devices.md`, **When** a reader reaches the end of the table
   that lists the time limit, **Then** the next sentence reads "While a session
   is paused, the pull request's status block shows ⏸️ **Paused** and the task
   count."

---

### User Story 2 - Learn about the paused state from the process page (Priority: P2)

A maintainer reading the process page's implement section sees the same
sentence at the end of that section's first paragraph.

**Why this priority**: The process page is the canonical reference, but phone
users reach it second.

**Independent Test**: Open `docs/process.md` section 7 (Implement and
converge) and confirm the sentence ends the first paragraph, with the rest of
the page unchanged.

**Acceptance Scenarios**:

1. **Given** `docs/process.md`, **When** a reader reads the first paragraph of
   section 7, **Then** it ends (after "...before anything else is built.") with "While a session is paused, the pull
   request's status block shows ⏸️ **Paused** and the task count."

---

### Edge Cases

- The sentence must render the pause emoji and bold text correctly on GitHub
  web and GitHub Mobile (plain Markdown, no HTML).
- Inserting the sentence must not change any existing wording, table rows, or
  links on either page.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `docs/devices.md` MUST contain the sentence "While a session is
  paused, the pull request's status block shows ⏸️ **Paused** and the task
  count." as its own paragraph directly after the table that lists the time
  limit, before the paragraph that starts "Both kinds can run the full SDD
  pipeline".
- **FR-002**: `docs/process.md` MUST contain the same sentence, word for word,
  at the very end of the first paragraph of section 7 (Implement and
  converge), after "...analyzed and approved again before anything else is
  built.". The repetition of the existing pause wording earlier in that
  paragraph is accepted.
- **FR-003**: Apart from the inserted sentence, the existing wording of both
  pages MUST stay unchanged.
- **FR-004**: The change MUST NOT modify any file outside the two pages and
  this feature directory (`specs/106-paused-status-docs/`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The exact sentence appears once in the stated position on each
  of the two pages (2 of 2 pages).
- **SC-002**: A diff of each page against the default branch shows only the
  inserted sentence (0 other changed lines of wording).
- **SC-003**: The pull request changes no files outside the two pages and the
  feature directory.

## Assumptions

- The table "that lists the time limit" in `docs/devices.md` is the table
  under *Two kinds of cloud sessions*, whose last row is *Time limit*.
- "The first paragraph of section 7" is the paragraph that starts with
  "`/speckit-implement` works through `tasks.md`" and runs until the first
  blank line (it ends with "...analyzed and approved again before anything
  else is built.").
- No diagrams, UI, or tests are needed (documentation only).
