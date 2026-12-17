# Feature Specification: Count pending review decisions consistently

**Feature Branch**: `copilot/bug-fix-sdd-gates-count`

**Issue**: #215

**Created**: 2026-12-17

**Status**: Draft

**Input**: On a pull request with 35 resolved threads, SDD gates reported
five decisions waiting for triage while review triage found none.

Restores [FR-006 and FR-008 of #154](../154-review-evidence-decisions/spec.md#functional-requirements):
honor the newest eligible decision, preserve resolved-thread rules and
block when the evidence needed to decide is incomplete.

## Clarifications

### Session 2026-12-17

- Q: When is a history that reports a clean end sufficient? → A: [Q1 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/223#issuecomment-7805948959). Gates and triage must independently confirm coverage of relevant round starts only when they determine whether a resolved thread needs action. Missing, contradictory or incomplete decisive evidence blocks with a recovery step. Neither counts nor resolution prove acknowledgment.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Recognize completed work (Priority: P1)

As a maintainer, I want gates and triage to agree about outstanding
instructions so I do not request another round after the work is done.

**Why this priority**: A false blocker persists even when triage runs again.

**Independent Test**: Replay the frozen case in [research](research.md)
offline through both readers, holding threads, replies and permissions fixed.

**Acceptance Scenarios**:

1. **Given** 35 resolved threads and all 741 events including 28 triage
   round starts, **when** each reader assesses the same history, **then**
   neither finds a pending decision, gates counts no blocking or escalated
   thread, and triage skips the agent.
2. **Given** that history plus a new authorized instruction on one resolved
   thread, **when** no round has handled it, **then** both identify that
   thread, gates blocks, and triage has work.
3. **Given** an escalation without a human decision, **when** the thread
   is marked resolved, **then** it still blocks for a person, not an agent.
4. **Given** a genuine pending instruction made during an earlier round,
   **when** unrelated label additions increase from 100 to 101 total,
   **then** both readers still identify that instruction on complete history.

### User Story 2 - Recover from an incomplete read (Priority: P1)

As a maintainer, I need to distinguish missing evidence from missing work
and know how to restore a trustworthy result.

**Why this priority**: Missing history can either revive an old instruction
or hide a real one.

**Independent Test**: Withhold the last two pages, then only the last page,
from an observation known to cover eight pages. Also supply contradictory
round histories for the same observation.

**Acceptance Scenarios**:

1. **Given** any of these incomplete or inconsistent reads, **when** gates
   or triage evaluates it, **then** the check blocks, names the evidence
   problem and tells the maintainer what to verify or restore. It neither
   requests re-triage nor reports a successful no-work result.
2. **Given** the missing evidence is restored, **when** the same review is
   assessed again, **then** the actual work determines the result, with
   unrelated merge requirements still enforced.
3. **Given** a history reporting a clean end at 600 events, **when** a
   resolved thread's outcome depends on a round start, **then** both
   readers require independent confirmation of the relevant history.
   A confirmed 600-event history is valid; a silently shortened one blocks.
4. **Given** an eligible instruction newer than every triage reply,
   **when** either reader checks the resolved thread, **then** it remains
   pending without an independent round-history check.

### Edge Cases

- An instruction arriving after a round starts may precede its reply.
  Reply time alone does not prove that round processed the instruction.
- Older relevant locks can fall outside a recent window of label changes.
  Unrelated activity must not change the decision.
- Two observations of the same revision may straddle a new decision.
  Compare like observations rather than treating every count change as a bug.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gates and triage MUST identify the same pending decisions
  given the same complete review history and eligible authors, regardless
  of page boundaries. Compare decisions, not just totals: open threads and
  unanswered escalations can block without being pending agent work.
- **FR-002**: Both MUST preserve existing authority, ordering and
  acknowledgment rules, including grouped decisions, answered explanations
  and resolved rejections. Resolution alone MUST NOT clear an outstanding
  instruction or supply a missing human decision.
- **FR-003**: Each reader MUST expose the effective harness revision, PR
  revision, observation boundary, coverage and counts of events and triage
  locks, identifying unavailable values as unknown. Distinguish all events
  from filtered events. Record the first demonstrated difference without
  disclosing private history or treating a replay as proof of a hosted cause.
- **FR-004**: Gates and triage MUST independently confirm coverage of
  relevant round starts if and only if they determine whether a resolved
  thread still needs action. Neither a clean end nor any page or event
  count proves coverage. If decisive evidence is missing, contradictory
  or incomplete, or ordering or author eligibility cannot be established,
  both paths MUST block visibly before acting on provisional counts.
  Identify the affected evidence and a recovery step such as
  restoring read access or refreshing the check against a stable revision.
  Do not substitute retries, another triage round or a zero count.
- **FR-005**: The correction MUST address the demonstrated discrepancy
  without changing merge policy, other blockers, or who may decide.

### Key Entities

- **Observation**: The revision, time or history boundary and evidence
  available to one reader, including its coverage.
- **Round start (lock)**: The point at which triage claims a round, before
  reading instructions. It ties a trusted reply to its round.
- **Pending decision**: An eligible human instruction that triage still
  needs to carry out, distinct from a request waiting on a person.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With identical inputs, both readers reproduce the diagnostic
  counts of 5, 2 and 0 at 600, 700 and 741 events respectively. Only the
  complete case may be used to clear the known eight-page observation.
- **SC-002**: The full replay starts zero agents. The outstanding instruction
  control yields exactly one pending thread in both paths; the unanswered
  escalation control yields one human blocker and no pending instruction.
- **SC-003**: Every gap or contradiction in decisive evidence blocks with
  a recovery action, zero misleading triage requests and no raw history.
  Both readers independently confirm every decisive resolved-thread case
  and perform zero such checks for outcomes unaffected by round starts.
- **SC-004**: A maintainer can compare the two observations and locate the
  first differing evidence or see exactly what could not be observed.

## Assumptions

- The offline case models the reported counts and ordering, not private
  discussions. Event and page counts are diagnostic, not proof of coverage.
- Coordinate shared review-state changes with #185. Body-only finding
  policy and the upgrade preflight in #213 are outside this bug.
