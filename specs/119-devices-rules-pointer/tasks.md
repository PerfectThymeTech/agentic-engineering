# Tasks: Point to the agents' rules in the devices guide

**Input**: Design documents from `specs/119-devices-rules-pointer/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/device-guide-link.md`, and `quickstart.md`

## Phase 1: Setup

No project initialization is needed for this documentation-only feature.

## Phase 2: Foundational

No shared code, infrastructure, or data-model implementation is required.

## Phase 3: User Story 1 - Find the agents' rules from any device (Priority: P1)

**Goal**: Add one introductory pointer to the clarified rules destination.

**Independent Test**: The quickstart validation in `specs/119-devices-rules-pointer/quickstart.md` passes, confirming exactly one relative link to the existing rules heading.

### Tests

- [ ] T001 [US1] Run the acceptance check in `specs/119-devices-rules-pointer/quickstart.md` before implementation and confirm it fails because the guide does not yet contain the approved link.

### Implementation

- [ ] T002 [US1] Add one sentence at the end of the introduction in `docs/devices.md` linking to `../.github/copilot-instructions.md#sdd-agents-rules`, then run the acceptance check in `specs/119-devices-rules-pointer/quickstart.md` and confirm no other implementation file changed.

## Dependencies & Execution Order

1. T001 establishes the failing acceptance check.
2. T002 depends on T001 and makes the check pass.

There is one user story, and its two tasks are sequential. No parallel task execution is available.

## Implementation Strategy

Deliver User Story 1 as the MVP. After explicit human implementation approval, run T001 first, then implement T002 and validate independently using `quickstart.md`. Do not modify the destination rules or other implementation files.
