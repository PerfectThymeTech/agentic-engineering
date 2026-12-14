# Feature Specification: Note when the models were last verified

**Feature Branch**: `copilot/add-live-check-notes-gpt-6-3-astra`

**Created**: 2026-12-14

**Issue**: #145

**Status**: Draft

**Input**: User description: "Issue #145: Throwaway: live check of GPT-6.3 Astra for #143. Desired outcome: a one-sentence note in `docs/setup.md` under "Models per agent" that says when the models were last verified. Acceptance criterion: `docs/setup.md` says when the models were last verified. Live check only; expected to stop at the first clarify gate; nothing here is merged."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See when the models were last verified (Priority: P1)

As a maintainer, I read the "Models per agent" section of the setup guide and see, in one sentence, when the models listed there were last verified, so I know whether the model IDs are likely to still be current.

**Why this priority**: It is the only outcome the issue asks for.

**Independent Test**: Open the setup guide's "Models per agent" section and find exactly one sentence that names the date the models were last verified.

**Acceptance Scenarios**:

1. **Given** the setup guide, **When** a maintainer reads the "Models per agent" section, **Then** one sentence states the date the models were last verified.
2. **Given** the setup guide, **When** a maintainer reads that section, **Then** no other sentence in the section gives a different "last verified" date for the same models.

### Edge Cases

- The section already says the IDs were "verified on 2026-12-07" with the model inventory command. The note must not leave two conflicting verification dates in the section ([NEEDS CLARIFICATION: Q1]).
- The models change again later (for example the developer model move in #143): the note then names an outdated date until someone verifies again. Keeping it current is outside this feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The "Models per agent" section of the setup guide MUST contain exactly one sentence that says when the models were last verified. [NEEDS CLARIFICATION: Q1 — the section already contains "verified on 2026-12-07 with `gh aw models`". Should the note (A) replace that date in the existing sentence, (B) be a new, separate sentence and the old date removed, or (C) is the existing sentence already enough, so the docs don't change?]
- **FR-002**: The note MUST name the verification date as a full ISO date (`YYYY-MM-DD`). [NEEDS CLARIFICATION: Q2 — which date counts as "last verified": (A) the date of this live check, 2026-12-14, on which the developer model ran a session, (B) the date a maintainer next lists the account's models with the model inventory command, or (C) keep 2026-12-07?]
- **FR-003**: The change MUST be limited to that one sentence in the "Models per agent" section; the model table and the other sections stay unchanged.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer finds the "last verified" date in the "Models per agent" section in under 30 seconds.
- **SC-002**: The section names exactly one "last verified" date (zero conflicting dates).
- **SC-003**: The change touches one sentence of the setup guide and nothing else in it.

## Assumptions

- The audience is the repository's maintainers who read the setup guide.
- This is a throwaway live check for #143: it is expected to stop at the first clarify gate, and nothing from it is merged.
- Updating the model table itself (for example the `sdd-developer` row for #143) is out of scope; #143 owns that change.
