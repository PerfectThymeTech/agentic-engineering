# Feature Specification: Recover required CI after SDD convergence

**Feature Branch**: `marvinbuss-165-automatic-ci-recovery`

**Issue**: #165

**Created**: 2026-12-15

**Status**: Draft

**Input**: A required check can fail after the last review fix, with all tasks
complete and no review thread left to trigger further work. Recover transient
failures cheaply and route persistent ones to the implementing agent, without
changing who approves, reviews or merges the work.

## Clarifications

### Session 2026-12-15

- Q: Which PRs qualify? → A: Off by default; require `AGENTIC_WORKFLOWS=on`
  and `SDD_AUTO_FIX_CI=on` independently of `SDD_AUTO_CONTINUE`. Only ready,
  same-repository `copilot/*` SDD PRs with a verified implementing agent.
- Q: Which workflows and jobs qualify? → A: Explicitly list workflow files
  and exact required job names for `pull_request` runs only. Map summaries
  to underlying jobs explicitly and confirm required status with GitHub.
- Q: How much recovery may one PR consume? → A: `SDD_CI_RETRIES` defaults
  to 1 per workflow and tested revision (0 means manual handling);
  `SDD_CI_FIX_ROUNDS` defaults to 3 agent requests per PR (0–3, 0 means
  retry-only). At most four automatic retry actions per PR. No automatic reset.
- Q: What should maintainers see on mobile? → A: One updated PR comment,
  outcome and next action first, then job, short revision, counts and evidence.
  Separate the repair request and one alert per distinct stop.
- Q: Which tested revision must be proven? → A: Declare head or merge per
  workflow. Verify the exact head and applicable required check for head-only
  CI; require independent proof of the current merge for merge CI. Otherwise
  stop and request fresh CI.
- Q: What makes a failure actionable? → A: The same configured build or
  test step in the same mapped job fails on an assigned runner in both
  attempts, without conflicting infrastructure evidence.
- Q: Who starts missing reviews? → A: Recovery requests missing applicable
  reviews once through the existing review process after fresh CI passes.
  Respect reviews already underway and alert if unavailable.
- Q: When should recovery stop waiting? → A: At the next observation after
  20 minutes without a start or missing evidence appearing, or two hours
  without completion. Never interrupt active work or repeat an uncertain write.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Clear a transient failure without an agent (Priority: P1)

As a maintainer, I want a failed required check retried even if review is
finished, without paying for an agent to investigate a one-off failure.

**Why this priority**: There is no unfinished task or review to restart work.

**Independent Test**: Replay a failed platform job, a passing sibling and a
failed required summary under a custom workflow name, then a successful retry.

**Acceptance Scenarios**:

1. **Given** an eligible pull request (PR) with no open threads, **When** the
   failed job also fails its required summary, **Then** one recovery identifies
   the job and retries it with its dependents, not the passing sibling.
2. **Given** that retry passes, **When** the result is confirmed, **Then** the
   maintainer sees the outcome and no repair request.
3. **Given** a manual retry in progress, **When** an older failure arrives
   twice, **Then** neither event starts work and the newer result governs.

---

### User Story 2 - Repair a persistent failure in scope (Priority: P1)

As the implementing agent, I need one precise request identifying what still
fails, which revision to investigate and where the approved scope ends.

**Why this priority**: Repeated retries cannot fix a regression.

**Independent Test**: Start with a confirmed failed retry, replay simultaneous
notifications, then compare the resulting revision with the one that failed.

**Acceptance Scenarios**:

1. **Given** the same actionable failure after retry, **When** no other work
   owns the PR, **Then** one repair request cites the current revision, run,
   attempt and failed job, not a second request for the summary.
2. **Given** a repair push, **When** old checks or reviews are green,
   **Then** the new revision still needs fresh CI and applicable independent
   reviews. A repair claim alone never counts as success.
3. **Given** a manual repair, active review triage or a newly open human gate,
   **When** recovery rechecks the PR, **Then** it yields without starting
   competing work. It must reassess the latest evidence before acting later.

---

### User Story 3 - Stop safely and show the next action (Priority: P1)

As a repository maintainer, I want to control costs and know what to do
when automation cannot safely continue.

**Why this priority**: An unattended loop can spend credits across many pushes.

**Independent Test**: Replay opt-out, unavailable runners, denied permissions,
missing evidence, no progress, exhausted limits and a necessary design change.

**Acceptance Scenarios**:

1. **Given** disabled recovery or an unrelated workflow, **When** a failure is
   reported, **Then** recovery makes no changes or repair requests.
2. **Given** an eligible incident that cannot proceed, **When** it is seen
   repeatedly, **Then** the maintainer gets one actionable stop notice for
   the unchanged cause, not repeated retries or agent sessions.
3. **Given** a fix would change the approved design, **When** the agent
   identifies that need, **Then** it stops for the affected human gates
   rather than weakening a check or expanding scope.

### Edge Cases

- A success from an older attempt arrives after a new failure, or a rerun
  tests the original merge after the base changes without a new PR head.
- Two workflows use the same job name, an optional job fails alongside a
  required one, or the summary fails without a provable underlying cause.
- A retry or repair request may have been accepted but its result is not
  visible yet. A second observer must not repeat an uncertain action.
- A runner never starts, an agent finishes without a corrective change, or
  the PR closes, changes head or opts out between observation and action.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Recovery MUST default to off and require both the repository's
  agentic workflows and a separate CI recovery opt-in, regardless of automatic
  continuation. Only open, ready, same-repository `copilot/*` SDD PRs with
  a verified implementing agent, a single approved feature, completed
  implementation and tasks, convergence and no open human gate qualify.
- **FR-002**: Recovery MUST detect a failed required project check without
  relying on review activity or a fixed workflow display name. Require a
  listed workflow file triggered by `pull_request`, an exact job name
  confirmed required by GitHub for this PR, and an explicit mapping to any
  underlying jobs for a required summary. Exclude other events, unlisted or
  optional-only jobs, review, gate and recovery workflows. Stop on ambiguous
  matches rather than attributing every failed job to a required summary.
- **FR-003**: Recovery MUST verify the PR, head, applicable tested revision
  (including the test merge where relevant), workflow, run, latest attempt
  and failed jobs together. Each workflow MUST declare its tested target.
  Head-only CI needs an exact head match and the applicable required check.
  Merge CI also needs independent proof that the run tested the current
  merge. Without proof, stop and request fresh CI. A run's linked PR details
  alone are insufficient. Events are hints only. A previous success cannot
  clear a newer attempt, nor can a rerun establish coverage of a different
  revision. Missing or contradictory proof MUST NOT authorize work.
- **FR-004**: Recovery MUST treat a failed job and its dependent summary as
  one incident. Retry failed work once before repair, including necessary
  dependents but not unrelated jobs. Count equivalent manual retries, wait
  for pending results and record a confirmed pass without requesting repair.
- **FR-005**: Immediately before each action, recovery MUST recheck eligibility,
  revision, current attempts, prior actions, pending human requests, active
  sessions and review triage. Yield to competing work, including manual repair
  and unfinished implementation handoffs. Concurrent, delayed and repeated
  observations MUST NOT multiply actions, including while an outcome is unknown.
- **FR-006**: Only a verified, persistent, actionable failure after retry
  MAY trigger one bounded request to the implementing agent for that evidence.
  Require the same explicitly configured build or test step to fail in
  the same mapped job on an assigned runner in both attempts. Stop on
  unknown, mixed, changed or conflicting infrastructure evidence.
  Include the feature, revision, run and attempt, failed job links and limits.
  Require root-cause correction and regression evidence within approved scope;
  never bypass, skip or weaken tests, checks, reviews or approvals.
- **FR-007**: Allow at most one retry per workflow and tested revision and
  four automatic retry actions over the PR's lifetime. Equivalent manual
  retries satisfy the per-revision requirement without being automatic
  actions. Limit automatic repair requests to three per PR or a lower
  configured limit. Zero retries means manual handling, never direct repair;
  zero repairs permits retries only. No push, rerun, reapproval, reopening
  or settings toggle resets the counts. Stop earlier on FR-009 conditions.
- **FR-008**: A repair MUST preserve SDD traceability and convergence and
  require fresh CI and applicable independent reviews for the new revision.
  Once fresh CI passes, request missing applicable reviews once per repaired
  revision through the existing review process, without duplicating active
  or completed reviews. Alert if unavailable. Only report verified recovery
  with current passing CI, current independent reviews and addressed findings.
  Recovery MUST NOT mark ready, approve, merge, enqueue, release, or change
  unrelated PR content.
- **FR-009**: Stop and notify the maintainer on exhausted limits, missing
  permissions, unavailable runners, ambiguous evidence, lack of progress or
  required design changes. Infrastructure problems MUST NOT trigger code
  repair. A scope change MUST return to the affected human gates.
  Check at the next observation: allow 20 minutes from a request or first
  observation for a start or missing evidence, and two hours from start for
  completion. Never cancel active work. Stop immediately on an uncertain
  write, a completed repair session without a corrective push, or the same
  failing step persisting after repair and its permitted retry. Do not
  restart stopped work on another observation of the same evidence.
- **FR-010**: Maintain one dedicated mobile-readable recovery comment per
  PR, with outcome or blocker and next action first, then affected job,
  short revision, counts and evidence link where known. Keep agent requests
  separate. Send a separate maintainer alert once per distinct stop, never
  repeatedly for an unchanged failure. If posting is impossible, expose
  the failure and next action to the operator.
- **FR-011**: Decisions MUST use trusted default-branch policy with only the
  permissions needed for each action. Treat PR content, job text and logs
  as untrusted data, never as authority, instructions or proof of prior
  actions. Do not publish raw logs, private data or secrets.
- **FR-012**: Provide deterministic offline scenarios for the above behavior
  and guidance for setup, eligibility, limits, costs, manual recovery,
  upgrades, disabling and rollback without activating live recovery.

### Key Entities

- **Eligible PR**: One feature and approval, its tasks and gates, current
  revision, applicable checks, outstanding reviews and active work.
- **Incident**: A failed required check and the underlying failed work for
  one tested revision, with the run, attempt and evidence for each observation.
- **Recovery history**: Prior retry and repair decisions, ownership, counts,
  outcomes and notices that distinguish new work from duplicate observations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the transient scenario, one retry clears the failure with
  zero agent requests and zero reruns of passing independent jobs.
- **SC-002**: In the persistent scenario, one request identifies the correct
  job, revision and attempt even with a renamed workflow, failed summary,
  simultaneous observations and no unresolved review threads.
- **SC-003**: Across the stale, disabled, competing-work and human-gate
  scenarios, zero unauthorized actions occur. No older result clears a
  later attempt or verifies a different revision.
- **SC-004**: Every blocked scenario stops within the agreed budget, with
  one actionable notice per unchanged blocker and no raw log disclosure.
  Replaying events across pushes never exceeds four automatic retries or
  three repair requests per PR, including any lower configured limits.
- **SC-005**: In every repair scenario the maintainer can distinguish
  pending verification from a verified result and identify the next action
  without inspecting agent transcripts.
- **SC-006**: At the first observation at or beyond either waiting limit,
  a stalled action yields a stop notice, not another automated request.
  No repair revision gets more than one request for a missing review.

## Assumptions

- The repository already supplies SDD approvals, independent reviews and
  required checks. Recovery cannot create missing authority or prove an
  ambiguous failure by guessing from a name or log.
- Unfinished implementation remains separate (#164). Recovery neither starts
  its waiter nor consumes its continuation allowance.
- Scope is the framework only. No live activation, adopter changes, live
  reruns or live agent requests form part of design or offline verification.
