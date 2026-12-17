# Feature Specification: Measure Actions queue delay, runner time and SDD handoff latency

**Feature Branch**: `copilot/feature-measure-actions-queue-delay`

**Issue**: #201

**Created**: 2026-12-17

**Status**: Draft

**Input**: In the sample in #201, 13 executed sweep jobs had a median
pickup delay of 684 seconds and a median execution time of 7 seconds.
Maintainers need to distinguish these intervals from intentional waits and
compare similar workloads. The sample establishes neither cause nor savings.

## Clarifications

### Session 2026-12-17

[Round 1 decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/208#issuecomment-7791475944):

- Q: What should readers see first? → A: A side-by-side Markdown summary with sample sizes and gaps, then grouped details and outlier links.
- Q: Which handoffs should be timed? → A: Review submission to dispatch and to published triage outcome; paused session end to posted continuation request and to next session start.
- Q: Which window owns work crossing a cutoff? → A: Use original run creation for jobs and retries and the triggering event for handoffs. Include later evidence through observation time and flag spillover.
- Q: What proves a missed handoff? → A: Only an explicit final record that the eligible request went unfulfilled. Otherwise report outstanding or unknown.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Locate a delay (Priority: P1)

As a maintainer, I want to see which jobs ran and where time passed
between run creation and completion in a selected repository and window.

**Why this priority**: A long run can contain a short job or no job at all.

**Independent Test**: Inspect a two-stage sweep, a retry and two differently
titled review waiters against a fixed history of job events.

**Acceptance Scenarios**:

1. **Given** a run created at second 0 and a second job created at 12,
   started at 42 and finished at 50, **When** the workflow started at 2,
   **Then** the job shows 12 seconds to creation, 30 to pickup and 8 of
   execution. A documented 5-second wait is part of the 8, not extra time.
2. **Given** two waiter titles for the same workflow and a retry of one
   run, **When** I group by workflow, **Then** I see two created runs,
   with the retry distinct and waiters distinguishable from ordinary sweeps.
3. **Given** a held run without jobs, a skipped job, a queued job and a job
   cancelled before pickup, **When** I inspect counts, **Then** each is
   accounted for separately and none contributes an execution sample.
4. **Given** adjacent windows divided at 11:00 and observation at 11:10,
   **When** a 10:59 run retries at 11:02 and a 10:59 review leads to
   dispatch at 11:03, **Then** both follow-ups appear only in the earlier
   window, marked as spillover. A run created at 11:00 belongs to the
   later window. A finish at 11:11 is not yet observable.

---

### User Story 2 - Check that work reached the next stage (Priority: P1)

As a maintainer, I want to distinguish an action from a check that found
nothing to do, a repeated action or an unresolved request.

**Why this priority**: Fewer jobs could also mean lost work.

**Independent Test**: Compare linked events and actions with duplicate
deliveries, unrelated actions on the same revision and incomplete history.

**Acceptance Scenarios**:

1. **Given** an eligible review submitted at 10:00, linked dispatch at
   10:03 and published outcome at 10:08, **When** the dispatch appears
   first and the review arrives twice, **Then** I see one request with
   separate delays of 180 and 480 seconds, not a duplicate action.
2. **Given** two distinct actions satisfying the same single request,
   **When** both links are proven, **Then** I see the extra action as a
   duplicate. A new request on the same revision is not a duplicate.
3. **Given** an explicit no-op, a successful run with no outcome evidence
   and a request with incomplete follow-up, **When** I inspect outcomes,
   **Then** only the first is a known no-op and none proves a miss.
4. **Given** an eligible pause at 12:00, a continuation request posted at
   12:01 and the linked session starting at 12:05, **When** I compare the
   delays, **Then** I see 60 and 300 seconds. With the start inaccessible,
   the 60 seconds remain and only the start measurement has a gap.
5. **Given** two eligible requests without observed actions, **When** only
   one has an explicit final record of nonfulfillment, **Then** only that
   one counts as missed, even after the window ends.

---

### User Story 3 - Compare before and after (Priority: P1)

As a maintainer, I want to compare similar work in two windows before
deciding whether to keep or revert an optimization.

**Why this priority**: Raw totals can drop simply because fewer pushes occurred.

**Independent Test**: Follow the documented example twice with the same
evidence, then repeat without access to one source.

**Acceptance Scenarios**:

1. **Given** 12 jobs for 4 pushes before and 6 for 2 after, **When** I
   compare equivalent jobs, **Then** the opening table shows 3 jobs per
   push on both sides, with grouped details and outliers below. Missing
   review counts do not affect that result or imply zero jobs per review.
2. **Given** one inaccessible page of jobs, **When** I compare windows,
   **Then** the affected results are marked partial, not a verified decrease.
   Neither the successful nor the partial report changes repository state.

### Edge Cases

- An empty window differs from an unreadable window. A zero denominator
  does not yield a rate. Reject invalid or reversed windows.
- Equal observed endpoints give zero. Missing, conflicting or reversed
  endpoints do not supply a duration. A running job may have a known pickup.
- Cancellation after a verified start retains measured execution. A
  cancellation timestamp alone cannot establish pickup.
- Parallel jobs running from seconds 0–10 and 5–15 consume 20 runner-seconds
  but span only 15 seconds. Overlapping waits in one job count only once.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: On demand, report one repository over one time window or
  compare two. State UTC bounds (start inclusive, end exclusive), observation
  time, inclusion rule and coverage. Assign jobs and retries by original run
  creation and handoffs by triggering event. Include linked evidence through
  observation time, flagging observations at or beyond the window end.
- **FR-002**: Group by stable workflow identity, trigger event, job and
  attempt, not changing run titles. Include ordinary and waiting variants.
  Count distinct created runs once across jobs, retries and pages. Preserve
  distinct attempts and jobs even when names repeat.
- **FR-003**: Separate created runs, jobs that actually started, cancellations
  before and after start, skips, holds and outstanding work (queued or
  running). Label run versus job counts and any overlap. Do not infer a
  hold from zero jobs or a start from a run status.
- **FR-004**: Measure run creation to job creation, job creation to actual
  pickup, and pickup to finish in seconds. Identify the corresponding
  attempt; never substitute workflow start, another attempt's creation or
  last update for a missing endpoint.
- **FR-005**: Show directly evidenced in-job waits within execution. Do not
  infer waiting from job names, configured timeouts or unexplained gaps.
  Keep runner-seconds separate from elapsed time; never sum concurrent
  intervals as wall time or present execution as implementation effort.
- **FR-006**: Measure four separate intervals. From eligible review submission,
  time both linked triage dispatch and publication of the triage outcome.
  From eligible paused session end, time both the posted continuation request
  and the next linked session start. Identify each pair of endpoints and
  the evidence connecting them. Report missing links or times independently;
  never substitute initiation for the subsequent result.
- **FR-007**: Count actionable results, explicit no-ops, duplicate actions
  and missed handoffs only with checkable evidence. Distinguish repeated
  delivery from a second action. Count a miss only with an explicit final
  record that the eligible request went unfulfilled. Without it, unresolved
  work remains outstanding or unknown, even after a deadline or window end.
- **FR-008**: For each group and interval show eligible count, valid sample
  size, median, 95th percentile and gaps by reason. Distinguish incomplete,
  unavailable and ambiguous evidence from observed zero. With no samples
  show unavailable, not a numeric percentile. Retain independent measurements
  when a source is missing, truncated or denied.
- **FR-009**: Lead with a compact side-by-side Markdown table of workload,
  pickup, execution and handoffs with sample sizes and gaps. Follow with
  grouped details and links to the slowest observed examples where accessible.
  Match like groups, flag
  differences in workload or coverage and show raw totals alongside runs,
  executed jobs and runner-seconds per distinct push, review and completed
  task where supported. Show denominators and explain missing rates. Do
  not use runs as a proxy for events or claim causation or guaranteed gains.
- **FR-010**: Use only existing GitHub and SDD evidence readable by the
  caller. Require no new credentials, permissions or infrastructure. Make
  no writes to GitHub or SDD state and disclose no raw logs, private message
  bodies or secrets in output or errors. Treat supplied text as data.
- **FR-011**: Provide deterministic fixtures and tests covering pagination,
  retries, queued and cancelled jobs, overlaps, holds, skipped jobs, unordered
  and duplicate events, incomplete evidence and invalid input. Document
  usage, measurement boundaries, limitations, a reproducible before/after
  comparison and how to retain or revert a change and repeat the comparison.

### Key Entities *(include if feature involves data)*

- **Run**: A workflow invocation with a trigger, creation time and one or
  more attempts, each potentially containing several jobs or none.
- **Job observation**: A distinct job within an attempt, its state, timed
  events and any substantiated waits.
- **Handoff**: An eligible request and its associated actions or evidence
  gap, distinct from the number of times the request was delivered.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A reader can reproduce the 12, 30, 8 and 5 seconds in
  Story 1, find the retry and account for every non-start without adding
  any runner time. The parallel example never reports 20 seconds elapsed.
- **SC-002**: For pickup samples of 0, 10, 20 and 90 seconds and one
  missing start, the report shows 4 of 5 measured, median 15 seconds,
  p95 90 seconds and one gap. Reordering or repeating pages changes none
  of these results.
- **SC-003**: Story 2 yields 180 and 480 seconds for the repeated review,
  60 and 300 for the pause, one extra action in the duplicate case and
  exactly one confirmed miss. Every reported outcome has supporting evidence.
- **SC-004**: A maintainer following the example can reproduce both rates
  of 3 jobs per push and identify why a comparison is inconclusive. All
  success and failure cases produce zero writes and no sensitive output.

## Assumptions

- Use the midpoint of the two central observations for an even sample's
  median and nearest rank for p95 (rank rounded up, counting from one).
- This is a cross-run baseline, not the per-change timeline in #192.
  Share the attempt and evidence distinctions of #195 without requiring
  it or changing it. No scheduled workflow, dashboard rewrite, product
  or queue changes, new instrumentation or automatic rollback is in scope.
