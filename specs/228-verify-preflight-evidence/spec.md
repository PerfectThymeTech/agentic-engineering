# Feature Specification: Recover ordinary cloud work from verified checkpoints

**Feature Branch**: `copilot/fix-preflight-dependency`

**Issue**: #228

**Created**: 2026-12-20

**Status**: Draft

**Input**: [Break the execution preflight dependency on #221](https://github.com/PerfectThymeTech/agentic-engineering/issues/228)

At [b464af4](https://github.com/PerfectThymeTech/agentic-engineering/blob/b464af46c2172813fee0ea525649911cbb520df0/specs/176-batch-sdd-pushes/tasks.md#L102-L104),
T014 required evidence the installed command would not receive until T017.
[PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221)
subsequently merged as `332def3` with **only an offline checkpoint candidate**.
Ordinary SDD builds this prerequisite on post-merge `main`; it must not
depend on passing the checkpoint preflight it is building.

Restore the separation between ordinary work and advanced admission in
[#176 FR-005 and FR-012](../176-batch-sdd-pushes/spec.md#functional-requirements).
Make the existing immediate task pushes verifiable on interruption and
resume. Do not retry or patch #221. The [native evidence gap](research.md#missing-contract)
remains open for advanced continuation and [#244](https://github.com/PerfectThymeTech/agentic-engineering/issues/244)
remains a separate reviewed activation decision. Per [Q6](#session-2026-12-21),
this feature ends at installed ordinary recovery with inspection-only host
checks. Live host integration is out of scope and waits for verified
native publisher identity; advanced continuation also needs native capacity
evidence. Both are [activation prerequisites](research.md#activation-prerequisites).

## Clarifications

### Session 2026-12-20

[P228a](https://github.com/PerfectThymeTech/agentic-engineering/blob/0045500a8785a09465296ab3bde166ec035e3e4a/specs/228-verify-preflight-evidence/questions.md)
on `022844a` · [Answers from @marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826).

- Q1 (FR-001, FR-002, FR-008, SC-001): Which sessions must demonstrate a positive result? → A: Copilot cloud agent first. Report local sessions as unsupported until separately proven.
- Q2 (original FR-004, FR-008, SC-001): What if planning cannot verify a native capacity source? → A: Stop before implementation and keep #228 open for native proof. **Partly superseded below.**

### Session 2026-12-21

- Q1 retained; Q2 revised (FR-001–009, SC-001–005): [@marvinbuss on `f816f79`](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897262109) removed the native capacity prerequisite **only for ordinary checkpoint reliability**. Cloud first; advisory readings grant no authority. Advanced continuation still requires native proof. This changes the premise, not the available evidence, and is not implementation approval.
- Q6 (FR-001, FR-002, FR-008, FR-010, SC-006): Which existing GitHub-native source lets the publisher verify its own Copilot task and session against the current run, attempt and job? → [@marvinbuss on `f4b9ab5`](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7909383776) cited no source and reopened the design. Separate the completed ordinary recovery and inspection-only host behavior from live host integration. Track verified native publisher identity as a separate activation prerequisite. Preserve all mandatory checks and keep activation disabled. This records a scope decision, not evidence of a binding or implementation approval.

### Session 2026-12-23

- D1 (FR-003, FR-005, US2, SC-003): How is a historical base integration verified, given that ordinary rules let agents resolve conflicts? → B: [@marvinbuss on `e24ecc3`](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7994366926), answering the [options](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7994272057) raised by a Copilot review of `ordinary.py`. When a clean merge of the two parents exists, require exactly its result. A merge with any other content is an unexplained advance. When the parents conflict, stop for maintainer reconciliation with a clear reason; neither accept the resolution nor declare it invalid. Preserve proven prior progress without crediting the unverified advance. The ordinary conflict rule is unchanged, and this is not implementation approval.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep ordinary work bounded (Priority: P1)

An agent needs to know whether the current writer can safely start a
specific approved action, both on resume and immediately before the action.

**Why this priority**: Optional measurements must neither block ordinary
delivery nor relax a safety stop.

**Independent Test**: From a clean, synced disposable copy, run the installed
commands as separate processes. Vary one piece of evidence between calls.

**Acceptance Scenarios**:

1. **Given** eligible ordinary work, **when** context and credit readings
   are absent, **then** resume and before-action checks retain exactly the
   ordinary scope and never report advanced admission.
2. **Given** a positive resume, **when** the writer, attempt, approval,
   branch tip or applicable validation changes, **then** the earlier result
   cannot authorize the action. Recheck or stop with the reason and next actor.
3. **Given** a refusal, exhausted budget, failed check or human stop,
   **when** optional readings are missing or favorable, **then** no work
   starts and no fallback retries the refused action.

---

### User Story 2 - Resume once from confirmed progress (Priority: P1)

A maintainer needs confirmed progress and a safe recovery action even
when the agent has insufficient capacity.

**Why this priority**: A lost response is not evidence that a push failed.

**Independent Test**: Interrupt before and after a single task push, discard
the checkout and resume from the remote. Repeat after a takeover.

**Acceptance Scenarios**:

1. **Given** remote inclusion but a lost acknowledgement, **when** resuming,
   **then** skip the confirmed task and do not republish it.
2. **Given** an unchanged remote without that task, **when** ownership is
   reverified, **then** preserve a surviving tested commit once or resume
   the open task if lost. Never credit a local checkbox alone.
3. **Given** conflicting tips, two writers or a takeover, **when** resuming,
   **then** stop without writing and report the confirmed facts and uncertainty.
4. **Given** a base integration in history after confirmed work, **when**
   resuming, **then** accept the exact clean merge. For extra content or a
   conflict, stop without writing and name the maintainer. Keep the prior
   confirmed tasks and credit nothing introduced from that merge on.

### User Story 3 - Measure recovery (Priority: P2)

Maintainers need to distinguish reliability from resource savings.

**Why this priority**: Fewer recorded jobs may just mean missing data.

**Independent Test**: Compare identical bounded workloads with and without
interruption using recorded or synthetic timestamps marked as such.

**Acceptance Scenarios**:

1. **Given** overlapping jobs and a restart, **when** reporting outcomes,
   **then** count distinct confirmed tasks, actual restarts, elapsed time
   and summed runner time separately.
2. **Given** missing observations, **when** reviewing the comparison,
   **then** distinguish unavailable values from measured zeros and make
   no claim of live savings or advanced readiness.

### Edge Cases

- A green older attempt cannot replace a pending rerun. A tested merge
  with different parents does not validate this head and base.
- A base integration in history counts only as its exact clean merge. Extra
  content under a clean merge is an unexplained advance. A conflicted
  integration needs maintainer reconciliation ([D1](#session-2026-12-23)).
- A renamed dependency, incomplete history or ref change during collection
  cannot be treated as unrelated drift.
- An exhausted live reading cannot be replaced by a more generous bound.
  Manual resume cannot renew the budget or borrow another session's readings.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Exercise the installed ordinary resume, before-action,
  publication confirmation and status paths on a clean synced disposable
  copy for Copilot cloud agent. Contrast the [historical refusal](gates.md#history).
  Direct calls and #176's offline candidate alone do not qualify. Local
  sessions remain outside the supported checkpoint scope. Live cloud
  acceptance is outside this feature (FR-010).
- **FR-002**: For each decision independently match the repository, PR,
  feature, exact head and base refs and revisions, local tip, sole active
  writer and caller, session, run and attempt to the actual human approval
  transition and unchanged approved scope. Reject conflicting, incomplete
  or changing observations. Respect holds, open questions, triage and takeover.
  Without verified native publisher identity (FR-010), permit inspection only.
- **FR-003**: Verify eligible work, prerequisites, base impact and applicable
  policy from the approved scope and actual history, not readiness flags.
  Require matching successful validation of the exact changes, including
  trusted check origin, latest applicable attempt, job and check identities
  and ordered parents for tested merges. Revalidate affected changes.
- **FR-004**: Ordinary work requires the existing time check, not context
  or credit balances, verified usage, or next-action cost prediction.
  Optional readings are advisory. Missing or stale readings remain unknown;
  neither they nor favorable readings can extend work or override known
  exhaustion, a refusal, or any mandatory control.
- **FR-005**: Immediately publish one tested commit with its task tick
  per task. Before another action confirm inclusion on the intended remote
  branch and reconcile the approved task history. Never batch tasks,
  force a push, repeat confirmed work or count a duplicate wake-up.
  On uncertainty stop with a reason and next actor. Explicitly reopened
  work uses the same ID and requires fresh verification. A base
  integration in history must parent the previous branch commit and a
  base commit, change no task, and have exactly the clean merge result
  when one exists. Stop on other content, and stop for maintainer
  reconciliation on a conflicted integration ([D1](#session-2026-12-23)).
  Keep progress confirmed before it; credit nothing from it onward.
- **FR-006**: For a readable ledger, status must exit 0 in text and JSON,
  distinguish confirmed, pending, unfinished and unknown work and grant
  no authority. A shutdown pause may preserve already tested work only
  with current authorization, unchanged tips, clean tree and passing
  pre-save checks. Checks possible only after publication still apply
  at their normal gates. Uncertain ownership or validation permits inspection only.
- **FR-007**: Preserve one implementation phase and at most ten tasks per
  session, the 12-minute shutdown reserve, five-pass convergence stop,
  existing progress rules, at most eight automatic restarts per approval,
  platform and workflow credit limits, human decisions, required checks,
  independent reviews and human merge. No new permissions, credentials,
  service, budget changes, live experiments, dispatch or activation.
- **FR-008**: Keep advanced continuation disabled. Never return advanced
  `next=work` for an ordinary checkpoint or retry a refusal under another
  policy. Document the [remaining evidence requirements](research.md#missing-contract)
  and separate #244 review. Neither ordinary success nor the offline
  16-restart model grants advanced authority.
- **FR-009**: For the same approved workload report unique confirmed
  completions, actual session restarts separately from requests, elapsed
  seconds and runner-seconds, with observation coverage and origin.
  Incomplete data cannot justify a zero or an efficiency claim.
- **FR-010**: Deliver the host checks without live host integration. With
  no verified native publisher identity, host resume, before-action and
  save return `stop`, a reason and the maintainer as next actor, even
  when the installed check succeeds. Recorded bindings exercise the
  matching path in tests only. Record verified native publisher identity
  (the publisher's own Copilot task and session bound to the repository,
  PR, branch, launch revision, run, attempt and job) as an activation
  prerequisite separate from this feature and from the advanced evidence
  contract. Do not wire a provider or claim cloud acceptance.

### Key Entities

- **Observation**: Facts and their sources, tied to one approved action,
  writer, attempt, revision pair and observation time.
- **Session**: One writer and attempt, bounded by ordinary controls;
  optional measurements are distinct from enforced limits.
- **Checkpoint**: Confirmed remote progress, separate from pending tested
  commits and unfinished changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With optional telemetry absent, stale or available, both
  installed ordinary checks retain identical eligible scope. Zero advanced
  admissions, live dispatches or policy switches.
- **SC-002**: Independently invalidate each mandatory input, including
  ownership, approval, applicable checks and enforced limits. Zero unsafe
  writes or new tasks; each stop names a cause and next actor.
- **SC-003**: Across interruptions before push, after remote acceptance,
  after checkout loss and during takeover, credit no unconfirmed work,
  repeat no confirmed task and allow at most one unconfirmed task at risk.
  Readable status remains available in every case.
- **SC-004**: Permit an otherwise eligible eighth automatic restart, never
  a ninth. Stop at phase end, ten tasks, below 12 minutes or after five
  nonconverging passes. A new session gets its normal scope and timer;
  manual resume cannot reset restart or convergence counts.
- **SC-005**: On the 18-task comparison (phases of 4, 11, 2 and one
  follow-up), confirm 18 distinct tasks in five uninterrupted ordinary
  sessions (four restarts). A single mid-phase interruption after the first
  task of the four-task phase adds one restart, not a duplicate completion.
  Report both durations for each run or mark them unavailable. Two concurrent
  ten-second jobs spanning the full window yield ten elapsed and twenty
  runner-seconds, not twenty elapsed.
- **SC-006**: Without a verified native publisher identity, every host
  resume, before-action and save check allows inspection only, with a
  reason and next actor. Zero tasks started, saves recommended,
  publications or activations; status stays readable. The handoff lists
  both open activation prerequisites: verified native publisher identity
  and advanced capacity evidence.

## Assumptions

- Only existing GitHub-native capabilities are available. No native
  session binding, demand estimate or fallback balance is presumed.
  [Prior investigation](../176-batch-sdd-pushes/research.md#checkpoint-only-revision-pr-221-at-007dc7f)
  did not establish these for the affected cloud session.
- No source for the publisher's own native task and session assignment
  has been verified ([Q6](#session-2026-12-21)). The host stays
  inspection-only until a separately reviewed prerequisite supplies one.
