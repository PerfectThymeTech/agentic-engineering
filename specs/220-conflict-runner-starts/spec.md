# Feature Specification: Evaluate redundant conflict scan starts

**Feature Branch**: `copilot/reduce-redundant-sdd-scans`

**Issue**: #220

**Created**: 2026-12-18

**Status**: Investigation concluded — no demonstrated saving

**Input**: [#220](https://github.com/PerfectThymeTech/agentic-engineering/issues/220)
asks whether a pending conflict scan can be replaced without losing a notice.
The [recorded comparison](research.md) found no avoidable start. Stop before implementation.

## Clarifications

### Session 2026-12-18

- Q: Do the two supplied traces complete the evidence set (P220a Q1, FR-001 / SC-001)? → A: Yes. [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/236#issuecomment-7826263906). Conclude with the negative result; no additional traces or implementation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Decide whether a change is justified (Priority: P1)

Maintainers want to see exactly which job would not start and why its work
is redundant. This decision comes first because fewer reads need not mean
fewer runners.

**Independent Test**: Compare the original, delivered and proposed schedules
on each recorded workload with identical modeled availability.

**Acceptance Scenarios**:

1. **Given** a tie or only synthetic savings, **when** costs are compared,
   **then** record the negative result and leave scheduling unchanged.
2. **Given** a claimed saving, **when** all supporting jobs are counted,
   **then** identify the avoided baseline start and the surviving scan that
   covers it, or reject the claim.

### User Story 2 - Keep every distinct notification (Priority: P1)

Maintainers need the right people notified even when a conflict prevents
normal checks from running. A lost notification disqualifies a cheaper schedule.

**Independent Test**: Replay interleaved branches, changing heads and repeated
full recovery; compare notices by pull request and current head, and freshness
reminders by pull request and relevant change.

**Acceptance Scenarios**:

1. **Given** distinct branches, **when** pushes overlap, **then** retain each
   exact head or base match, even for case variants or shared revisions.
2. **Given** incomplete discovery, **when** a maintainer retries a full scan,
   **then** recover outstanding notices and reminders without repeating prior ones.

### Edge Cases

Changing default roles, inconsistent refs, failed lookups and queue overflow
cannot prove two signals interchangeable. Report incomplete coverage, not a
clean result. Never cancel a writer already publishing.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Use only the two supplied traces as recorded evidence. Separate
  `main`, `copilot/*`, independent branches and burst regressions. Compare
  the original baseline and #202 with the proposed policy.
- **FR-002**: Report workflows created, starts including lookups, cancellations,
  skips, reads, runner time, notices and delays separately. Distinguish
  modeled results from observations and unknowns from zero.
- **FR-003**: Keep replacement off. Only pending work demonstrably covered
  by a newer signal for the same exact branch and role could qualify.
  Preserve full default and manual reconciliation, independent freshness,
  current-state checks before publication and actionable recovery.
- **FR-004**: Document rollback and a bounded observation proposal. Require
  separate authorization for observation and explicit maintainer approval,
  measured benefit and preserved coverage for activation. Neither is authorized here.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Identify at least one net avoided baseline start on a recorded
  eligible workload before changing workflows. Otherwise publish the comparison
  and stop with zero operational changes.
- **SC-002**: Require zero missed, duplicate, stale or ineligible notices or
  reminders and zero active-writer cancellations. A gap awaiting recovery
  is not evidence of safe replacement.

## Assumptions

- #202 shipped in #211. Its targeted discovery is not a scheduling saving.
  General refresh work stays with #206. Required checks, merge policy and
  scannable refs stay unchanged.
- Only existing GitHub Actions and Copilot resources are in scope. No new
  services, credentials, permissions or paid infrastructure.
