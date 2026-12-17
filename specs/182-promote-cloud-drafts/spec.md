# Feature Specification: Promote eligible cloud drafts for independent review

**Feature Branch**: `copilot/feature-automatically-mark-cloud-drafts-ready`

**Issue**: #182

**Created**: 2026-12-17

**Status**: Draft

**Input**: Remove the routine **Ready for review** click for verified cloud
SDD feature drafts while preserving human control over readiness and merge.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Start review without a click (Priority: P1)

As a maintainer, I want a completed cloud draft to leave draft automatically
when the current revision qualifies, even if the author finishes last.

**Why this priority**: Waiting for a manual handoff delays both reviews.

**Independent Test**: Finish an eligible draft with no reviews yet, then
repeat the completion event without pushing.

**Acceptance Scenarios**:

1. **Given** an approved, complete and converged revision, **When** the
   author finishes and all applicable draft checks pass in either order,
   **Then** the draft becomes ready without opt-in, a push or a manual prompt.
2. **Given** concurrent or repeated events, **When** another actor already
   marked the PR ready, **Then** no second transition or duplicate notice
   occurs and the current review starts are still checked.

---

### User Story 2 - Keep control of a draft (Priority: P1)

As a maintainer, I can hold a draft or return a ready PR to draft without
automation reversing my choice.

**Why this priority**: Passing checks do not override human intent.

**Independent Test**: Place a hold just before promotion, then separately
return a ready PR to draft and deliver old and new completion events.

**Acceptance Scenarios**:

1. **Given** a hold or human return to draft, **When** checks finish again,
   even after a push, **Then** status shows who can release the hold, with
   no promotion or reminder to bypass it.
2. **Given** an earlier eligible decision, **When** the head changes, the
   author resumes work, approval lapses or a question opens before promotion,
   **Then** the stale decision is discarded and the PR stays draft.

---

### User Story 3 - Recover when promotion is unavailable (Priority: P1)

As a contributor, I want to know why a PR stayed draft and what I or a
maintainer must do next.

**Why this priority**: A denied or uncertain change must not strand the PR
or cause repeated attempts.

**Independent Test**: Compare an unsupported fork, a denied change and a
lost response after a successful change.

**Acceptance Scenarios**:

1. **Given** a fork, unsupported branch or author, manual-only policy or
   denied write, **When** evaluated, **Then** the PR stays draft and the
   existing notice identifies the reason and authorized manual action.
2. **Given** missing or outdated evidence, **When** evaluated, **Then** the
   status identifies what to restore before selecting **Ready for review**.
3. **Given** an uncertain write, **When** GitHub confirms readiness,
   **Then** treat the transition as complete without retrying or asking
   someone to repeat it.

---

### User Story 4 - Verify the handoff (Priority: P1)

As a maintainer, I can see which reviews and checks actually started and
recover missing work without mistaking readiness for approval.

**Why this priority**: A ready PR can be missing a required review or check.

**Independent Test**: Mark a PR ready without a push, suppress each expected
start in turn and compare the status with a complete handoff.

**Acceptance Scenarios**:

1. **Given** a newly ready revision, **When** independent code review,
   spec review and full validation start, **Then** each shows its own
   evidence, not a claim of success based on readiness.
2. **Given** a suppressed start or only a request, skipped run or earlier
   draft result, **When** the start cannot be confirmed, **Then** the
   missing work, next actor and recovery action are visible. Later evidence
   updates that item without repeating the transition.

### Edge Cases

- A lost response followed by a human return to draft is a hold, not
  evidence that the original change failed.
- A push during the transition invalidates the old evidence. Report the
  actual state and re-evaluate the new head; never claim it was verified.
- A closed PR gets no transition or manual prompt. An inaccessible history
  cannot establish that a person has not intervened.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Automatically mark an eligible open, same-repository cloud
  SDD feature draft ready by default. Keep local, assessment and unrelated
  PR behavior unchanged. A branch name alone is not proof of eligibility.
  [NEEDS CLARIFICATION: Which cloud PR authors qualify?]
- **FR-002**: Document how maintainers verify supported authorship, the
  acting account's existing authority, repository policy and available
  review and validation routes before automatic use. Respect manual-only
  policy. Never expand permissions or require an opt-in.
- **FR-003**: Immediately before each attempt, verify the live PR, head,
  author, acting account, policy, holds and author inactivity. Require
  current human approval of the design, passed clarification and analysis,
  completed plan, implementation and tasks, convergence, no open questions
  and passing applicable pre-ready checks for that revision. Re-evaluate
  when outstanding evidence arrives. Do not require post-ready work.
- **FR-004**: Honor explicit holds and human returns to draft across pushes,
  reruns and delayed events until a person releases them.
  [NEEDS CLARIFICATION: How should maintainers place and release holds?]
- **FR-005**: Leave ineligible or unverified drafts intact. Use the existing
  revision status and manual notification to distinguish **held**, **waiting
  for evidence**, **manual action required** and **ready**. Show revision,
  reason, next actor and action, including prerequisites before an authorized
  person selects **Ready for review**. Where posting is denied, surface the
  same guidance in the available check result.
- **FR-006**: Duplicate or concurrent events MUST produce at most one
  transition and one notice for the same handoff. Do not repeat a denied
  write. After an uncertain result, reconcile live state and intervening
  activity with GitHub. Allow at most one retry only after confirming the
  unchanged draft, no intervening transition and fresh eligibility.
  Otherwise report the observed state or request manual verification.
- **FR-007**: For automatic and manual readiness, verify actual starts of
  Copilot code review, independent spec-conformance review and full
  validation separately against this PR, revision and readiness event,
  including without a new push. Requests, draft-only results and stale or
  skipped attempts do not prove a start. Distinguish starts from outcomes.
- **FR-008**: Show unconfirmed starts as pending, identify suppression or
  missing work and provide a supported recovery step for each. Update the
  status when evidence arrives.
  [NEEDS CLARIFICATION: When should a missing start require human intervention?]
- **FR-009**: Preserve independent review, finding enforcement, required
  checks, queue validation and human merge authority. Readiness MUST NOT
  approve, dismiss findings, enqueue, merge, enable auto-merge or deploy.
  Use existing GitHub capabilities without a new dispatch service.

### Key Entities *(include if feature involves data)*

- **Draft decision**: The PR and revision, author and acting account,
  applicable policy, human intent, completion evidence and resulting action.
- **Review handoff**: One departure from draft, its revision and the evidence
  and outstanding actions for each independent review and full validation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every eligible successful scenario reaches review with zero
  maintainer clicks, exactly one transition and at most one notice, even
  with overlapping events or a lost response.
- **SC-002**: No held, returned, stale, incomplete, denied or unsupported
  case is automatically promoted. In every fallback case a maintainer can
  identify the revision, reason and next step from the status or notice.
- **SC-003**: In every no-push scenario, all three downstream starts are
  individually accounted for. Suppressing any one yields a recovery action
  for that item and zero false reports of successful review or validation.
- **SC-004**: Local and assessment cases retain their existing behavior;
  no scenario grants authority or takes a merge decision for a person.

## Assumptions

- The existing current-revision status (#155) is the contributor-facing
  summary, not independent proof of eligibility.
- Repository policy determines applicable checks. This feature distinguishes
  draft evidence from full validation (#179) and leaves finding disposition
  to the review process (#175); neither related change is assumed deployed.
