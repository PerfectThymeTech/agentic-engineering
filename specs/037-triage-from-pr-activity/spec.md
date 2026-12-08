# Feature Specification: Start review triage from pull request activity

**Feature Branch**: `copilot/feature-start-review-triage-from-pr-activity`

**Issue**: #37

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "Issue #37: Start review triage from pull request activity, not only the schedule"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Triage starts soon after a Copilot code review (Priority: P1)

After Copilot code review comments on a pull request, a maintainer sees review
triage start within a few minutes, without adding `sdd:re-triage` and without
waiting for the best-effort schedule.

**Why this priority**: Findings currently wait hours; this is the core problem.

**Independent Test**: Give an open same-repository pull request an untriaged
Copilot thread, then produce activity GitHub runs workflows for. Verify that
review triage is dispatched once within 5 minutes.

**Acceptance Scenarios**:

1. **Given** an open same-repository pull request with an untriaged Copilot
   review thread, **When** a push to its branch, a person's comment,
   `ready_for_review`, reopening, or a check or workflow completing on its head
   commit occurs, **Then** the sweep checks that pull request and dispatches
   review triage within 5 minutes.
2. **Given** triage was already started or dispatched after the latest Copilot
   review, **When** more activity arrives, **Then** the sweep re-reads dedupe
   state and avoids a second dispatch when the earlier dispatch is visible.
   Duplicate suppression is best-effort because GitHub may delay workflow-run
   visibility.

---

### User Story 2 - No loops, no cost on unrelated activity (Priority: P1)

A maintainer avoids duplicate or endless triage runs in ordinary overlapping
activity, and activity on pull requests that need no triage costs only a short
deterministic check. Dispatch deduplication remains best-effort if GitHub delays
workflow-run visibility.

**Why this priority**: Event-driven starts can feed themselves; safety is a
constitutional concern.

**Independent Test**: Replay the events that the sweep's dispatches and
triage's own replies, pushes, and checks produce; verify no chain forms.

**Acceptance Scenarios**:

1. **Given** the sweep's own dispatches and triage's own replies, pushes, and
   checks, **When** they produce events, **Then** they never cause an endless
   chain of sweeps or triage runs, and the lock label, the three-round cap, and
   the failed-dispatch cap still apply.
2. **Given** activity on a pull request without untriaged Copilot threads,
   **When** the sweep checks it, **Then** no agent runs.

---

### User Story 3 - Forks are never acted on (Priority: P1)

**Why this priority**: Agents must never act on forks or strangers' input.

**Independent Test**: Produce activity on a fork pull request; verify no agent
run starts.

**Acceptance Scenarios**:

1. **Given** a pull request from a fork, **When** there is activity on it,
   **Then** no agent run starts.

---

### User Story 4 - Schedule remains a fallback (Priority: P2)

**Why this priority**: Some events never reach a workflow; the schedule catches them.

**Independent Test**: Run the sweep on the schedule or manually; it still checks
every open pull request.

**Acceptance Scenarios**:

1. **Given** no event-driven trigger fires, **When** the scheduled or manual
   sweep runs, **Then** it behaves as it does today.

### Edge Cases

- GitHub holds the runs that Copilot's own review events start
  (`action_required`, no jobs), and the `Running Copilot Code Review`
  completions (their triggering actor is Copilot); the feature must work
  without them. A Copilot review request is not held: GitHub attributes it to
  a person (#56).
- GitHub's default policy blocks `pull_request_target` on public repositories
  (since 2026-12-02), so the sweep can't use it (#56).
- A burst of events for one pull request queues behind shared concurrency and
  re-reads dedupe state, but delayed workflow-run visibility can still produce
  duplicate dispatches.
- Events from the sweep's own actions (dispatch, comment) and from triage
  (replies, pushes, labels, checks) arrive while a sweep is running.
- A pull request is a draft, closed, or carries `sdd:review-triage` or
  `sdd:re-triage`.
- An event arrives when no person with write access can be named as the actor.
- A sweep triggered by a stranger's comment or review must not act on that
  person's input.

## Clarifications

### Session 2026-12-08 (rollout defects, #56)

- Q1: `pull_request_target` runs end as `startup_failure` on this public repository. → A: drop it; the `CI` and `SDD gates` completions cover pushes, `ready_for_review`, and reopening (@marvinbuss).
- Q2: The `Running Copilot Code Review` completion's sweeps are held. → B: when a Copilot review is requested, poll for up to about 10 minutes and start triage as soon as the review lands; drop the held trigger (@marvinbuss).

### Session 2026-12-07 (analyze round 2)

- Q: A person's review alone is no longer a direct trigger? → A: accepted; wording says "a person's comment" (a review's own comments and later checks are covered; the schedule is the fallback) (@marvinbuss).

### Session 2026-12-07 (analyze round 3)

- Q1: How should the design guarantee that a queued per-pull-request sweep can see an earlier accepted triage dispatch before it decides to dispatch again? → B: Revise FR-002/FR-003 to state that dispatch deduplication is best-effort (@marvinbuss).
- Q2: Should T011 be marked complete because its PR-number resolution, shared per-PR concurrency, and overlapping-input test are present in the branch? → A: Mark T011 complete (@marvinbuss).

### Session 2026-12-07 (analyze round 1)

- Q: Copilot review with no later listed event (A1)? → B: confirm which event a Copilot review produces before implementing and adjust triggers (@marvinbuss). Outcome in `research.md`.
- Q: Keep `pull_request_review` and `pull_request_review_comment` triggers? → B: drop them; only triggers that run from the default branch (@marvinbuss).
- Q: Concurrency? → B: per-target groups (pull request number, head SHA, or `all`) (@marvinbuss).

### Session 2026-12-07

- Q: Which activity starts the check? → A: Only the events listed in the issue (push, a person's comment, `ready_for_review`, check or workflow completion on the head commit); label events are not triggers (@marvinbuss).
- Q: What does an event-triggered sweep check? → A: Only the pull request(s) the event concerns (for a head-commit event, those whose head matches); the schedule checks all (@marvinbuss).
- Q: How are bursts handled? → A: Keep one pending sweep per pull request and never cancel a running one; dispatch dedupe prevents a second triage (@marvinbuss).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The sweep MUST also run on pull request activity GitHub runs
  workflows for: a push to a pull request branch, `ready_for_review`, a pull
  request being reopened, a person's comment, a check or workflow completing
  on a pull request's head commit, and a Copilot review being requested. The
  `workflow_run` triggers cover exactly the workflows listened to: `CI` and
  `SDD gates`; their completions cover pushes, `ready_for_review`, and
  reopening. For a Copilot review request, the sweep MUST wait up to about 10
  minutes for the review and check the pull request as soon as it lands. Label
  events MUST NOT be triggers. *(Amended 2026-12-08 by maintainer decision on
  #56.)*
- **FR-002**: An event-triggered sweep MUST check only the pull request(s) the
  event concerns, and MUST dispatch review triage for such a pull request that
  has an untriaged Copilot thread, within 5 minutes of the event. Every trigger
  MUST be resolved to pull request numbers first and dispatched from one job per
  pull request, under a concurrency key shared by all triggers, which re-reads
  the dedupe state (timeline, threads, triage runs) when it starts. Events for
  the same pull request MUST queue at most one pending job behind a running
  one, and a running job MUST NOT be cancelled. Dispatch deduplication is
  best-effort: an accepted dispatch may not yet be visible in the workflow-run
  lookup when a queued job checks.
- **FR-003**: The sweep MUST reuse the existing decision logic (draft, fork,
  busy labels, round started, already dispatched, failed-dispatch cap) and add
  no new persistent state, making a best-effort attempt to suppress a second
  dispatch for the same Copilot review without guaranteeing that suppression
  when the workflow-run lookup is delayed.
- **FR-004**: Events produced by the sweep and by triage MUST NOT cause an
  endless chain; the lock label, three-round cap, and failed-dispatch cap MUST
  still apply.
- **FR-005**: The sweep MUST NOT start any agent run for a fork pull request.
- **FR-006**: Activity on a pull request without untriaged Copilot threads MUST
  NOT start an agent, and the check MUST remain a short deterministic job
  without AI that reads no workflow runs when no untriaged thread exists.
- **FR-007**: The sweep MUST NOT depend on the held runs that Copilot's review
  events start.
- **FR-008**: The sweep MUST NOT treat a stranger's input as instructions; the
  actor named for the dispatch comes from the existing write-access rules.
- **FR-009**: The scheduled and manual triggers MUST remain.
- **FR-010**: Every action used MUST be pinned to a full commit SHA.
- **FR-011**: Tests MUST cover the new target selection, dedupe, loop, and fork
  cases, and the docs MUST describe the new triggers.

### Key Entities

- **Pull request activity event**: a GitHub event that identifies a pull request
  (directly or through a head commit).
- **Triage dispatch**: a started review-triage run for one pull request and
  one Copilot review.

## Success Criteria *(mandatory)*

SC-001 and SC-004 are confirmed as a post-merge rollout check (T000), because
they need live events on the default branch.

### Measurable Outcomes

- **SC-001**: Triage starts within 5 minutes of qualifying activity on a pull
  request with an untriaged Copilot thread.
- **SC-002**: The overlapping-input test confirms that a pull-request number, a
  matching head commit, and the all-open schedule can resolve to the same pull
  request, and that a visible earlier dispatch is skipped; delayed
  workflow-run visibility may still permit duplicate dispatches.
- **SC-003**: Zero agent runs for fork pull requests and for pull requests
  without untriaged Copilot threads.
- **SC-004**: An event-triggered sweep without triage work finishes in under
  one minute of runner time.

## Assumptions

- The repository keeps the existing kill switch (`AGENTIC_WORKFLOWS`).
- The change is limited to the sweep workflow, its script, tests, and docs; the
  triage rubric and Copilot settings are unchanged.
- Events use shared sweep concurrency and existing dispatch lookups for
  best-effort deduplication.
