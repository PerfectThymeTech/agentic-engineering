# Feature Specification: Pointer to the SDD agents' rules

**Feature Branch**: `copilot/fix-98260977-1482206844-25ba5286-c8c6-4fd6-8a85-1d888a9f2eef`

**Created**: 2026-12-11

**Issue**: #125

**Status**: Draft

**Input**: User description: "Issue #125: [Test] Live check for #118: custom agent first session (tasks API). Add one short pointer to the *SDD agents' rules* section of `.github/copilot-instructions.md` so people who follow an agent's work from GitHub Mobile can find the rules the implementing agent follows."

> Throwaway live check for #118. The issue and its pull request will be closed without merging.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the agents' rules from a phone (Priority: P1)

A maintainer answering an agent's questions on a phone opens the docs and follows one link to the rules the implementing agent follows, so they can check why a session paused or what it will do next.

**Why this priority**: It is the whole feature.

**Independent Test**: Open the chosen doc on GitHub (web or Mobile), follow the new link, and land on the *SDD agents' rules* section of `.github/copilot-instructions.md`.

**Acceptance Scenarios**:

1. **Given** the chosen doc, **When** a reader looks for the agents' rules, **Then** one or two sentences point to them with one relative link.
2. **Given** the link, **When** a reader follows it on GitHub, **Then** it opens `.github/copilot-instructions.md` at the *SDD agents' rules* heading.

### Edge Cases

- The heading's anchor changes later: the link would then open the top of the file, which still holds the rules; the link check in CI catches a broken file path.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The documentation MUST contain one relative link to the *SDD agents' rules* section of `.github/copilot-instructions.md`.
- **FR-002**: The pointer MUST be one or two sentences, and the change MUST make no other edits.
- **FR-003**: The pointer MUST be placed in [NEEDS CLARIFICATION: `README.md` or `docs/devices.md`? The issue leaves this open.].
- **FR-004**: The rules themselves MUST NOT change.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From the chosen doc, a reader reaches the *SDD agents' rules* section with exactly one tap or click.
- **SC-002**: The diff touches only the chosen doc (plus this feature's `specs/` directory), and adds at most two sentences.

## Assumptions

- The pointer is docs only; no scripts, workflows, or templates change.
- GitHub renders the heading's anchor as `#sdd-agents-rules`.
