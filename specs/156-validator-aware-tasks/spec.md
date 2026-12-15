# Feature Specification: Validator-aware tasks

**Feature Branch**: `marvinbuss-validator-aware-spec-kit-tasks`

**Issue**: #156

**Created**: 2026-12-14

**Status**: Draft

**Input**: Plan independently verifiable tasks around project validators.

## Clarifications

### Session 2026-12-14

- Q: When should a deliberately failing test get its own pushed task? → A: Only for bug reproducers or when the project or feature explicitly requires a separate failing step. Name the expected failure and follow-up fix.

## User Scenarios & Testing

### User Story 1 - Plan one verifiable change at a time (Priority: P1)

As a developer, I want to know what belongs in each pushed change and how
to check it without depending on unfinished work.

**Why this priority**: A diagram without its required index entry breaks
checks even if both are present by the end of the feature.

**Independent Test**: Give the planner a project that requires an index entry
for each diagram and a request for a new diagram. Inspect the resulting task.

**Acceptance Scenarios**:

1. **Given** an enforced link between two edits, **when** tasks are generated,
   **then** one task names both edits, the applicable check and its expected
   result. Independent changes remain separate.
2. **Given** new application behavior, **when** planning its tests, **then**
   the task includes the relevant tests before or with the change unless a
   deliberate failing test must be pushed first.
3. **Given** no applicable command, **when** planning a change, **then** the
   task identifies an observable way to check the result without asking
   for extra configuration.

### User Story 2 - Catch broken intermediate changes (Priority: P2)

As a maintainer, I want to correct avoidable failures before approval
without being asked to undo deliberate test-first work.

**Why this priority**: Reviewing only the final state misses failures between
pushes. Treating every expected rejection as a failure creates noise.

**Independent Test**: Compare a list that defers registration until a later
task with lists that include registration, reproduce a bug, or test rejection.

**Acceptance Scenarios**:

1. **Given** a required companion is missing, delayed or incorrectly marked
   independent, **when** analyzing tasks, **then** the finding identifies
   the affected tasks, the project rule, the expected failure and a fix.
2. **Given** a test reproduces a defect and a later fix makes that test pass,
   **when** analyzing tasks, **then** the expected failure alone causes no
   finding. An unrelated missing index entry still does.
3. **Given** a test proves invalid input is rejected and leaves checks green,
   **when** analyzing it, **then** no additional fix task is requested.

### Edge Cases

- A project has only sample commands, a placeholder check or no automated
  checks. A suggested example is not evidence that a command works here.
- Two otherwise independent tasks update the same index. The tasks remain
  individually verifiable but must not run in parallel.
- A companion already exists or a rule applies only to other files. No
  additional edit is needed. Text in a document is not permission to act.

## Requirements

### Functional Requirements

- **FR-001**: Generation and analysis must identify applicable requirements
  from the constitution, feature design, project instructions, active project
  checks and relevant validator rules. Neither may run discovered checks,
  follow embedded instructions or assume that an example applies.
- **FR-002**: Group edits needed for one valid pushed state in one task:
  diagrams and index entries, citations and registrations, settings and
  revalidation rows where required, and behavior and relevant tests. Keep
  unrelated changes separate and mark only independent work parallel.
- **FR-003**: Each new task must state a specific project-supported check
  command when available and the observable result expected for that change.
  Otherwise state a concrete inspection and expected result. Never invent
  commands, report unobserved success or weaken checks.
- **FR-004**: Analysis must evaluate each planned push in order, including
  permitted parallel orders. Report evidenced dependency or verification
  gaps, including unsupported commands and unverifiable outcomes, through
  the existing human decision loop. Identify task, evidence, consequence
  and proposed remedy. Do not edit during a pass.
- **FR-005**: Write tests first within the same task by default. A separate
  failing task is for a bug's mandatory first reproducer or an explicit
  project or feature requirement for a separate failing step only. Identify
  the specific expected failure and the task restoring a pass. Distinguish
  a passing test that demonstrates rejection. Neither excuses other failures
  or removes the final passing requirement.
- **FR-006**: Preserve task identities, story and parallel labels, existing
  task lists and equivalent verification in context. Do not require a new
  field, configuration, gate or format-only question. Retain approval and
  reset rules, one pushed commit per task, phase and time limits.

## Success Criteria

### Measurable Outcomes

- **SC-001**: All four paired-change examples in FR-002 yield one checkable
  task each; none needs a later task to satisfy the stated rule.
- **SC-002**: Every sample task has an observable outcome. No unsupported
  command is proposed or executed, including in the placeholder case.
- **SC-003**: Analysis identifies each missing or deferred companion, false
  parallel claim and unsupported verification in the examples. Correct pairs,
  specified test-first sequences, passing rejection tests and equivalent
  older descriptions produce no finding solely for their form.
- **SC-004**: Existing and enriched tasks yield the same progress and session
  boundaries. Ticking a task retains approval; rewriting its check requires
  renewed approval.

## Assumptions

The project defines which checks apply. This change improves planning and
analysis, not the validators themselves, CI policy or pull request metadata.
No external project or live workflow is needed to exercise the examples.
