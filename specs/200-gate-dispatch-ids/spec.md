# Feature Specification: Identify the SDD gates run started by review triage

**Feature Branch**: `copilot/capture-native-workflow-dispatch-ids`

**Issue**: #200

**Created**: 2026-12-17

**Status**: Draft

**Input**: Use GitHub's dispatch receipt instead of guessing which recent run belongs to triage.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Follow the right attempt (Priority: P1)

As a maintainer, I want to open the SDD gates attempt that triage started
when it locked my pull request, even if someone started a manual run too.

**Why this priority**: Following the wrong run can make a stale green check look current.

**Independent Test**: Replay two same-second dispatches on the same branch,
revision and PR, with the manual run listed first and then last.

**Acceptance Scenarios**:

1. **Given** triage receives run 41 and a manual dispatch receives run 42,
   **When** both match the branch and time, **Then** triage links and waits
   for 41 only, without searching recent runs.
2. **Given** a previous green check and a receipt for a queued run, **When**
   a maintainer reads the summary, **Then** it identifies the dispatch
   without claiming the check passed or the old result was withdrawn.
3. **Given** a verified attempt, **When** it finishes, **Then** triage
   does not mistake cancellation, unrelated failure or an interrupted wait
   for proof that the gate reported the triage lock.

---

### User Story 2 - Recover without starting a second run (Priority: P1)

As a maintainer, I need to know what remains unverified and what to check
before taking another action.

**Why this priority**: A second dispatch can cancel an active check for the same PR.

**Independent Test**: Replay an accepted dispatch whose reply was lost,
with a similar recent run visible and a green check still displayed.

**Acceptance Scenarios**:

1. **Given** an empty legacy reply, missing ID or transport failure, **When**
   the run cannot be proved, **Then** triage reports uncertainty and a concrete
   recovery action, without guessing an ID or repeating the dispatch.
2. **Given** a receipt, **When** its link or run details contradict the target,
   **Then** triage rejects the attribution and does not direct the maintainer
   to an untrusted link.
3. **Given** the PR advances or another attempt replaces the original,
   **When** triage reports the outcome, **Then** it never applies the old
   result to the new head or substitutes the later attempt.

### Edge Cases

- Duplicate observations of one receipt are not additional dispatches.
  Conflicting IDs, malformed values and links to a different repository
  are not proof of identity.
- A run can be known while its details are temporarily unavailable. A
  generic failure alone does not prove the lock took effect.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When starting SDD gates for the triage lock, triage MUST request
  run details through a supported GitHub dispatch version and use the returned
  ID and link. Normal identification MUST NOT wait or search run lists.
- **FR-002**: Before relying on a run, triage MUST check its identity against
  the intended repository, SDD gates workflow, dispatch event, PR, branch,
  target revision and attempt using available evidence. It MUST reject
  contradictions and recheck that the PR head is current before attributing a result.
- **FR-003**: The operator summary MUST link the verified run and identify
  the attempt when available, or state what is unresolved. It MUST distinguish
  dispatch from completion and never infer a gate result or withdrawal of an
  earlier check from a receipt.
- **FR-004**: Triage MUST NOT redispatch on uncertainty or select a run by
  timing, branch or recency. Any reconciliation MUST be bounded. Unresolved
  cases MUST explain the reason and how to inspect the current PR checks and
  active runs before intervening.
- **FR-005**: Triage MUST retain the existing completion wait for the verified
  lock run. It MUST preserve lock cleanup, independent reviews, human gates,
  PR check and rerun eligibility, branch protections and merge queue behavior.
- **FR-006**: The change MUST use only native GitHub Actions and existing
  credentials and permissions. If #185 is present, preserve both default-off
  behavior and opt-in handling, including when the sweep owns check refreshes.

### Key Entities

- **Dispatch receipt**: GitHub's response identifying the run created for
  one request, not the conclusion of that run.
- **Gate attempt**: One execution of a run for an intended PR revision.
  A rerun can share the run ID without sharing the attempt or result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In every deterministic same-second replay, the maintainer
  reaches the correct run in one click; triage follows zero unrelated attempts.
- **SC-002**: Compare request counts and elapsed time from dispatch to ID
  discovery under identical simulated conditions. With immediate visibility,
  replace at least one list request and five seconds of delay with zero extra
  discovery requests and zero added delay. Report validation and completion
  costs separately.
- **SC-003**: Across all uncertainty and mismatch fixtures, there are zero
  blind retries, false gate claims or stale attributions. Every unresolved
  case gives a next action.
- **SC-004**: Offline comparisons show unchanged gate and triage decisions
  for verified runs, including protected PR checks and queue checks, with
  both settings of #185 where applicable.

## Assumptions

- Scope is review triage dispatching SDD gates. Other workflows, removing
  completion waits and changing review policy are out of scope. #185 is
  not a prerequisite.
- Verify with deterministic fixtures only, without live reruns or settings
  changes. Regenerate any changed workflow lock from its source with the
  repository's pinned compiler.
