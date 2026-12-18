# Feature Specification: Recheck tracked drafts when Copilot finishes

**Feature Branch**: `copilot/fix-draft-readiness-check`

**Issue**: #238

**Created**: 2026-12-18

**Status**: Draft

**Input**: [Bug #238](https://github.com/PerfectThymeTech/agentic-engineering/issues/238).
Restores FR-003 (re-evaluate when evidence arrives) and FR-005 (accurate
next action) of [the cloud readiness contract](../182-promote-cloud-drafts/spec.md#functional-requirements).
The defect is the stale wait, not the refusal to promote a change to gate scripts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tell the maintainer when to act (Priority: P1)

As a maintainer, I want to know when manual verification is needed instead
of waiting for an author who has already finished.

**Why this priority**: On #237, the automatic readiness check ended at
02:52:37 UTC. Copilot finished at 02:52:47. The same revision showed an
activity wait until a targeted manual check after 08:19 UTC.

**Independent Test**: First reproduce #237 offline. Advance time and deliver
unrelated completions, but withhold scheduled recovery. Do not manually invoke
a second evaluation to make the automatic case pass. Compare its outcome
with a separate manual recheck of the same evidence.

**Acceptance Scenarios**:

1. **Given** a tracked cloud draft with 11/11 tasks complete, convergence
   passed and green draft checks, **When** the last CI sweep sees an active
   author, **Then** show the activity wait and leave the PR in draft.
2. **Given** that draft changes trusted gate scripts, **When** the author
   finishes ten seconds later without a push, **Then** automatically recheck
   that PR. Both the original notice and PR status must identify the current
   revision, the maintainer and what to verify before marking it ready.
   Leave it in draft without starting full CI or review.

---

### User Story 2 - Advance an eligible draft only once (Priority: P1)

As an author, I want a qualifying draft to advance without an empty push,
but not if a person has intervened or new work has started.

**Why this priority**: A session ending is a reason to check, not permission
to promote.

**Independent Test**: Repeat the timeline with unchanged trusted sources and
all other requirements satisfied. Vary one condition at a time.

**Acceptance Scenarios**:

1. **Given** an eligible draft, **When** completion is reported twice and a
   recovery sweep overlaps, **Then** mark it ready once, reuse its notice
   and do not duplicate validation or independent review requests.
2. **Given** an earlier finish, **When** a new writer starts, the head
   changes, approval lapses, a hold intervenes or a required check ceases
   to pass, **Then** the old decision cannot advance the draft or overwrite
   newer guidance.

### Edge Cases

- A completed cloud run with author activity still visible is not proof
  of inactivity. Missing or conflicting history cannot authorize promotion.
- A session that outlasts the bound, a missed signal or a failed recheck
  leaves existing scheduled and targeted manual recovery available.
- Removing a temporary hold label does not release a human return to draft.
- A closed PR or one already advanced by a person gets no stale draft prompt.
  A lost write response is not evidence that the write failed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When an open, tracked, converged cloud draft is waiting for
  its final author session, arrange a bounded GitHub-native recheck of that
  PR after activity ends. Do not depend on another push, an unrelated
  completion, a scheduled scan, a person or unfinished implementation work.
- **FR-002**: Share the existing per-PR serialization and recovery. Bound
  the extra work per PR, head, draft round and session. Duplicate and delayed
  signals must not restart that budget or block other work while waiting.
  [NEEDS CLARIFICATION: How long should a still-active session receive
  targeted coverage before falling back to normal recovery?]
- **FR-003**: Before any promotion, verify the live draft, revision, session,
  author and writer authority, inactivity, policy, both holds, approval,
  completed gates and tasks, convergence, absence of open questions,
  trusted sources and mandatory checks for that head. Preserve all #182
  disqualifiers. Never use the finish signal itself as authorization.
- **FR-004**: Refresh the existing notice and PR status in place with the
  actual state, revision, reason, next actor and action. Distinguish waiting,
  held, manual verification and ready. If publication is denied, retain the
  existing check guidance rather than attempting a replacement notice.
- **FR-005**: Preserve #182's protections for denied, uncertain and disputed
  writes. Never repeat or reverse them automatically. Verify actual starts
  of full CI and both independent reviews separately; a request or green
  draft check does not prove a start. Do not bypass review or merge.

### Key Entities

- **Tracked draft**: The PR, current head and draft round associated with
  one verified tracking notice.
- **Author session**: The cloud work associated with that draft whose
  completion must be distinguished from any subsequent writer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the ten-second replay, both surfaces match the targeted
  manual outcome before any scheduled recovery, with zero pushes, human
  interventions, replacement notices or promotions of the changed-source PR.
- **SC-002**: The eligible control reaches ready exactly once with no
  duplicate CI or review requests, even with repeated or reordered signals.
- **SC-003**: All stale, held, unverified and uncertain cases produce zero
  unauthorized transitions, repeated writes or stale status updates.
- **SC-004**: When activity persists through the agreed bound, extra work
  stops, no unrelated PR is targeted and the next ordinary recovery can
  still reconcile the draft once the author finishes.

## Assumptions

- Replay uses offline fixtures and controlled time, not a live rollout or
  a guarantee of GitHub runner availability.
- This changes only the end-of-session handoff. No new service, permissions,
  continuation requests, broad event routing redesign (#205) or change to
  the schedule, manual-only policy or eligibility rules.
