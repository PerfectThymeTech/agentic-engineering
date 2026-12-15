# Feature Specification: Keep implementation evidence out of approved tasks

**Feature Branch**: `copilot/fix-sdd-gates-evidence-issue`

**Issue**: #160

**Created**: 2026-12-15

**Status**: Draft

**Input**: On [copilot-north-star#53](https://github.com/PerfectThymeTech/copilot-north-star/pull/53),
T001 asked the agent to record the starting result and ID allocations beside
the task. Following that instruction changed the approved task and
[failed SDD gates](https://github.com/PerfectThymeTech/copilot-north-star/actions/runs/49434014417).
Moving the notes to the ledger preserved both the evidence and the approval.

Restores [FR-006 of #156](../156-validator-aware-tasks/spec.md#functional-requirements):
task guidance must respect approval rules while retaining the verification
instructions required by FR-003.

## Clarifications

### Session 2026-12-15

- Q: Should the profile repeat the evidence rule? → A: [No, option A](https://github.com/PerfectThymeTech/agentic-engineering/pull/162#issuecomment-7731125132). Keep `sdd-developer` unchanged and verify it points to the shared implementation instructions.
- Q: Does the rule also cover tasks created during convergence? → A: [Yes, approval changes requested](https://github.com/PerfectThymeTech/agentic-engineering/pull/162#issuecomment-7731358923). Apply it independently to every appended follow-up without rewriting earlier tasks or changing approval gates.

## User Scenarios & Testing

### User Story 1 - Approve tasks that can be followed (Priority: P1)

As a maintainer, I want both the initial task list and later follow-ups
to be executable without invalidating my approval.

**Why this priority**: The reported instruction passed both generation and analysis.

**Independent Test**: Generate a task that needs a baseline result and ID
allocations. Separately, analyze the original T001 and a corrected version,
then check a follow-up generated directly from an in-scope gap.

**Acceptance Scenarios**:

1. **Given** the baseline task, **when** tasks are generated, **then** the
   task names a safe destination for both the result and the allocations.
2. **Given** “Record the starting result and allocations beside this task,”
   **when** analyzed, **then** the finding names T001, explains the approval
   consequence and proposes a safe destination for the human to consider.
3. **Given** the same task directing both notes to the ledger history,
   **when** analyzed, **then** no evidence-location finding is raised.
4. **Given** an approved list and an in-scope gap, **when** `/speckit-converge`
   appends a follow-up without running `/speckit-tasks`, **then** the task
   may describe the check and expected outcome but must name an external
   destination for any requested observations or allocations.

### User Story 2 - Preserve evidence without reapproval (Priority: P1)

As an implementer, I want to leave reviewers the actual results without
changing the instructions they approved.

**Why this priority**: An agent may encounter an older, already approved task.

**Independent Test**: Follow the implementation guidance on the original T001
and compare the completed task with its approved text.

**Acceptance Scenarios**:

1. **Given** an approved task asking for notes underneath it, **when** the
   agent completes it, **then** it ticks the checkbox, leaves the wording
   and indented lines intact and records the notes outside the task list.
2. **Given** the same work in a follow-up session without a custom profile,
   **when** the agent records evidence, **then** the same rule applies.

### Edge Cases

- A separate results section in `tasks.md` is not a safe destination.
- An indented check and its expected outcome are valid planning instructions.
  They are not an invitation to append the observed result after approval.

## Requirements

### Functional Requirements

- **FR-001**: `/speckit-tasks` and `/speckit-converge` must each name a safe
  destination whenever a new task requires recording observed results,
  allocations or other implementation evidence:
  ledger history (`gates.py log`), the feature's `research.md` or the pull
  request. Never direct evidence beside, under or anywhere else in `tasks.md`.
- **FR-002**: `/speckit-analyze` must flag explicit and implied directions to
  write evidence in the task list through the existing human findings loop.
  Distinguish those directions from planned checks and safe destinations.
- **FR-003**: The shared Copilot implementation instructions and the tasks,
  converge and implement presets must state the rule and alternatives in FR-001.
  Apply the rule even when an older approved task says otherwise. Verify
  that the unchanged `sdd-developer` profile points to the shared instructions
  used by follow-up sessions.
- **FR-004**: Preserve the [stage 5 approval rules](../../docs/process.md).
  Ticks and new tasks remain allowed. Rewording an approved task, including
  adding an indented note, still requires renewed approval. Convergence
  only appends new phases for in-scope gaps. A clean pass leaves the list
  untouched; a scope change reopens the design gates.

## Success Criteria

### Measurable Outcomes

- **SC-001**: All generated tasks in the baseline and allocation examples
  name a safe destination; none requests evidence in the task list.
- **SC-002**: Analysis flags all three unsafe cases (beside, underneath,
  separate results section) and none of the three safe destinations or
  the planned check alone.
- **SC-003**: In both initial and follow-up sessions, reviewers can find both
  notes, the only change to T001 is its tick and no approval is reopened.
- **SC-004**: In the independent convergence example, the follow-up names a
  safe destination for both observations, retains its planned check and
  expected outcome, and leaves all prior tasks and approval intact. A
  subsequent clean pass produces no task-list diff.

## Assumptions

- The existing evidence destinations and approval check suffice. No change
  to the gate, past task lists or the presentation of PR summaries (#155)
  is in scope.
