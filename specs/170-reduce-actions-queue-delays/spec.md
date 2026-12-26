# Feature Specification: Reduce Actions queue delays for SDD sweeps and handoffs

**Feature Branch**: `marvinbuss-reduce-actions-queue-delays`

**Issue**: #170

**Created**: 2026-12-15

**Status**: Draft

**Input**: Reduce redundant sweep work and idle waiting without delaying or
losing review decisions or paused implementation work. In two public examples,
[one run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49608059897)
queued for 11m25s for six seconds of work and
[another](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49606379058)
queued for 22m18s across two jobs for eleven seconds of work. Neither example
establishes how often a sweep is redundant.

## Clarifications

### Session 2026-12-15

- Q: During the ten-minute review wait, how soon after a requested Copilot review becomes visible should the sweep start checking it, excluding external queue delays? → A: Within 20 seconds, preserving current responsiveness.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep bursts from crowding out real work (Priority: P1)

As a maintainer, I want repeated signals about the same change to cost less
without losing a decision made while an earlier sweep is publishing.

**Why this priority**: Suppressing a duplicate dispatch still leaves the
operator paying for the jobs that reached that decision.

**Independent Test**: Replay overlapping signals while one publication is
active. Compare runner allocations and observed decisions with a replay
where each distinct change is handled in isolation.

**Acceptance Scenarios**:

1. **Given** an active sweep, **When** several interchangeable requests to
   recheck the same state arrive before the next sweep can start, **Then**
   the active work finishes and at most one pending recheck takes a runner.
2. **Given** two decisions on different threads, a new revision or another
   review request, **When** these arrive in the burst, **Then** each still
   applicable change is handled once, with no write for a superseded head.
3. **Given** a recent dispatch is not yet visible, **When** another check
   arrives, **Then** retain the existing visibility safeguard and distinguish
   the new run from a prior failed attempt.

---

### User Story 2 - Avoid unnecessary triggers without losing recovery (Priority: P1)

As an operator, I want fewer runs from routine activity and no runner spent
on events known to be irrelevant.

**Why this priority**: A review event can be held without any jobs. An
apparently redundant signal can be the only timely opportunity for recovery.

**Independent Test**: Replay each retained recovery path alone, then together,
with unrelated checks, non-PR comments and already-handled work.

**Acceptance Scenarios**:

1. **Given** overlapping signals with proven equivalent coverage, **When**
   the same workload is replayed, **Then** fewer workflows are created, and
   events excluded before allocation use no runner.
2. **Given** no standard project checks, a failing custom check, or a held
   review event, **When** relevant activity reveals pending work, **Then**
   a missed review request, a new review or an unanswered trusted `triage:`
   reply can still be recovered without waiting for the schedule.
3. **Given** a missed activity signal, **When** a maintainer requests a sweep
   or the scheduled fallback runs, **Then** eligible pending work remains
   discoverable, including any required notice or status correction.

---

### User Story 3 - Check a known pull request in one allocation (Priority: P1)

As a contributor, I want a check that already identifies my pull request
to act without another trip through the queue.

**Why this priority**: Looking up an already known number can cost as much
queue time as checking the pull request itself.

**Independent Test**: Replay a numbered request, a comment, a completed wait,
a shared revision, a revision with no match and an all-PR sweep.

**Acceptance Scenarios**:

1. **Given** a reliable single PR number, **When** the sweep is ready to act,
   **Then** one job verifies and checks the PR, including when there is
   nothing to do. A genuinely necessary wait is counted separately.
2. **Given** an ambiguous or incomplete association, **When** multiple open
   PRs have the same revision, **Then** check every eligible match once,
   not just the first. No match authorizes no write.
3. **Given** an older event, **When** a branch moves, a PR closes or
   permissions change in the queue, **Then** only verified current state
   can authorize an action, regardless of how the PR was identified.

---

### User Story 4 - Spend less time waiting without missing a handoff (Priority: P1)

As a maintainer, I want a landed review or eligible pause acted on promptly
even when there is no further activity, without paying for avoidable waiting.

**Why this priority**: A missed final check can leave an approved task idle
indefinitely. A duplicate continuation can start competing paid work.

**Independent Test**: Advance a simulated clock without scheduled runs or
completion notifications. Observe waiting, review availability, relays and
notices for early, late, missing and superseded results.

**Acceptance Scenarios**:

1. **Given** a review that landed before its check started, **When** the
   evidence identifies the requested review, **Then** proceed without
   waiting out the review window. An older review cannot satisfy a newer
   request.
2. **Given** no direct delivery of a requested review, **When** it lands
   during the existing ten-minute window, **Then** recover it even without
   another trigger. On timeout, still check for work and do not loop.
3. **Given** a recorded pause observed 146 and 117 seconds before shutdown
   with two automatic sessions used, or 36 and 20 seconds before shutdown
   with seven used, **When** shutdown completes before a much later failing
   or passing project check, **Then** request continuation three or eight,
   respectively, once after completion and before the project result.
4. **Given** a waiting handoff, **When** a trusted person resumes, another
   relay appears, a session changes, review needs attention or eligibility
   is lost, **Then** no stale or competing request is posted. Review can
   proceed during the wait.

### Edge Cases

- Missing associations are not proof of irrelevance. Missing or malformed
  targeted input must not broaden a request to all pull requests.
- Two requests for the same PR can refer to different reviews, decisions,
  revisions or sessions. A newer event might not contain the older intent.
- Forks, drafts, blocked actors, unavailable evidence, delayed visibility,
  retries, toggled automation and competing manual actions must not grant
  new authority. Draft eligibility for continuation differs from review.
- A session can finish on a different revision from the one it started on.
  Another active session on the branch still blocks a relay.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Coalesce interchangeable pending checks before runner allocation
  only when identity is reliable and all meaningful work can be reconstructed
  from current evidence. Never cancel an active publication or replace a
  distinct decision or handoff that cannot be recovered.
- **FR-002**: Prevent redundant workflow creation where coverage is proven
  and reject provably irrelevant events before allocation where the event
  supplies enough evidence. Do not discard an event solely because no work
  was found the last time.
- **FR-003**: Preserve activity, manual and scheduled recovery for pushes,
  readiness, reopening, review requests, held or delayed reviews, trusted
  replies, triage completion, notices and paused sessions. No timely path
  may depend on punctual schedules, a particular project check or its
  success, or a fixed cloud agent workflow name.
- **FR-004**: For an unambiguous numbered PR, combine identification and
  the sweep into one allocation. For ambiguous revisions and all-PR requests,
  bound discovery to the requested scope, honor every eligible match, and
  preserve independent progress across PRs.
- **FR-005**: All paths must serialize publication for the same PR, recheck
  current eligibility and head, respect review locks and priority, and
  preserve dispatch visibility protection and retry handling. Preserve
  trusted default-branch execution for writes, current permission limits,
  actor checks, fork restrictions, opt-outs and manual controls.
- **FR-006**: Avoid idle review waits when completion or loss of eligibility
  is established. Preserve missing-request recovery, a maximum ten-minute
  review wait and a final check on timeout. A waiting check cannot perpetually
  start new waits. During the wait, start checking a newly visible requested
  review within 20 seconds under normal service, excluding external queues.
- **FR-007**: Preserve the [paused-session contract](../164-reliable-copilot-continuation/spec.md):
  at most one non-renewing five-minute wait per eligible pause, off the review
  path, ending early on completion or lost eligibility. Revalidate the actual
  paused revision, session, approval, progress, manual actions and review
  state. Keep the eight-session cap, no-start stop, notices and manual
  recovery. Ordinary progress and repeated checks must not add waits.
- **FR-008**: Provide repeatable public or synthetic before/after workloads
  and operator guidance. Distinguish workflows created, jobs allocated,
  runner-held waiting, dispatches and resulting actions. Report external
  queue delay separately; never infer live savings from a replay.

### Key Entities

- **Sweep**: A check of current PR state that may dispatch review triage,
  request continuation, refresh status, notify a person or do nothing.
- **Interchangeable activity**: Signals for which a single fresh check can
  recover every outstanding effect, including intervening decisions.
- **Handoff**: A specific review request or an eligible paused session on
  a PR, not merely a branch name or a revision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across the fixed replay, lose no required decisions, reviews,
  notices or continuations and add zero duplicate agent starts, stale writes,
  unauthorized actions or cancellations of active publication.
- **SC-002**: For a burst behind an active sweep, allocate at most one
  follow-up for interchangeable signals. Allocate no job for each event
  proven irrelevant in advance, one sweep job per known PR outside waits,
  and cover all eligible PRs sharing a revision.
- **SC-003**: Compared with the same baseline workload, strictly reduce
  workflow creations, allocated jobs and runner-held wait time. Show raw
  counts and denominators for the proposed 75% reduction in redundant sweeps
  and 50% reduction in harness runs. Count all framework runs in the workload,
  including unchanged ones, and show sweep and handoff runs separately.
  Explain any shortfall rather than dropping work to hit either proposal.
- **SC-004**: Both shutdown races yield exactly one eligible relay within
  one simulated minute of observable completion and none beforehand. No
  ordinary progress starts a wait, no pause exceeds five minutes and no
  review wait exceeds ten minutes. During that window, begin checking a
  visible requested review within 20 simulated seconds, including when
  direct review notifications are held.
- **SC-005**: A maintainer can distinguish a filtered event, a skipped job,
  a suppressed dispatch and a timed-out handoff, and find the applicable
  recovery action without inspecting code.

## Assumptions

- Timing checks use normal service with a simulated clock and exclude
  externally imposed queue delays and outages. Missing evidence does not
  authorize a write. Late activity and manual recovery remain available.
- The baseline is the shared framework at `c698dfee9a6dab21ffaab96c85bb2c00ad5dd575`.
  Pending review-decision and CI-recovery changes are not prerequisites.
- This work excludes runner migrations, application CI changes, new
  telemetry, new service plans, paid experiments, rollout, changes to
  adopters or live settings, and new user interfaces.
