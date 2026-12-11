# Feature Specification: Pointer to the SDD agents' rules

**Feature Branch**: `copilot/fix-98260977-1482206844-70514b67-4915-4b20-816a-e9b8ca198cd5`

**Created**: 2026-12-11

**Issue**: #122

**Status**: Draft

**Input**: User description: "Issue #122: [Test] Live check for #118: custom agent first session. Add one short pointer to the *SDD agents' rules* section of `.github/copilot-instructions.md`, so people who follow an agent's work from GitHub Mobile can find the rules the implementing agent follows."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the agents' rules from the docs (Priority: P1)

A maintainer answers an agent's questions on a phone. They want to know why a session paused or what it will do next, so they open the docs and follow one link to the rules the implementing agent follows.

**Why this priority**: It is the whole feature: one pointer that makes the rules reachable from the docs people already read.

**Independent Test**: Open the chosen documentation page on GitHub (web or Mobile), follow the new link, and land on the *SDD agents' rules* section of `.github/copilot-instructions.md`.

**Acceptance Scenarios**:

1. **Given** the chosen documentation page, **When** a reader looks for where the agents' rules live, **Then** they find one or two sentences that explain what the rules cover and link to them.
2. **Given** the new link, **When** a reader follows it, **Then** it opens the *SDD agents' rules* section of `.github/copilot-instructions.md`.

---

### Edge Cases

- The section heading in `.github/copilot-instructions.md` is renamed later: the link then lands at the top of the file, which still holds the rules; renaming it is out of scope here.
- A reader on GitHub Mobile: the link is relative, so it opens inside the same repository on any client.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The pointer MUST be placed in [NEEDS CLARIFICATION: which page holds the pointer: `README.md` or `docs/devices.md`?].
- **FR-002**: The pointer MUST be one or two sentences that contain exactly one relative link to the *SDD agents' rules* section of `.github/copilot-instructions.md`.
- **FR-003**: The change MUST NOT touch any other file content: no change to the rules themselves, no other documentation edits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From the chosen page, a reader reaches the *SDD agents' rules* section in one tap or click.
- **SC-002**: The documentation change adds one or two sentences and exactly one link, with no other edits outside this feature's directory.

## Assumptions

- Docs only: no scripts, workflows, or shared assets change.
- The link uses the heading anchor GitHub generates for *SDD agents' rules*.
- The issue is a throwaway live check for #118; it will be closed without merging.
