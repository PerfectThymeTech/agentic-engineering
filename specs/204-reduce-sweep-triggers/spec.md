# Feature Specification: Reduce redundant SDD sweep triggers

**Feature Branch**: `copilot/reduce-redundant-checks`

**Issue**: #204

**Created**: 2026-12-17

**Status**: Draft

**Input**: Reduce empty sweeps while preserving timely handling of eligible work.
Audit check completions first. The [issue](https://github.com/PerfectThymeTech/agentic-engineering/issues/204)
reports two separate samples of sweep workflows **created**, not runner
starts, redundant events or savings:

| UTC window (2026) | Check completions | Workflow completions | All sweeps |
| --- | ---: | ---: | ---: |
| #201: Dec 16 22:17:20 – Dec 17 00:17:20 | 34 | 40 | 85 |
| Dec 17 09:00 – 11:30 | 125 | 214 | 418 |

## Clarifications

### Session 2026-12-17

[Round 1 answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/227#issuecomment-7815564898)

- Q: How much later may a replacement prompt an action without a fixed deadline? → A: At most 60 additional seconds per action on the same replay timeline, excluding external runner queue time. Existing deadlines remain unchanged.
- Q: What evidence suffices when historical details are missing? → A: Documented event coverage plus matched replays demonstrating savings, even when live savings are unknown. Retain any signal without proven timely coverage.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Identify useful completions (Priority: P1)

As a maintainer, I want to see which completions can prompt work, which
actually did, and which other events could have prompted the same action.

**Why this priority**: An often idle sweep may be the only timely recovery.

**Independent Test**: Trace a known outcome and a run with missing event
details through the audit and compare their evidence and counts.

**Acceptance Scenarios**:

1. **Given** several checks on one revision, **when** a review lands between
   checks, **then** an earlier sweep cannot count as coverage for that review.
2. **Given** only a run and event type, **when** the producer or outcome
   cannot be recovered, **then** count the run but mark missing attribution
   unknown, not a duplicate or a no-op.

---

### User Story 2 - Preserve timely recovery (Priority: P1)

As a maintainer, I need late reviews, human decisions and paused sessions
handled even if a notification never arrives.

**Why this priority**: Fewer runs must not strand a PR or start two agents.

**Independent Test**: Replay identical PR histories with and without each
candidate signal. Compare actions, recipients, revisions and times.

**Acceptance Scenarios**:

1. **Given** a third-party check with no associated PRs and two open PRs on
   its revision, **when** it is the sole timely signal, **then** consider
   both PRs and perform only currently eligible work for each.
2. **Given** a review request missed during conflict resolution or a held
   review followed by a human reply, **when** a proposed substitute is lost
   or cancelled, **then** retain the completion if recovery would be late or lost.
3. **Given** a pause during agent shutdown, **when** completion and a recheck
   race, **then** continue once after shutdown if still eligible, never after
   a human stop or a superseding revision.

---

### User Story 3 - Adopt or decline a reduction (Priority: P1)

As a maintainer, I want the smallest verified saving, a way to undo it and
an explanation of why the remaining triggers are needed.

**Why this priority**: A skipped job and an avoided workflow save different costs.

**Independent Test**: Check a candidate that only avoids runner starts and
one with an uncovered action against the decision and recovery instructions.

**Acceptance Scenarios**:

1. **Given** a workflow is created but its only job is skipped before starting,
   **when** comparing costs, **then** report zero avoided workflow creations.
2. **Given** no candidate has proven coverage, **when** the audit ends,
   **then** leave triggers intact and identify the missing handoffs for #205.

### Edge Cases

- Failed checks, partial PR lists and reordered or duplicate completions can
  coincide with distinct decisions. Do not infer eligibility from a conclusion.
- Cancellation before or after allocation has different costs. Neither proves
  a surviving run observed the latest decision.
- A synthetic merge-group revision must not prompt PR-head work. A real PR
  can change revision between discovery and action.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Use the [#201 baseline](../201-measure-actions-latency/spec.md)
  to map `check_run` (external, GitHub Actions and unknown producers) and
  `workflow_run` (CI, SDD gates and SDD review triage separately) to affected
  PRs, possible and observed actions, alternative events and coverage gaps.
  Identify evidence sources, time windows and exclusions.
- **FR-002**: Compare current behavior with suppression of each candidate
  individually. Keep the workload, order, state changes and observation window
  fixed, including the underlying check or workflow result. Remove only its
  notification to the sweep. Test any selected combination together too.
- **FR-003**: Include the nine #172 outcomes, the edge cases above, missed
  delivery, cancelled substitutes, conflict resolution, delayed or held reviews
  before and after timeout, inline and grouped human decisions, gate refreshes,
  notices, continuation races and optional CI recovery both on and off.
  Include clean completions that could close an outstanding incident.
- **FR-004**: Show workflow creations and executions, runner starts and time,
  skips, cancellations, action latency, missed actions, duplicate dispatches
  and API calls. Give counts and comparable workload denominators, sample
  sizes and median/p95 delays where available. Separate external queue delay,
  observed evidence and synthetic projections. Mark missing data unknown.
- **FR-005**: Retain a signal unless its work is proven unnecessary or another
  existing event covers every affected PR and revision in time, including
  after missed delivery. Preserve [#170's recovery bounds](../170-reduce-actions-queue-delays/spec.md)
  and [CI recovery deadlines](../165-automatic-ci-recovery/spec.md#functional-requirements).
  Do not assume punctual schedules, successful checks or manual intervention.
  For each action without a fixed deadline, allow at most 60 seconds of
  additional delay versus the current sweep on the same replay timeline,
  excluding external runner queue time. Never apply this allowance to a deadline.
- **FR-006**: Ship only the smallest verified reduction, prioritizing check
  completions. Prefer a native filter before workflow creation where supported;
  otherwise count only proven savings before runner allocation. Never count
  job skips as prevented workflows. Identify the replacement event or proof
  of irrelevance, avoided creations and starts, and uncovered work per candidate.
  Documented event coverage and matched replays demonstrating savings suffice
  even when live savings are unknown. Unproven timely coverage requires retention.
- **FR-007**: Preserve current-head and eligibility checks, trusted decisions,
  human gates, independent reviews, required checks, per-PR writer exclusion,
  retry and duplicate protections, opt-outs and manual recovery. Coordinate
  with #185: preserve both opt-in finding enforcement and inactive behavior.
  Do not grant permissions, add infrastructure, queues or polling, change the
  15-minute fallback or remove third-party check recovery.
- **FR-008**: Explain retained triggers, fallback, manual recovery, how to
  detect a regression and how to restore previous behavior. If no safe saving
  is verified, publish the result and identify missing producer-to-action
  handoffs for #205 instead of changing triggers. Do not build those handoffs.

### Key Entities *(include if feature involves data)*

- **Completion signal**: A notification about a finished check or workflow
  on a revision, distinct from its result and from any sweep it prompts.
- **Eligible action**: Work due for a particular PR, revision and decision,
  review, pause or incident. One completion may expose several actions.
- **Comparable workload**: The same underlying activity and expected actions
  measured over the same interval, independent of how many sweeps start.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every source in FR-001 has a retain, filter or remove decision
  with evidence or explicit gaps. No projected saving is reported as observed.
- **SC-002**: Every accepted replay preserves all nine original outcomes and
  all additional eligible actions, with zero new duplicate dispatches, stale
  or unauthorized actions, interrupted active writers or missed deadlines.
  No action without a fixed deadline exceeds the FR-005 allowance, even if
  aggregate latency improves.
- **SC-003**: Under normal simulated service, review checks begin within
  20 seconds of visibility during the ten-minute wait, with a final check on
  timeout. Both shutdown races produce one eligible continuation within a
  minute of observable completion, without extending the five-minute wait.
  Preserve CI checks at the next observation against the existing 20-minute
  start/evidence and two-hour completion limits.
- **SC-004**: A shipped change avoids at least one creation or runner start
  on a matched workload with no uncovered work. Otherwise the audit documents
  why each candidate is retained and what #205 would need to cover.
- **SC-005**: From the report alone a maintainer can distinguish avoided
  workflows from avoided starts, identify fallback coverage and find the
  recovery and rollback steps.

## Assumptions

- #201 landed in #208. The two observed windows are context, not matched
  before/after workloads. Historical event details may be unavailable.
- Only existing GitHub-native signals and controls are in scope. Account for
  concurrent #185 changes without defining its review policy.
