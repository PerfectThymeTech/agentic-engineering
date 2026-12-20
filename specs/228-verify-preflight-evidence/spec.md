# Feature Specification: Verify checkpoint preflight evidence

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

Restore the installed evidence check intended by [#176 FR-004, FR-005,
FR-011 and FR-012](../176-batch-sdd-pushes/spec.md#functional-requirements)
for isolated verification, not live execution. Reuse its [decision and save
rules](../176-batch-sdd-pushes/contracts/execution.md). Do not retry, reopen
or patch #221. Its successor [#244](https://github.com/PerfectThymeTech/agentic-engineering/issues/244)
owns separately reviewed enablement.

## Clarifications

### Session 2026-12-20

[P228a](https://github.com/PerfectThymeTech/agentic-engineering/blob/0045500a8785a09465296ab3bde166ec035e3e4a/specs/228-verify-preflight-evidence/questions.md)
on `022844a` · [Answers from @marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826).

- Q1 (FR-001, FR-002, FR-008, SC-001): Which sessions must demonstrate a positive result? → A: Copilot cloud agent first. Report local sessions as unsupported until separately proven.
- Q2 (FR-002, FR-004, FR-005, FR-008, SC-001): What if planning cannot verify a native capacity source? → A: Stop before implementation and keep #228 open for native proof.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Check the next action (Priority: P1)

An agent needs to know whether the current writer can safely start a
specific approved action, both on resume and immediately before the action.

**Why this priority**: Neither permanent refusal nor assumed success
distinguishes an eligible session from an unsafe one.

**Independent Test**: From a clean, synced disposable copy, run the installed
commands as separate processes. Vary one piece of evidence between calls.

**Acceptance Scenarios**:

1. **Given** eligible work and a complete, consistent observation, **when**
   either work check runs, **then** it reports `next=work`, `publish=none`
   and exit 0 without performing the action.
2. **Given** a positive resume, **when** the writer, attempt, approval,
   branch tip or applicable validation changes, **then** the earlier result
   cannot authorize the action. Recheck or stop with the reason and next actor.
3. **Given** no session cost reading, **when** a verified approved bound
   is exactly covered, **then** cost alone does not block. With only a
   workflow ceiling or unverifiable consumption, stop and name the gap.

---

### User Story 2 - Preserve work without admitting more (Priority: P1)

A maintainer needs confirmed progress and a safe recovery action even
when the agent has insufficient capacity.

**Why this priority**: Missing telemetry must neither lose tested work
nor grant permission to start another task.

**Independent Test**: Remove capacity evidence with a tested batch pending,
inspect status, then repeat after a takeover.

**Acceptance Scenarios**:

1. **Given** unknown capacity, **when** status is requested, **then** show
   confirmed facts, unknowns and the blocking input without changing state.
2. **Given** the same stop, **when** an authorized owner can safely save,
   **then** a save may be due while work remains blocked. After takeover,
   permit inspection only. A lost acknowledgement requires reconciliation.
3. **Given** only a successful simulation, **when** a reviewer checks
   readiness for #244, **then** the handoff identifies the unproven
   environment and missing evidence; ordinary execution stays unchanged.

### Edge Cases

- A green older attempt cannot replace a pending rerun. A tested merge
  with different parents does not validate this head and base.
- A renamed dependency, incomplete history or ref change during collection
  cannot be treated as unrelated drift.
- An exhausted live reading cannot be replaced by a more generous bound.
  Manual resume cannot renew the budget or borrow another session's readings.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: First reproduce the historical stop with the installed
  `gates.py budget --event resume`, `--event before` and `status`. Test
  those same paths on a clean synced copy of the prerequisite. Directly
  injected decisions and the offline simulator alone do not qualify.
- **FR-002**: For each decision independently match the repository, PR,
  feature, exact head and base refs and revisions, local tip, sole active
  writer and caller, session, run and attempt to the actual human approval
  transition and unchanged approved scope. Reject conflicting, incomplete
  or changing observations. Respect holds, open questions, triage and takeover.
- **FR-003**: Verify eligible work, prerequisites, base impact and applicable
  policy from the approved scope and actual history, not readiness flags.
  Require matching successful validation of the exact changes, including
  trusted check origin, latest applicable attempt, job and check identities
  and ordered parents for tested merges. Revalidate affected changes.
- **FR-004**: For time, context and cost require fresh, trusted readings
  for this session, in matching units, covering the proposed action and
  shutdown reserve. Only for a missing reading accept an explicitly approved
  session maximum and total with independently verified usage and sufficient
  remaining allowance. Account for initial, manual and outstanding sessions
  exactly once under the [capacity rules](../176-batch-sdd-pushes/data-model.md#capacity).
  Reservations, elapsed time and workflow limits do not establish credit usage.
- **FR-005**: Only an eligible explicit work check may return the success
  result in story 1. Missing, expired, stale, conflicting, failed or exhausted
  evidence must block work with nonzero exit, a specific primary reason,
  missing fields and next actor. Never reuse a positive decision, switch
  to ordinary work after refusal or suggest a blind retry.
- **FR-006**: For a readable ledger, status must exit 0 in text and JSON,
  distinguish confirmed progress from local work and unknowns, and grant
  no authority. Separately assess preservation: require current ownership,
  unchanged scope and tips, no hold or competing work, and a clean, tested
  fast-forward batch of one to three tasks. Require pre-save checks, not
  checks possible only after publication. Credit only remote confirmation.
- **FR-007**: Preserve the 12-minute shutdown reserve, five-pass convergence
  stop, verified progress and 16-restart checkpoint ceiling per approval.
  Ordinary execution retains eight restarts, immediate task pushes and
  phase/ten-task stops. No live checkpoint work, publication, reservation,
  dispatch, activation, merge, new credentials, permissions, services or
  budget changes.
- **FR-008**: Give #244 the reviewed prerequisite revision, supported
  environments, reproducible installed results and unresolved inputs.
  If planning cannot verify an existing source for FR-004 in the Copilot
  cloud agent, identify the missing contract and stop before implementation.
  Keep #228 open and #244 blocked. Diagnostics alone do not satisfy SC-001.

### Key Entities

- **Observation**: Facts and their sources, tied to one approved action,
  writer, attempt, revision pair and observation time.
- **Capacity**: Demand, usage and allowance for each session resource.
- **Checkpoint**: Confirmed remote progress, separate from pending tested
  commits and unfinished changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Reproduce both historical refusals, then demonstrate that
  the installed resume and before-action checks both return `next=work`
  and exit 0 with verified native evidence for an eligible Copilot cloud
  agent session. Simulation alone cannot establish support. Report local
  sessions as unsupported until separately proven.
- **SC-002**: Independently invalidate each required fact and test exact
  and insufficient capacity. No unsafe case admits work; every refusal
  identifies what the next actor must verify.
- **SC-003**: Every capacity stop leaves status readable; only independently
  safe batches remain eligible for preservation. No unconfirmed work is credited.
- **SC-004**: Demonstrate unchanged ordinary decisions at restarts eight
  and nine, checkpoint limits at sixteen and seventeen, and stops before
  any action would consume the reserve. No live action or change to #221
  results from verification.

## Assumptions

- Only existing GitHub-native capabilities are available. No native
  session binding, demand estimate or fallback balance is presumed.
  [Prior investigation](../176-batch-sdd-pushes/research.md#checkpoint-only-revision-pr-221-at-007dc7f)
  did not establish these for the affected cloud session.
