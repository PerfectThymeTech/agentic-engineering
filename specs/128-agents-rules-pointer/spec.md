# Feature Specification: Pointer to the SDD agents' rules

**Feature Branch**: `copilot/sdd-developer-profile-pointer`

**Created**: 2026-12-12

**Issue**: #128

**Status**: Draft

**Input**: User description: "Issue #128: [Test] Post-merge check for #118: thin sdd-developer profile. People who follow an agent's work from GitHub Mobile can't easily find the rules the implementing agent follows, so they can't check why a session paused or what it will do next. Add one short pointer to the *SDD agents' rules* section of `.github/copilot-instructions.md`."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find the agents' rules from the docs on a phone (Priority: P1)

As a maintainer answering an agent's questions on a phone, I open the repository docs and follow one link to the *SDD agents' rules*, so I can check why a session paused or what the agent will do next.

**Why this priority**: It is the only story of this feature; without it the rules stay hard to find from GitHub Mobile.

**Independent Test**: Open the chosen document on GitHub (web or Mobile), follow the new link, and land on the *SDD agents' rules* heading of `.github/copilot-instructions.md`.

**Acceptance Scenarios**:

1. **Given** the chosen document, **When** a maintainer reads it, **Then** they find one or two sentences that point to the *SDD agents' rules* with exactly one relative link.
2. **Given** the new link, **When** a maintainer follows it, **Then** it opens `.github/copilot-instructions.md` at the *SDD agents' rules* section.

### Edge Cases

- The section heading is renamed later: the link's anchor no longer resolves; the repository's link checks (if any) should catch it, and the pointer text still names the file.
- The rules section is replaced as a unit by template upgrades (between its `sdd-agents:start` and `sdd-agents:end` markers): the heading the link targets is part of that unit and keeps its name.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The documentation MUST contain one pointer, of one or two sentences, to the *SDD agents' rules* section of `.github/copilot-instructions.md`, placed in [NEEDS CLARIFICATION: `README.md` or `docs/devices.md`?].
- **FR-002**: The pointer MUST contain exactly one relative link, and the link MUST resolve to the *SDD agents' rules* section of `.github/copilot-instructions.md`.
- **FR-003**: The change MUST NOT modify any other content, including the rules themselves.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer on GitHub Mobile reaches the *SDD agents' rules* from the chosen document in one tap.
- **SC-002**: The diff outside `specs/128-agents-rules-pointer/` touches one documentation file and adds at most two sentences.

## Assumptions

- The issue is a throwaway post-merge check for #118; it will be closed without merging.
- The *SDD agents' rules* heading in `.github/copilot-instructions.md` stays as merged in #118.
- Docs only: no scripts, workflows, or rules change.
