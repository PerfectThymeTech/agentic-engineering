# Feature Specification: Reliable Copilot continuation

**Feature Branch**: `marvinbuss-reliable-copilot-continuation`

**Issue**: #164

**Created**: 2026-12-15

**Status**: Draft

**Input**: Restore the [automatic continuation contract](../../docs/setup.md#automatic-continuation)
when the last activity checks precede the end of a paused session. Today the
checks correctly defer, but the next opportunity can be hours away.

## Clarifications

### Session 2026-12-15

- Q: How long should automatic continuation keep checking a recorded pause for the current Copilot session to finish? → A: Five minutes per handoff, stopping early on completion or loss of eligibility.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Resume a paused session without a reminder (Priority: P1)

As a maintainer who enabled automatic continuation, I want an approved
feature to keep moving after the agent records a pause and finishes, even
if no one touches the pull request again.

**Why this priority**: A missed handoff can leave approved work idle overnight.

**Independent Test**: Replay both timelines below with no later activity,
scheduled check or session completion notification. Use simulated time and
capture requests instead of posting comments.

**Acceptance Scenarios**:

1. **Given** a paused implementation with tasks remaining and two automatic
   sessions used, **When** checks see an active session 146 and 117 seconds
   before it finishes and a custom project check later fails, **Then** issue
   request three once, after completion and before that project result.
2. **Given** the same conditions with seven sessions used, **When** checks
   run 36 and 20 seconds before completion and a custom project check passes
   much later, **Then** issue request eight once and never a ninth under
   that approval.
3. **Given** a paused convergence pass with outstanding agent work, **When**
   the session ends on a newer revision than it started on, **Then** use
   the verified paused revision, not the session's starting revision or title.

---

### User Story 2 - Respect a change of control (Priority: P1)

As a maintainer I want a delayed check to respect decisions made during the
wait and never start competing work or block review.

**Why this priority**: A stale request can spend credits or bypass a person.

**Independent Test**: Change each eligibility condition during a simulated
pause and observe requests, notices and review availability.

**Acceptance Scenarios**:

1. **Given** a pending recheck, **When** a trusted person requests a resume,
   a relay appears, or a new session starts, **Then** the old handoff issues
   no further request, even before a requested session becomes visible.
2. **Given** a pending recheck, **When** the branch, revision, approval,
   opt-in, outstanding work or human input state changes, **Then** no stale
   decision authorizes a request.
3. **Given** a session still running, **When** review triage needs the pull
   request, **Then** it can proceed without waiting for the session to finish
   and takes priority over continuation.
4. **Given** a timeout or unavailable evidence, **When** the check cannot
   confirm a safe handoff, **Then** it explains the deferral without posting
   a continuation or consuming an allowance. Normal checks remain available.

### Edge Cases

- A normal progress update is not a recorded pause. Neither repeated updates
  nor repeated observations of the same pause should multiply waiting costs.
- A second, older session still working on the branch prevents continuation.
  A session ended by the platform time limit retains its existing treatment.
- A missing or ambiguous ledger, unverified sender, or unavailable session
  history is not proof that a request is safe. Untrusted comments do not
  count as a maintainer's decision.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When an activity check finds an otherwise eligible, explicitly
  paused session still active, the framework MUST arrange a bounded follow-up
  for that pull request without depending on another push, a project check,
  a completion notification or the next scheduled sweep.
- **FR-002**: Follow-up MUST be limited to opted-in, open, same-repository
  `copilot/*` pull requests with a single approved SDD feature awaiting the
  agent, unfinished implementation or convergence work, no open questions,
  and no pending human decision. Ordinary progress MUST NOT start waits.
- **FR-003**: Before requesting continuation the framework MUST recheck the
  live pull request, repository, branch, revision, ledger, approval, controls,
  trusted sender, review state and branch sessions. A superseded handoff,
  completed work, any active session, or uncertain eligibility MUST NOT
  authorize a request.
- **FR-004**: Concurrent and repeated checks MUST yield at most one automatic
  request per completed session. A visible trusted manual resume or an
  existing relay for that handoff MUST suppress a duplicate.
- **FR-005**: Preserve eight automatic sessions per approval, progress in
  tasks or convergence passes between relays, the 20-minute no-start stop,
  existing stop notices and manual recovery. Waiting MUST NOT count as a
  relay, reset the allowance or change review, readiness or merge policies.
- **FR-006**: Wait at most five minutes per handoff, stopping early on
  completion or loss of eligibility. Waiting MUST leave review triage free
  to proceed, defer to queued or active triage and never renew itself.
- **FR-007**: Maintainers MUST be able to identify a timeout or failed
  verification, understand how to upgrade and recover manually, and retain
  the existing activity and scheduled recovery paths.

### Key Entities

- **Handoff**: One recorded pause on a particular pull request, branch,
  revision and approval while its cloud session finishes.
- **Continuation request**: A trusted request to resume work following a
  session. Only automatic requests consume the approval's allowance.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Both timelines produce exactly one request within one minute
  of observable completion under simulated normal service, with none before
  completion and no maintainer intervention.
- **SC-002**: Duplicate observations, manual resumes, stale decisions,
  ineligible states and unavailable verification produce zero extra requests.
- **SC-003**: Ordinary pushes start zero waits. Repeated observations of a
  handoff share one wait of at most five minutes; a review can start during
  that wait.
- **SC-004**: In a timeout exercise, a maintainer can determine why no
  request was sent and find the manual recovery step without inspecting code.

## Assumptions

- At least one normal check sees the pause. Hosting delays and outages can
  delay execution; the timing target excludes externally imposed queue time.
- Existing non-paused recovery, including time-limit cancellations, remains
  available. No new AI service, live test comments, adopter changes, release
  or deployment are part of this fix.
