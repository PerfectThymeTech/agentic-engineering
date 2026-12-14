# Feature Specification: Review evidence and decisions

**Feature Branch**: `marvinbuss-review-evidence-and-decisions`

**Issue**: #154

**Created**: 2026-12-14

**Status**: Draft

**Input**: Give maintainers one place to see what was tested, decide specific
escalations, and follow a blocked fix back to the original branch.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See what was tested (Priority: P1)

As a maintainer, I can distinguish results from a workspace containing
restored base files from checks on the pull request and on proposed fixes.

**Why this priority**: An unexplained local failure is not proof of a broken
branch. A successful earlier run is not proof that a patch works.

**Independent Test**: Replay [round 9 of #144](https://github.com/PerfectThymeTech/agentic-engineering/pull/144#issuecomment-7710654017)
with the starting revision and the subsequent ledger change.

**Acceptance Scenarios**:

1. **Given** 11 local failures with base files restored, **when** the summary
   shows checks associated with `325b631`, **then** it separately links the
   successful [Harness checks](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49367256211/job/151930204269)
   and [Project checks](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49367256211/job/151930204296)
   and failing [SDD gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49367256480/job/151930204328),
   states the workspace difference and does not explain away uninvestigated failures.
2. **Given** a successful check on a merge revision or a previous head,
   **when** a patch is proposed or pushed, **then** the summary names the
   covered revision and leaves the new patch unverified until evidence covers it.
3. **Given** missing tools, denied commands, incomplete check records or a
   pending rerun, **when** results are reported, **then** the limitation is
   visible instead of a pass or a claimed test failure.

### User Story 2 - Decide selected escalations on mobile (Priority: P1)

As a maintainer, I can read outstanding escalations in one summary, open the
original discussions, and reply once for specific items without deciding others.

**Why this priority**: A grouped response must preserve the precision and
accountability of individual replies.

**Independent Test**: Start with three escalations across two review rounds,
choose two, then inspect the summary and all three threads.

**Acceptance Scenarios**:

1. **Given** an older escalation and two new ones, **when** triage refreshes,
   **then** each appears once with its original ID, thread link, recommendation,
   evidence, decision status and next actor, readable without a wide table.
2. **Given** a valid selection of two, **when** a permitted person decides,
   **then** each selected thread records the real author, source response and
   disposition; the third waits. Refreshes preserve IDs and retire completed items.
3. **Given** a copied summary, changed item, edited response, unknown or
   duplicate ID, replay, or blocked author, **when** the response is evaluated,
   **then** it cannot authorize action on that basis.
4. **Given** an inline decision or question and a grouped response, **when**
   triage considers both, **then** the newest eligible instruction governs
   per thread, questions never grant consent, and the round limit still
   prevents autonomous decisions, not explicit human instructions.

### User Story 3 - Finish a blocked decision on the original branch (Priority: P1)

As a contributor, I know which approved fix needs a different environment,
why it stopped and what evidence to bring back.

**Why this priority**: A decision to apply a fix does not mean it landed.

**Independent Test**: Repeat a round with an explicit apply decision and a
check that cannot run, then supply verifiable evidence on the original branch.

**Acceptance Scenarios**:

1. **Given** an unavailable prerequisite or a change triage cannot push,
   **when** a decision cannot be completed, **then** a single handoff names
   the branch and revision, thread, decision, blocker, proposed action,
   responsible actor and verification needed. Rechecking does not duplicate it.
2. **Given** a pending handoff, **when** someone resolves the conversation
   without proof, **then** it is not reported as a verified fix. An unrelated
   push or old green result is not proof either.

### Edge Cases

- A check can be associated with a head while testing a merge. An unknown
  checkout must remain unknown. Reruns, cancellations and skipped checks are
  not interchangeable with either a passing test or a failing test.
- A thread can change while a response is awaiting action. Missing history,
  permission data or conflicting order cannot be treated as consent.
- A partial publication may leave only a subset of thread acknowledgments.
  Reprocessing must not repeat a completed action or imply the rest succeeded.
- A resolved but undecided escalation remains visible under current rules.
  No outstanding items means no actionable IDs remain in the current index.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Preserve trusted file restoration. Report local results,
  including the affected workspace, command, outcome and limitations, apart
  from named remote checks. Do not infer a cause from disagreement alone.
- **FR-002**: Link each available check to its source and short revision,
  distinguishing its associated head from the actual tested head, merge,
  pre-fix revision or unknown checkout. Show current success, failure,
  pending, stale, missing prerequisites and unavailable evidence distinctly.
  Never promote a prior result to an untested change.
- **FR-003**: Refresh a single mobile-friendly triage-summary index across
  rounds, not the PR description. Show each outstanding item with a stable,
  non-reused PR-local ID, original thread link, recommendation, evidence or
  limitation, decision and next actor. Keep completed history auditable.
- **FR-004**: Accept only explicit, individually named entries from a human
  with current write access who is not blocked. Reject stale, changed,
  ambiguous, unauthorized, blanket and replayed decisions. Never trust a
  pasted bot message as authority. [NEEDS CLARIFICATION: How should the
  response identify the exact reviewed snapshot and handle a mixed selection?]
- **FR-005**: Record each accepted association on the original thread as
  triage, linking the person's response, not speaking as that person.
  [NEEDS CLARIFICATION: Which grouped dispositions are allowed and what
  reason or evidence must accompany resolution without a new fix?]
- **FR-006**: Preserve inline apply, rejection with reason, instructions and
  explanation requests, the newest eligible decision per thread, and
  existing resolved-thread rules. A resolved reject needs no further action;
  other outstanding decisions still require a response. A question alone
  neither decides nor spends a round. At three rounds only autonomous
  decisions stop. Human intent and approval gates remain unchanged.
- **FR-007**: If a decided fix requires another environment, provide one
  actionable handoff per thread, decision and revision for the original
  branch. Include the details in story 3. No additional permissions, runner
  starts, automatic deferral, or resolution without evidence.
  [NEEDS CLARIFICATION: Where should the handoff live and what explicitly
  resumes verification?]
- **FR-008**: Fail closed when evidence of permission, provenance, freshness
  or ordering is incomplete. Make actionable rejection or uncertainty visible
  to the maintainer without repeating side effects on a retry.

### Key Entities

- **Evidence**: A named observation, its source, covered revision, result and limits.
- **Escalation**: One original thread, its stable ID and current decision context.
- **Decision**: An eligible person's explicit instruction, its source and selected items.
- **Handoff**: The outstanding verification work for one decision, thread and revision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the round-nine example a maintainer can identify the 11
  local failures, all three distinct remote results and the unverified
  subsequent change without opening run logs.
- **SC-002**: With three outstanding escalations, one response can select
  two; exactly two threads link back to it and the third stays undecided.
  Each remaining item can be read without horizontal table scrolling.
- **SC-003**: Across the invalid and replay scenarios, zero unauthorized or
  repeated fixes, resolutions or inferred approvals occur.
- **SC-004**: Repeating a blocked decision three times yields one actionable
  handoff, zero runner launches and no unsupported resolution.

## Assumptions

- The existing review workflow supplies the pull request, original branch,
  discussions, trusted triage replies and access decisions. Check details
  may be incomplete; authoritative evidence is scoped to what was tested.
- The work is confined to review triage. It does not change merge policy,
  PR body rendering, project planning, intake, deployment or adopter settings.
