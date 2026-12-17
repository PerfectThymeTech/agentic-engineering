# Feature Specification: Bounded SDD checkpoints and continuation

**Feature Branch**: `copilot/feature-batch-sdd-pushes`

**Issue**: #176

**Created**: 2026-12-17

**Status**: Draft

**Input**: Batch SDD pushes across approved phases for checkpoint work.
Keep its automatic continuation blocked under
[#228](https://github.com/PerfectThymeTech/agentic-engineering/issues/228)
without changing existing restarts for unaffected work.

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

Maintainer direction following the conflict repair at `007dc7f`:

- Q: Must checkpoint delivery wait for a live continuation provider? → A: No. Separate checkpoint work from automatic continuation; keep execution paused pending review. The earlier restart and capacity decisions remain constraints, not permission to restart.

### Session 2026-12-18

- Q: Which work must stop pending native evidence? → A: [Q1 B on PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7823904862) at `edcc7555480f06172e33f24d9d19f1aaad3b94c2` limits the stop to the checkpoint path. Preserve ordinary implementation and convergence restarts under existing controls. Never retry a failed checkpoint decision as ordinary work. This is not implementation approval.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Protect completed work in bounded batches (Priority: P1)

An authorized writer publishes several individually tested tasks together.
A successful push protects the work without ending or authorizing a session.

**Why this priority**: Small phases should not require repeated starts or
one branch update for every task.

**Independent Test**: Replay three phases of four, eleven and two tasks,
then one in-scope convergence follow-up. Give each task one minute, with
passing checks and no other mandatory publication events. Supply the same
already authorized task sequence to both comparisons. This offline test
measures publication, not the ability to obtain permission for another task.

**Acceptance Scenarios**:

1. **Given** the first phase, **When** tasks 1–4 finish, **Then** tasks 1–3
   publish together and task 4 publishes at phase end. The checkpoint
   policy imposes no restart before an independently authorized task 5.
2. **Given** the eleven-task phase, **When** its tenth task finishes,
   **Then** checkpointing requires no restart before the eleventh task,
   final phase or approved follow-up. A separate work stop still wins.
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

**Independent Test**: Compare a confirmed checkpoint with a pending batch,
an exhausted budget and a human hold. None may request another session.

**Acceptance Scenarios**:

1. **Given** checkpoint work, an enabled continuation setting and open
   tasks, **When** a checkpoint is confirmed, **Then** no automatic restart
   is scheduled or requested, even for the first handoff. No allowance is spent.
2. **Given** a stall, alternating previously seen outcomes, unknown capacity,
   a hold or a scope change, **When** execution is reconsidered, **Then**
   status names one blocking reason and the next actor; no automatic work starts.
3. **Given** a newer base, **When** it affects a dependency, **Then**
   integrate it and repeat affected checks. An unrelated change alone does
   not require a merge on resume or handoff.
4. **Given** an apparently sufficient budget, **When** a person asks an agent
   to resume, **Then** the request still requires fresh work authorization.
   Neither a successful save nor a budget figure authorizes a task or pass.
5. **Given** no task completion, **When** a check first reproduces a distinct
   in-scope failure and a new follow-up task is published, **Then** retain
   the evidence without treating it as a completed task or restart request.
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
9. **Given** an unaffected approved feature, **When** implementation or
   convergence pauses, **Then** the existing restart, wait, progress and
   stop rules apply without requiring checkpoint telemetry. An eligible
   eighth restart remains possible, never a ninth.
10. **Given** a checkpoint approval, **When** a caller omits checkpoint
    options, edits the plan, repeats a failed request or returns from a
    wait with stale scope, **Then** it cannot obtain an ordinary restart.
    Ambiguous scope permits inspection only.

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

Except for the isolation requirements in FR-005, the checkpoint rules
below apply only to work assigned to the bounded checkpoint path. They
do not replace ordinary publication, execution or restart rules.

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
- **FR-004**: Checkpointing MUST NOT impose a session break at phases,
  ten-task boundaries or in-scope convergence follow-ups. Every new agent
  task or pass, including a manual resume, still requires separate positive
  preflight for approval, dependencies, validation, context, time and cost.
  Respect the five-pass convergence stop, shutdown reserve, human questions and
  holds, triage priority, independent reviews, required checks and human merge.
  Stop on changed scope and reopen the affected gates.
- **FR-005**: Determine scope before evaluating work or restart eligibility.
  An explicit bounded-checkpoint selection in the human-approved feature
  plan covers the feature's implementation and convergence, including
  follow-ups and manual resumes. This proposal selects it for #176.
  A verified ordinary plan with no such selection or conflicting history
  MUST retain existing controls, including automatic waits and restarts,
  task/pass progress rules and the eight-restart ceiling. Unavailable,
  ambiguous or changed scope MUST stop, not default to ordinary work.
  A checkpoint stop MUST NOT transfer work to the ordinary path.

  On the checkpoint path, issue zero automatic continuation requests
  and start no continuation waits pending separate review of #228. No
  new agent work without verified admission. Keep the ceiling of 16 automatic restarts
  per approval, not an entitlement. Pauses, pushes, additional tasks, duplicate
  requests and manual resumes MUST NOT renew the budget. Use live readings
  for time, context and cost wherever available. For each missing reading,
  require a preapproved per-session upper bound, verified usage and enough
  verified remaining allowance to cover it. Only trust readings actually
  exposed for the relevant session. Never treat a workflow credit limit as
  a reading or override an exhausted reading with a fallback.
- **FR-006**: Preserve progress accounting without granting admission. A
  stall, oscillation or unknown or exhausted capacity remains a stop.
  Compare confirmed results under the same approval.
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
  Respect manual takeover and reject stale or competing writers. A duplicate
  handoff MUST NOT publish twice or start a session.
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
- **FR-011**: At resume, before each action and immediately before a save,
  verify the live PR, head and base revisions, approved revision and scope,
  writer, run and attempt, trusted restart history and actual applicable
  check results together using existing GitHub and Git evidence. Derive
  dependency impact from the approved plan and changes between identified
  revisions. Ambiguous scope, stale results or changes during observation
  mean unknown, not permission. Keep the per-tool timer local and offline.
- **FR-012**: Missing capacity MUST block new agent work with the exact
  missing input. It MUST NOT prevent ordinary status, manual inspection
  and reconciliation, or a verified owner saving an already completed,
  tested, in-scope batch from a clean checkout with unchanged authority and
  no hold or triage. None grants admission, resets limits or bypasses
  preflight. Unknown ownership or failed validation permits inspection only.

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
  For unaffected implementation and convergence, match the existing
  decisions, waits, notifications and restart counts on identical inputs,
  including an eligible eighth restart and refusal of a ninth. For
  checkpoint work at zero, eight, fifteen and sixteen prior requests, even productive
  handoffs produce zero new waits, requests or reservations. Repeated
  gaps or ledger-only changes also earn no progress. Each stop identifies one reason
  and next actor in Next, with recovery details visible in the gate table.
- **SC-005**: Resume and handoff trials produce zero merges solely for
  session boundaries and repeat affected checks for every required integration.
- **SC-006**: The installed commands agree on verified facts at resume,
  before work and in status. Across absent, stale, untrusted, conflicting
  and exhausted evidence trials, grant zero unsafe admissions; report the
  specific blocker and retain every independently confirmed checkpoint.
  Without live continuation telemetry, demonstrate one otherwise safe save,
  no duplicate after lost acknowledgement, readable status and zero new
  agent actions. Across missing or conflicting scope, stale callbacks and
  failed checkpoint decisions, observe zero fallbacks to ordinary execution.
  Per-tool timing requires zero network requests.

## Assumptions

- **Delivery boundary:** #176 can be accepted on checkpoint, recovery and
  blocked-work evidence alone. No live agent admission, positive restart
  demonstration or new source of session readings is required. #228 owns
  separate proof and review of the native evidence source and positive
  admission path. Neither delivery nor approval here enables continuation.

- Immediate per-task publication remains ordinary behavior and the
  checkpoint timing fallback. It never changes a feature's execution rules.
- Existing dispatch eligibility and completion-race protections remain in
  force. Task quality (#156), completion coordination (#164) and queue
  efficiency (#170) are separate work. No new infrastructure or credentials.
- Use #201 measurements when available, without blocking replay on them.
  Identify concurrent changes from #205 and #206 when interpreting comparisons.
