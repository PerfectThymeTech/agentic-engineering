# Feature Specification: Bounded SDD checkpoints and continuation

**Feature Branch**: `copilot/feature-batch-sdd-pushes`

**Issue**: #176

**Created**: 2026-12-17

**Status**: Draft

**Input**: Batch SDD pushes and continue across approved phases by default.

## Clarifications

### Session 2026-12-17

[Round 1 answers on PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7805914750)
apply to `478d827f` and do not approve implementation.

- Q: When does the ten-minute clock start? → A: At the first unpublished task commit; report unfinished work separately.
- Q: How many automatic restarts are allowed? → A: Up to 16 per approval, subject to verified progress and capacity.
- Q: What if a capacity reading is unavailable? → A: Use a preapproved per-session upper bound only if the remaining allowance covers it.
- Q: What counts as convergence progress without completing a task? → A: Verified gap reduction, or the first reproducible failure with a new follow-up task, once per distinct in-scope gap per approval.
- Q: Where should recovery information appear? → A: Put the stop reason and next actor in Next, and checkpoint and budget details in the expanded gate table. Keep icons and loop counts.

[Round 2 answers on PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7806155442)
apply to `04fe79ba` and preserve the earlier decisions without approving implementation.

- Q: Which changes require an early push? → A: Push before changing shared state. Reversible local dependency changes may batch unless another trigger applies. Rerun affected checks.
- Q: What distinguishes two gaps? → A: Compare expected behavior and reproducible observed failure, not test names or diagnosed causes. Each distinct gap needs a new in-scope follow-up task and counts once per approval.

[Replan direction on PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7809947769)
supersedes the evidence assumptions at `6f67a02f`, not the approval gate.

- Q: What can establish readiness and remaining capacity? → A: Use one consistent observation of existing GitHub and Git evidence. Use only exposed trusted session readings or approved bounds with verifiable usage and remaining allowance. Otherwise name the missing input and stop automatic work; keep reporting, safe publication and manual recovery available.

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
4. **Given** no pending commits, **When** the first task takes twelve minutes
   to finish, **Then** report it as unfinished until committed. Its commit
   starts the ten-minute window; a second commit does not reset the deadline.
5. **Given** one pending task commit and no other trigger, **When** a
   dependency change is reversible and local, **Then** it may stay in the
   batch. A shared-state change instead requires publication before the
   change. In either case, rerun affected checks before relying on them.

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
3. **Given** a tested, unpublished commit and missing cost readings,
   **When** the verified owner saves it, **Then** remote confirmation
   advances the checkpoint but does not authorize another task. A person
   can inspect and reconcile the checkpoint without restarting execution.

### User Story 3 - Know why execution stopped (Priority: P1)

A maintainer sees whether more work can run automatically or a person must
act, without reconstructing the answer from session logs.

**Why this priority**: Longer runs must retain a finite cost and every
existing human decision.

**Independent Test**: Compare a sequence of productive handoffs under one
approval with a repeated state, an exhausted budget and a human hold.

**Acceptance Scenarios**:

1. **Given** automatic continuation is enabled and capacity remains,
   **When** each session advances approved work and more remains, **Then**
   the ninth and sixteenth automatic restarts are eligible, but not the seventeenth.
2. **Given** a stall, alternating previously seen outcomes, unknown capacity,
   a hold or a scope change, **When** execution is reconsidered, **Then**
   status names one blocking reason and the next actor; no automatic work starts.
3. **Given** a newer base, **When** it affects a dependency, **Then**
   integrate it and repeat affected checks. An unrelated change alone does
   not require a merge on resume or handoff.
4. **Given** a missing capacity reading but verified usage, **When** the remaining allowance
   exactly covers the preapproved upper bound, **Then** that capacity check
   passes. A smaller allowance, missing bound or exhausted live reading fails.
5. **Given** no task completion, **When** a check first reproduces a distinct
   in-scope failure and a new follow-up task is published, **Then** it counts
   once for this approval. Two different reproducible failures of the same
   expected behavior can each qualify without diagnosing their causes.
   Renaming a test, renumbering a task or repeating the failure earns no
   further credit. A later check proving a reduction in gaps does count.
6. **Given** a stopped session, **When** a maintainer opens the PR, **Then**
   Next identifies the blocker and next actor. The expanded gate table shows
   recovery and budget details alongside the existing icons and loop counts.
7. **Given** passing checks, **When** the base moves during observation,
   the latest attempt is not verified or dependency impact is ambiguous,
   **Then** readiness is unknown. Neither a prior success nor a declaration
   of readiness permits work.
8. **Given** only a workflow credit limit, **When** a session needs cost
   evidence, **Then** report the missing session cost reading or verified
   fallback usage and allowance. Status remains readable and a manual
   request cannot override this stop.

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
  from the first unpublished task commit. Later commits do not restart
  the clock. Check elapsed time between actions and publish before any
  action that could cross the deadline. Use immediate publication when
  reliable batching is unavailable. Report unfinished work separately
  from completed tasks at risk of replay.
- **FR-003**: Publish earlier at phase completion, required evidence, human
  decisions, risk transitions, handoff, shutdown reserve and completion.
  Publish before changing shared state. A reversible local dependency
  change alone does not trigger a push. Revalidate affected checks after
  either change; all other checkpoint triggers still apply.
  Reassess eligibility after publication; a push alone MUST NOT cause a pause.
- **FR-004**: Continue across phases, ten-task boundaries and in-scope
  convergence follow-ups while approval, dependencies, context, time and
  cost permit. Respect existing convergence limits, human questions and
  holds, triage priority, independent reviews, required checks and human merge.
  Stop on changed scope and reopen the affected gates.
- **FR-005**: Allow at most 16 automatic restarts per approval, each requiring
  verified progress and capacity. Pauses, pushes, additional tasks, duplicate
  requests and manual resumes MUST NOT renew the budget. Use live readings
  for time, context and cost wherever available. For each missing reading,
  require a preapproved per-session upper bound, verified usage and enough
  verified remaining allowance to cover it. Only trust readings actually
  exposed for the relevant session. Never treat a workflow credit limit as
  a reading or override an exhausted reading with a fallback.
- **FR-006**: Stop automatic continuation on a stall, oscillation or unknown
  or exhausted capacity. Compare confirmed results under the same approval.
  Count a newly completed tested task or a reduction in unresolved gaps
  verified by a changed check result. Also count the first reproducible
  failure for a distinct in-scope gap with a new follow-up task, once per
  gap per approval. Identify a gap by the pair of expected behavior and
  reproducible observed failure, without requiring root-cause diagnosis.
  Test renames, repeated failures, bookkeeping, ledger-only edits and
  task additions without that evidence never count as progress.
- **FR-007**: On resume and before handoff, check base freshness. Integrate
  only for conflicts, affected dependencies, required freshness or final
  policy. Revalidate affected work before proceeding. Session end alone
  MUST NOT trigger integration.
- **FR-008**: Resume from the last confirmed remote checkpoint. On failed
  or ambiguous publication, stop accumulating work and reconcile against
  the remote branch before retrying or replaying. Never force a push.
  Respect manual takeover, reject stale writers and allow at most one
  continuation per handoff.
- **FR-009**: Keep the compact **Field / Status** summary. **Next** MUST
  show the next actor and, when stopped, one precise stop reason. Follow
  it with the expanded **Gate / State / Notes** table showing the last
  published task (or none), remaining work, replay bound and available
  budget. Preserve status icons and loop counts. Unknown facts MUST NOT
  appear as successful publication, zero remaining work or permission to proceed.
- **FR-010**: Compare the same workload before and after. Report commits,
  pushes, sessions, replayed tasks and stop reasons separately. Include
  Actions runs, runner minutes and restarts per completed task where measured;
  label unavailable evidence rather than inferring pushes from commit counts.
- **FR-011**: At resume, before each action and before an automatic restart,
  verify the live PR, head and base revisions, approved revision and scope,
  writer, run and attempt, trusted restart history and actual applicable
  check results together using existing GitHub and Git evidence. Derive
  dependency impact from the approved plan and changes between identified
  revisions. Ambiguous scope, stale results or changes during observation
  mean unknown, not permission. Keep the per-tool timer local and offline.
- **FR-012**: Missing capacity MUST stop automatic continuation with the
  exact missing input. It MUST NOT prevent ordinary status, publication of
  completed work that meets all other publication safeguards, or manual
  inspection and reconciliation. None grants admission, resets limits or
  bypasses preflight for new work.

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
- **SC-004**: Local and cloud decisions agree for every Story 3 case.
  A productive sequence with sufficient capacity permits 16 automatic
  restarts and rejects the seventeenth. Repeated gaps or ledger-only
  changes alone permit zero restarts. Each stop identifies one reason
  and next actor in Next, with recovery details visible in the gate table.
- **SC-005**: Resume and handoff trials produce zero merges solely for
  session boundaries and repeat affected checks for every required integration.
- **SC-006**: The installed commands agree on verified facts at resume,
  before work and in status. Across absent, stale, untrusted, conflicting
  and exhausted evidence trials, grant zero unsafe admissions; report the
  specific blocker and retain every independently confirmed checkpoint.
  Missing telemetry alone blocks zero otherwise safe saves. Per-tool
  timing requires zero network requests.

## Assumptions

- The updated issue supersedes the opt-in pilot. Immediate per-task pushes
  are the comparison baseline and safety fallback, not a second policy.
- Existing dispatch eligibility and completion-race protections remain in
  force. Task quality (#156), completion coordination (#164) and queue
  efficiency (#170) are separate work. No new infrastructure or credentials.
- Use #201 measurements when available, without blocking replay on them.
  Identify concurrent changes from #205 and #206 when interpreting comparisons.
