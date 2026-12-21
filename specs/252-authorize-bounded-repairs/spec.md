# Feature Specification: Authorize bounded CI repairs

**Feature Branch**: `marvinbuss-repair-authorization-gates`

**Issue**: #252

**Created**: 2026-12-21

**Status**: Draft

**Input**: [Separate permission to repair from completion and merge](https://github.com/PerfectThymeTech/agentic-engineering/issues/252).
On [#237](https://github.com/PerfectThymeTech/agentic-engineering/pull/237),
[pass 4](https://github.com/PerfectThymeTech/agentic-engineering/blob/9e58383e2753f7a6fa630483892aa7775adf1209/specs/173-lightweight-sdd/gates.md)
stopped for review decisions. The last question was already answered.
A [later check](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50694560971)
exposed two separate defects. The maintainer needs a way to permit just
those corrections without declaring the review settled.

## Clarifications

### Session 2026-12-21

Direct live reply from @marvinbuss at 2026-12-21 01:37:10 +01:00:
`P7ea67936 Q1: A, Q2: A, Q3: A`. This record covers only the [first
presentation](questions.md#frozen-clarification-round-1) at commit
`1e3c3fdd076b9c2241b096d6a258c606e7e582b2` for specification revision
`641af4af934de4276d8068f94a84a2f430640171`, not implementation approval.

- Q1 (FR-002, FR-003): What counts as authorization? A: Require a reply
  naming the current question and selected defects.
- Q2 (FR-008, SC-001): What must appear together? A: Use separate Next
  and Blockers rows, with evidence links in details.
- Q3 (FR-004, FR-006, SC-003): Can an interrupted writer resume? A: Only
  the same verified sole writer may resume an unused grant on unchanged
  inputs and scope, with no uncertain or partial publication.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Decide what may be repaired (Priority: P1)

As a maintainer, I want an answerable question on the pull request (PR)
that names the defects, explains what remains blocked and lets me say no.

**Why this priority**: Waiting for a check that needs the correction first
leaves a maintainer with no usable next step.

**Independent Test**: Replay a blocked fourth pass offline with all tasks
checked, approval intact, an answered analysis question and no open
convergence question. Introduce two reproducible failures.

**Acceptance Scenarios**:

1. **Given** that replay, **When** the failures are confirmed, **Then**
   `repair-required` offers a current decision for the named pair, not a
   link to the answered question. Neither defect may be edited yet.
2. **Given** an explicit decision for only the first defect, **When** its
   prerequisites hold, **Then** only that correction may proceed. The
   second and the review blocker remain visible and unresolved.
3. **Given** a refusal, silence, a generic continuation or conflicting
   replies, **When** the PR is revisited, **Then** no work starts and the
   status distinguishes refusal, waiting and disputed authority.

---

### User Story 2 - Repair only the named failures (Priority: P1)

As the sole implementing agent, I need to verify what I may change before
editing and again before publishing.

**Why this priority**: A second writer or a change in scope can invalidate
even an explicit instruction.

**Independent Test**: Authorize a test correction and a generated-file
correction together. Repeat with a competing writer, changed scope and an
interruption before or after publication.

**Acceptance Scenarios**:

1. **Given** both corrections are authorized, **When** the writer shows
   each failure and then verifies its fix, **Then** only those fixes,
   their regressions, required regenerated outputs and normal SDD records
   can be published. A test that accepts reversed ordering must still fail.
2. **Given** ownership becomes uncertain or the head changes unexpectedly,
   **When** the writer rechecks, **Then** it stops before further changes
   or publication and names what must be verified again.
3. **Given** a repeated decision or interrupted publication, **When**
   work resumes, **Then** the writer reconciles what actually landed;
   partial or uncertain publication prevents reuse of the grant. An
   interruption before publication permits only the revalidated resume
   defined in FR-006.

---

### User Story 3 - Distinguish repair evidence from completion (Priority: P1)

As a reviewer, I want to see the authorization, the actual change and
outstanding evidence without treating a successful repair as approval to ship.

**Why this priority**: A passing regression says nothing about a disputed
review decision or the rest of the final change.

**Independent Test**: Supply a passing repair test, stale green checks and
disagreeing review histories, then restore each missing prerequisite.

**Acceptance Scenarios**:

1. **Given** unrelated review history disagrees, **When** an independently
   authorized repair passes, **Then** history remains disputed. If that
   same history is needed to establish authority or ownership, even repair
   is blocked.
2. **Given** prior completion evidence, **When** a repair is required or
   the tested inputs change, **Then** neither the previous conclusion nor
   a resolved thread permits completion, readiness or merge.
3. **Given** fresh full reassessment and all required checks, **When**
   independent reviews, decisions and applicable queue checks are also
   satisfied, **Then** only a human may decide to merge.

### Edge Cases

- A superseding attempt passes, the tested base moves without a head change,
  or a failure is attributable only to infrastructure. Recheck the premise;
  do not authorize an unnecessary change.
- An unrelated open decision must survive publication of the repair question.
  A decision affecting the same outcome cannot be bypassed as unrelated.
- The authorized pair needs a third change, or regeneration changes unrelated
  outputs. Stop, explain the difference and request the applicable decision.
- A fifth unsuccessful pass, exhausted recovery allowance or time limit still
  stops work. A repair reply is not a request for another set of passes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: For an approved SDD feature stopped during convergence, the
  process MUST distinguish a confirmed, in-scope CI defect from missing
  evidence, an unresolved review and a transient failure. Require the exact
  current tested inputs, latest applicable run, attempt, failed job, expected
  outcome and an independent failing reproduction. Missing facts call for
  investigation, not permission to change code.
- **FR-002**: Record `repair-required` durably as an outstanding obligation,
  never a grant. Where human direction is needed, present a convergence
  question with a unique reference, PR, exact head and tested revision,
  approved scope, defect IDs, supporting evidence, permitted changes,
  acceptance checks, remaining blockers and instructions to authorize named
  repairs or decline. Reuse an unchanged question; replace stale questions
  without losing previous answers or overwriting other open decisions.
- **FR-003**: Accept only explicit, attributable direction from a currently
  authorized human maintainer on that PR for those defects and revision.
  Verify the original decision, actor, authority, timing and any supersession.
  Reject ambiguous, stale, missing, edited without reconfirmation, withdrawn,
  quoted or automated instructions. A previous approval, label, assignment,
  thread resolution or `continue` alone grants nothing. Require a reply
  naming the current question and selected defects. Even a precise
  instruction predating the question requires confirmation.
- **FR-004**: Before writing, on resume and before publication, verify the
  original approval, unchanged approved intent and intervening edits, current
  defect evidence, decision and exclusive ownership by one implementing
  writer. Competing or pending work, uncertain attribution, an unexpected
  revision or an applicable human stop MUST block further work. Reopen the
  existing affected gates for design drift; never infer approval from lack
  of activity. Preserve every unrelated blocker, even during a valid repair.
- **FR-005**: Limit work to the authorized outcomes, necessary regressions,
  consistent outputs from the supported generation process and required
  records. Preserve task identity, wording, check strength and all limits.
  Show matching failure then success per defect and verify the complete
  change against the decision. Do not publish unverified changes or include
  incidental fixes. Record safe links to evidence, not private logs.
- **FR-006**: Keep prior decisions, pass counts, spending limits, ownership,
  evidence and results traceable across sessions. Consume each authorization
  only for its named work. Reconcile partial or uncertain results before any
  retry. Do not replay a decision on a new head or silently transfer it to
  another writer. Resume after interruption without a new reply only on
  proof of the same sole writer, unused authorization, unchanged inputs
  and scope, and no partial or uncertain publication. Otherwise stop;
  reconcile the outcome before seeking fresh direction for remaining work.
- **FR-007**: Invalidate prior completion proof as soon as a confirmed repair
  is outstanding, before edits. Following repair, require fresh checks of
  changed and dependent outcomes and a full final reassessment on the actual
  final inputs. All tasks, applicable mandatory checks and convergence remain
  required for completion. Apply normal readiness rules, independent Copilot
  and spec reviews, resolution of outstanding findings, required checks on
  their proper targets, applicable queue validation and human merge authority
  separately. No repair action may mark ready, enqueue or merge.
- **FR-008**: The existing PR status and process guidance MUST distinguish
  decision needed, authorized scope, paused or refused work, verified repairs
  and verification still due. Show the actor, permitted action and revision
  in **Next** and remaining obstacles to completion or merge in a separate
  **Blockers** row. Put decision and evidence links and reasons for stopping
  in details. Never report missing or inconsistent history as agreement,
  including when counts match. Keep unaffected PRs on their existing process.

### Key Entities

- **Repair obligation**: A defect tied to an approved outcome, tested inputs,
  reproduction and the checks that would demonstrate correction.
- **Repair decision**: A human's bounded grant or refusal, linked to the
  question, selected obligations, source, revision and verified writer.
- **Repair evidence**: What failed, what changed and what passed for each
  selected obligation, separate from the full feature's completion evidence.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the offline fourth-pass replay, one current question replaces
  the unexplained wait. A maintainer can identify the revision, allowed
  action and remaining blockers from the PR status alone.
- **SC-002**: Authorizing zero, one or both example repairs yields exactly
  that set of verified corrections and zero unrelated changes. Each
  published correction has matching before-and-after evidence.
- **SC-003**: Across duplicate, interrupted, superseded, changed-input,
  missing-authority, competing-writer and drift cases, there are zero
  unauthorized writes, duplicate corrections or implicit limit resets.
- **SC-004**: No stale-proof or disputed-history case reports completion or
  merge eligibility. A clean control follows the ordinary gates without a
  new repair decision or automatic merge.

## Assumptions

- Use existing GitHub and Copilot capabilities and access. This adds no
  service, permission, opt-in change, automatic dispatch or deployment.
  Existing [automatic recovery](../165-automatic-ci-recovery/spec.md) and
  [convergence](../183-focused-convergence/spec.md) safeguards still apply.
- This feature neither repairs #237 nor changes how #185 or #247 establish
  review evidence. Its examples confer no live authority.
