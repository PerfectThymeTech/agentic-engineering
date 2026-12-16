# Feature Specification: Report SDLC duration and waiting time by stage

**Feature Branch**: `copilot/feature-report-sdlc-duration`

**Issue**: #192

**Created**: 2026-12-16

**Status**: Draft

**Input**: Maintainers need to see where elapsed delivery time went for one
SDD change. The dashboard shows current work, not its history. As #170
illustrates, waiting to start and running work can take very different
amounts of time.

## Clarifications

### Session 2026-12-16

[Round 1 decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/195#issuecomment-7779906027):

- Q: How should readers see the breakdown? → A: Lead with delivery time, then a stage table by round with evidence and gaps, followed by CI attempts and agent sessions on the same time scale.
- Q: When does the final merge wait start? → A: When all required checks and review conditions for the final revision become and remain satisfied through queue entry or direct merge.
- Q: What bounds implementation? → A: First recorded start through final successful verification that no tasks remain, including pauses and follow-up work.
- Q: Which reply ends a round's wait? → A: The reply supplying the last required decision. A missing decision leaves the round incomplete.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trace one change from opening to merge (Priority: P1)

As a maintainer, I want to check each stage against its original events
so I can distinguish time awaiting a decision from time in development.

**Why this priority**: A single opening-to-merge duration hides repeated waits.

**Independent Test**: Compare a merged change with a known timeline covering
two clarification rounds, approval, implementation, two reviews with triage
and a final wait for merge.

**Acceptance Scenarios**:

1. **Given** an issue opened at 09:00, a first published specification at
   09:12 and a merge at 12:00, **When** I request the report, **Then** it
   shows 12 minutes to specification and 3 hours to delivery, with references
   to all three events.
2. **Given** two clarification waits lasting 4 and 7 minutes, **When**
   I inspect the stages, **Then** I can verify each wait separately, locate
   the approval and implementation intervals, and follow each review and
   its corresponding triage through to the final merge wait.
3. **Given** two questions posted at 09:12 with answers at 09:13 and 09:16,
   **When** both decisions are required, **Then** the round lasts 4 minutes.
   Without the second answer it remains incomplete.
4. **Given** approval at 09:30, implementation starting at 09:40, a pause and
   additional tasks verified complete at 10:30, **When** I inspect the
   implementation row, **Then** it shows 50 minutes, not 60.
5. **Given** readiness lost after an earlier success, restored at 11:35 and
   maintained through queue entry at 11:50, **When** merge happens at 12:00,
   **Then** the final wait is 25 minutes, including 10 minutes in the queue.

---

### User Story 2 - Separate queue time from execution (Priority: P1)

As a workflow operator, I want to compare CI attempts with observed agent
sessions without counting concurrent work twice.

**Why this priority**: A long wait for a short job calls for a different
investigation than a long-running job.

**Independent Test**: Use a retry, concurrent jobs and an overlapping session
with known times, plus unrelated activity on the same day.

**Acceptance Scenarios**:

1. **Given** an attempt queued at 10:00, started at 10:08 and finished at
   10:10, **When** it is retried, **Then** the first attempt still shows
   8 minutes queued and 2 minutes running, apart from the retry.
2. **Given** an attributable session from 10:05 to 10:12 and another job
   running from 10:08 to 10:09, **When** I compare them with that attempt,
   **Then** the overlap is visible and delivery time is unchanged. A nearby
   commit or unrelated session contributes no agent time.

---

### User Story 3 - Understand gaps without changing the project (Priority: P2)

As a reader with limited access, I want to know which intervals I can
verify and why others cannot be measured.

**Why this priority**: A missing timestamp could otherwise look like no wait.

**Independent Test**: Follow the documented example with read-only access,
then repeat with an inaccessible source and an unmerged pull request.

**Acceptance Scenarios**:

1. **Given** equal observed queue and start times but no finish, **When**
   I read the attempt, **Then** queue time is zero and execution is incomplete.
2. **Given** denied session access and no merge yet, **When** I run the report,
   **Then** it explains both gaps, retains supported measurements and reveals
   no private content or credentials. No GitHub or SDD state changes.

### Edge Cases

- A date-only gate entry does not establish midnight or a zero-length stage.
- A held trigger with no jobs is not a zero-second execution. A later
  dispatch needs its own evidence linking it to the change.
- A new revision can invalidate readiness. Closing without merging is not
  delivery. Duplicate records for one event must not create extra rounds.
- Conflicting links, reversed times or several plausible matches must not
  produce an arbitrary pairing or a negative duration.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: On demand, show a readable stage breakdown for one SDD issue
  and its linked pull request. Identify the change and flag missing or
  conflicting links rather than combining unrelated histories. Lead with
  opening-to-merge time or its gap. Follow with a stage table, one row per
  stage occurrence or round, showing duration or gap and evidence. Show CI
  attempts and agent sessions below it on the same time scale.
- **FR-002**: For every measured interval, identify both events, their
  timestamps with time zones and checkable source references. Show the
  elapsed difference in explicit units, including zero for equal instants.
- **FR-003**: Measure opening to first publication of the issue's specification.
  For each clarification, analysis decision and implementation approval,
  measure from the published request to the corresponding human decision.
  End a round at the reply supplying its last required decision, not the
  first partial reply or later processing. A missing decision leaves it incomplete.
- **FR-004**: Measure from the first recorded implementation start through
  final successful verification that no tasks remain. Include pauses and
  follow-up work, but exclude the time between approval and starting work.
- **FR-005**: Show each review request to submission and the linked review
  to triage outcome, retaining repeat rounds. Show the final wait from
  evidenced readiness on the merged revision to actual merge.
  Start at the point when all required checks and review conditions for
  the final revision become and remain satisfied through the successful
  queue entry or direct merge. Report a gap if that history is insufficient;
  neither today's status nor readiness for review establishes this point.
- **FR-006**: Separate queue entry to start from start to finish for each
  identified CI run or job attempt. Keep retries distinct. Do not substitute
  an earlier attempt's creation, a parent run's lifetime or a last update
  for missing attempt events.
- **FR-007**: Show agent session durations only for directly linked,
  timestamped sessions. Never infer sessions from commits, idle gaps or
  workflow duration.
- **FR-008**: Preserve concurrent intervals and identify overlaps. Measure
  total delivery only from issue opening to actual merge, never by adding
  stages, attempts or sessions. Report elapsed time, not effort or savings.
- **FR-009**: For each gap explain whether evidence is incomplete (missing
  endpoint), unavailable (absent or unreadable source), or ambiguous
  (conflicting events or uncertain attribution). Retain supported endpoints
  and independent intervals. Never fill gaps with guesses, zero or the
  current time.
- **FR-010**: Use only existing evidence accessible to the caller. Change
  no GitHub or SDD state. Keep raw conversations, logs and secrets out of
  results and diagnostics, including on invalid input or source failure.
- **FR-011**: Document usage, event boundaries, coverage limitations and
  a worked example. Include focused tests for known times, missing and
  conflicting evidence, repeated rounds, retries, concurrency and safe
  read-only behavior.

### Key Entities *(include if feature involves data)*

- **Change**: The repository, issue, linked pull request and its revisions.
- **Event**: A sourced observation tied to a change and, where applicable,
  a particular round, attempt or session.
- **Interval**: A named pair of events with its elapsed time, or a coverage
  gap explaining why a duration cannot be established.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Following the example, a maintainer can reproduce every
  displayed duration from its two references and account for both
  clarification and review rounds without reading raw conversations.
- **SC-002**: The operator can distinguish the 8-minute queue from the
  2-minute execution, find each retry and identify the 7-minute session.
  Adding these concurrent observations leaves the 3-hour delivery unchanged.
- **SC-003**: In the gap examples, every unsupported measurement has a
  reason and only the equal observed endpoints produce a numeric zero.
- **SC-004**: Successful and unsuccessful reports produce no writes to
  GitHub or SDD artifacts and expose no sensitive sample content.

## Assumptions

- Times in the examples share one date and time zone. Elapsed time includes
  nights, weekends and pauses between the chosen events.
- Historical evidence depends on retention and permissions. The report
  works independently of dashboard or optimization work. No dashboard edits,
  monitoring service, database, schedule, new instrumentation or changes
  to queue behavior are in scope.
