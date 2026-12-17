# Feature Specification: Bounded SDD checkpoints and continuation

**Feature Branch**: `copilot/feature-batch-sdd-pushes`

**Issue**: #176

**Created**: 2026-12-17

**Status**: Draft

**Input**: Batch SDD pushes and continue across approved phases by default.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Finish more approved work in one session (Priority: P1)

An implementing agent publishes several individually tested tasks together.
A successful push protects the work without ending the session.

**Why this priority**: Small phases should not require repeated starts or
one branch update for every task.

**Independent Test**: Replay three phases of four, eleven and two tasks,
then one in-scope convergence follow-up. Give each task one minute, with
passing checks, enough capacity and no other mandatory publication events.

**Acceptance Scenarios**:

1. **Given** the first phase, **When** tasks 1–4 finish, **Then** tasks 1–3
   publish together and task 4 publishes at phase end. Task 5 starts in the
   same session.
2. **Given** the eleven-task phase, **When** its tenth task finishes,
   **Then** the eleventh proceeds without a restart. The agent also completes
   the final phase and the approved follow-up without an avoidable pause.
3. **Given** unpublished work aged nine minutes, **When** the next check
   could run for two minutes, **Then** publish before the check. If timing
   cannot be trusted, publish each completed task immediately.

### User Story 2 - Resume without overstating completion (Priority: P1)

A maintainer can identify the last recoverable task and the work at risk
after an interrupted session, even if a push had an uncertain outcome.

**Why this priority**: Batching is safe only if recovery neither loses
published work nor credits work that was lost.

**Independent Test**: Confirm tasks 1–3 remotely, complete two more locally
in the same phase, interrupt publication and discard the local copy.

**Acceptance Scenarios**:

1. **Given** a rejected push, **When** a replacement session checks the
   branch, **Then** task 3 is the last published task and tasks 4 and 5
   remain open for replay. If the push succeeded but its response was lost,
   remote confirmation of task 5 prevents both replays.
2. **Given** duplicate wake-ups, a manual takeover or another writer's
   update, **When** a stale session tries to continue, **Then** it yields
   without overwriting work or starting a competing continuation.

### User Story 3 - Know why execution stopped (Priority: P1)

A maintainer sees whether more work can run automatically or a person must
act, without reconstructing the answer from session logs.

**Why this priority**: Longer runs must retain a finite cost and every
existing human decision.

**Independent Test**: Compare a sequence of productive handoffs under one
approval with a repeated state, an exhausted budget and a human hold.

**Acceptance Scenarios**:

1. **Given** automatic continuation is enabled and capacity remains,
   **When** eight continuations have each advanced approved work and more
   remains, **Then** a ninth is eligible. At the finite limit it is not.
2. **Given** a stall, alternating previously seen outcomes, unknown capacity,
   a hold or a scope change, **When** execution is reconsidered, **Then**
   status names one blocking reason and the next actor; no automatic work starts.
3. **Given** a newer base, **When** it affects a dependency, **Then**
   integrate it and repeat affected checks. An unrelated change alone does
   not require a merge on resume or handoff.

### Edge Cases

- Simultaneous time, task and phase triggers require one publication, not
  three. An empty checkpoint requires no push.
- A failed check leaves its task open. Reaching the shutdown reserve does
  not turn partial work into a completed task.
- Losing publication confirmation at the third task can put all three
  tasks at risk. A failed push must not start a fresh batching window.
- A new pass number, a pause note or checking a previously undone task
  again is not by itself evidence of forward progress.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Local and cloud implementation and convergence MUST use one
  default policy. Each completed task MUST retain one test-backed Conventional
  Commit with its issue reference and its own checkbox change. Batching MUST
  group pushes, not combine task commits.
- **FR-002**: Publish at the first of three completed tasks or ten minutes
  of unpublished work. Check elapsed time between actions and publish before
  any action that could cross the deadline. Use immediate publication when
  reliable batching is unavailable. [NEEDS CLARIFICATION: When does the
  ten-minute clock start for a long, unfinished first task?]
- **FR-003**: Publish earlier at phase completion, required evidence, human
  decisions, risk transitions, handoff, shutdown reserve and completion.
  Reassess eligibility after publication; a push alone MUST NOT cause a pause.
- **FR-004**: Continue across phases, ten-task boundaries and in-scope
  convergence follow-ups while approval, dependencies, context, time and
  cost permit. Respect existing convergence limits, human questions and
  holds, triage priority, independent reviews, required checks and human merge.
  Stop on changed scope and reopen the affected gates.
- **FR-005**: Automatic continuations MUST remain finite per approval, allow
  productive sequences longer than eight and require verified progress.
  Ordinary pauses, pushes, duplicate requests and manual resumes MUST NOT
  renew the budget. [NEEDS CLARIFICATION: What finite allowance and capacity
  evidence should govern automatic continuation under one approval?]
- **FR-006**: Stop automatic continuation on a stall, oscillation, exhausted
  or unknown capacity. Compare confirmed results under the same approval;
  ledger-only changes never count. [NEEDS CLARIFICATION: What convergence
  outcome counts as progress without a newly completed task?]
- **FR-007**: On resume and before handoff, check base freshness. Integrate
  only for conflicts, affected dependencies, required freshness or final
  policy. Revalidate affected work before proceeding. Session end alone
  MUST NOT trigger integration.
- **FR-008**: Resume from the last confirmed remote checkpoint. On failed
  or ambiguous publication, stop accumulating work and reconcile against
  the remote branch before retrying or replaying. Never force a push.
  Respect manual takeover, reject stale writers and allow at most one
  continuation per handoff.
- **FR-009**: Existing status MUST distinguish the last published task
  (or none), remaining work, bounded replay exposure, available budget,
  one precise stop reason when stopped, and the next actor. Unknown facts
  MUST NOT appear as successful publication, zero remaining work or permission
  to proceed.
- **FR-010**: Compare the same workload before and after. Report commits,
  pushes, sessions, replayed tasks and stop reasons separately. Include
  Actions runs, runner minutes and restarts per completed task where measured;
  label unavailable evidence rather than inferring pushes from commit counts.

### Key Entities

- **Checkpoint**: Confirmed remote revision and the completed tasks it
  contains. A local commit alone does not establish a checkpoint.
- **Approval budget**: Finite continuation allowance for one approved scope,
  with progress evidence and remaining capacity across sessions.
- **Handoff**: Transfer of responsibility for remaining work from a
  confirmed checkpoint, with the reason and next actor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Both replays of Story 1 retain 18 traceable task commits.
  With sufficient capacity the new run uses one session, fewer total
  pushes and fewer avoidable pauses than immediate per-task publication
  with the old phase and ten-task limits. Report non-task commits separately.
- **SC-002**: Every threshold and early trigger publishes by the required
  boundary or explicitly reports publication failure before more work.
  No interruption requires replay of more than three completed tasks;
  no confirmed task is replayed.
- **SC-003**: Failed push, lost local work, lost acknowledgement, duplicate
  wake-up, manual takeover and competing writer trials produce zero false
  completions, overwritten updates or duplicate continuations.
- **SC-004**: Local and cloud decisions agree for every Story 3 case,
  including the ninth eligible continuation, the first disallowed one,
  and zero relays for ledger-only progress. Each stop identifies one
  reason and next actor.
- **SC-005**: Resume and handoff trials produce zero merges solely for
  session boundaries and repeat affected checks for every required integration.

## Assumptions

- The updated issue supersedes the opt-in pilot. Immediate per-task pushes
  are the comparison baseline and safety fallback, not a second policy.
- Existing dispatch eligibility and completion-race protections remain in
  force. Task quality (#156), completion coordination (#164) and queue
  efficiency (#170) are separate work. No new infrastructure or credentials.
- Use #201 measurements when available, without blocking replay on them.
  Identify concurrent changes from #205 and #206 when interpreting comparisons.
