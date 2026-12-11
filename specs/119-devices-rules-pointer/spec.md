# Feature Specification: Point to the agents' rules in the devices guide

**Feature Branch**: `119-devices-rules-pointer`

**Created**: 2026-12-11

**Issue**: #119

**Status**: Draft

**Input**: User description: "Issue #119: point to the agents' rules in docs/devices.md"

## Clarifications

### Session 2026-12-11

- Q: Where in `docs/devices.md` should the pointer to the agents' rules go? → A: One sentence at the end of the introduction, before *What each client can do*.
- Q: Where should the devices guide link to the agents' rules now that the specified file was removed? → A: The SDD agents' rules section in `.github/copilot-instructions.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the agents' rules from any device (Priority: P1)

As a maintainer answering an agent's questions from GitHub Mobile, I open the devices guide and follow one link to the rules the implementing agent follows, so I can see why a session paused and what it does next.

**Why this priority**: It's the whole feature.

**Independent Test**: Open `docs/devices.md` on GitHub and follow the pointer to the SDD agents' rules section in `.github/copilot-instructions.md`.

**Acceptance Scenarios**:

1. **Given** the devices guide, **When** a reader looks for the agents' rules, **Then** they find one link to the SDD agents' rules section in `.github/copilot-instructions.md`.

### Edge Cases

- The rules file moves: the link breaks, and the docs need an update like any other relative link.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `docs/devices.md` MUST link the SDD agents' rules section in `.github/copilot-instructions.md` exactly once, with a relative link.
- **FR-002**: The pointer MUST be one sentence at the end of the introduction, before *What each client can do*.
- **FR-003**: No other file changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From `docs/devices.md`, a reader reaches the agents' rules in one click.

## Assumptions

- The rules file stays at `.github/copilot-instructions.md`. The relative link required by FR-001 breaks if the file moves in the branch being checked, rather than silently pointing to `main`.
