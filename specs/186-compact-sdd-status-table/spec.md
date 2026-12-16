# Feature Specification: Compact SDD status table

**Feature Branch**: `marvinbuss-compact-sdd-status-table`

**Issue**: #186

**Created**: 2026-12-16

**Status**: Draft

**Input**: [Feature request #186](https://github.com/PerfectThymeTech/agentic-engineering/issues/186):
make the four status fields easy to scan in a pull request description
without expanding the full gate ledger.

## Clarifications

### Session 2026-12-16

- Q: What should readers see first on a phone? → A: Field and Status columns with Stage, Tasks, Next and Changes in order, followed by evidence and questions. Keep Gate details collapsed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read the next action on a phone (Priority: P1)

As a maintainer, I want to find the current stage, task progress, next
action and scope together before deciding whether to read the details.

**Why this priority**: The table should make the four answers easier to
compare without bringing back the full ledger at the top of the description.

**Independent Test**: Open a newly generated description at phone width,
read all four values with Gate details closed, then expand the ledger.

**Acceptance Scenarios**:

1. **Given** a feature in review, **When** I open its description, **Then**
   the first content under SDD status is a visible table like this:

   | Field | Status |
   | --- | --- |
   | **Stage** | Review · round 1 |
   | **Tasks** | 9/9 |
   | **Next** | Reviewers: review this revision |
   | **Changes** | 10 feature artifacts · 4 test paths · 8 other paths |

2. **Given** a long review action with a discussion link and mixed changes,
   **When** I read the summary on a narrow screen, **Then** values wrap
   within their cells, the link works and no horizontal scrolling is needed.
3. **Given** a feature awaiting answers, **When** I read past the table,
   **Then** I can find the revision, check evidence, artifacts, questions
   and reply instructions without opening Gate details. Expanding it reveals
   the same complete ledger as before.

### User Story 2 - Keep the layout after refresh (Priority: P1)

As a pull request author, I want the table to stay current without having
to repair the layout or restore my own text after an update.

**Why this priority**: A layout that disappears on the next refresh does
not solve the problem for existing pull requests.

**Independent Test**: Refresh a description containing the old managed
bullets and custom text twice, then change the stage and refresh again.

**Acceptance Scenarios**:

1. **Given** an existing managed bullet summary, **When** automatic refresh
   runs, **Then** one table replaces the four bullets and my surrounding
   summary, comments and checklist remain intact.
2. **Given** that table, **When** the same inputs are refreshed again by
   either the agent or automation, **Then** the description is unchanged.
3. **Given** a change from a paused task to automatic continuation, **When**
   the status refreshes, **Then** Next and the supporting guidance agree,
   with no stale command or duplicate table.

### Edge Cases

- No tasks, unavailable change counts and missing check evidence retain
  their distinct messages rather than implying completion or success.
- Literal pipes, backslashes and line breaks in values must not split a
  cell or add rows. Intentional links and inline commands remain usable.
- Ambiguous or missing ownership markers do not grant permission to replace
  an author's table. Older status-only descriptions keep their existing
  ownership limits and advisory text.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: New and refreshed SDD feature and bug descriptions MUST show
  one two-column Markdown table directly under SDD status, outside Gate
  details. Use Field and Status as headings, with Stage, Tasks, Next and Changes
  as row labels in that order instead of summary bullets.
- **FR-002**: The table MUST preserve the current stage and applicable
  round or pass, progress, responsible party and next action, change counts
  and fallback messages. It MUST keep content within its intended cell
  and preserve the meaning of punctuation, links and commands.
- **FR-003**: Readers MUST be able to read every summary value at phone
  width without horizontal scrolling, clipping or expansion.
- **FR-004**: The full gate table MUST remain collapsed by default under
  Gate details. Revision and check links or availability notices, artifacts,
  questions, answer instructions and continuation guidance MUST retain
  their current visibility, destinations and conditions below the summary.
- **FR-005**: Automatic and agent refreshes MUST replace the old managed
  summary in place, preserve author-owned text and existing ownership rules,
  and produce no change on a repeat with identical inputs.
- **FR-006**: Directly related reading guidance MUST describe the visible
  summary and where to find the full ledger.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At a 320-pixel viewport and at desktop width, a reader can
  identify all four answers in order with zero expansions and zero
  horizontal scrolling in rendered examples for review, waiting for a
  person and paused work, including a long review action.
- **SC-002**: In creation and refresh examples, the rendered summary always
  has two columns and four data rows, including punctuation and multiline
  cases. All expected links, commands and questions remain usable, and
  one expansion reveals every gate.
- **SC-003**: For both old bullet and current table descriptions, a second
  identical refresh changes zero characters. A changed status updates the
  appropriate values with zero author edits lost and no duplicate summary.
- **SC-004**: The relevant documentation matches the rendered field order
  and collapsed ledger, without instructing authors to edit generated text.

## Assumptions

- [PR #172](https://github.com/PerfectThymeTech/agentic-engineering/pull/172)
  supplies example values only. The table changes the presentation of
  [the previous summary](../155-refresh-pr-metadata/spec.md) (FR-002),
  not the choice of information or the decision to collapse the ledger.
- Existing refresh eligibility, gate decisions, review and evidence
  selection, titles and issue references stay unchanged. No bulk edits,
  dashboard changes or idea assessment changes are included.
- Verify actual rendered output, not just the source. Keep any rendered
  comparison in session files, outside the repository.
