# Feature Specification: Escalate stalled findings instead of every late review

**Feature Branch**: `copilot/feature-escalate-stalled-findings`

**Issue**: #181

**Created**: 2026-12-20

**Status**: Draft

**Input**: [Issue #181](https://github.com/PerfectThymeTech/agentic-engineering/issues/181)
reports 163 mentions of 48 distinct threads in 27 notices. Those totals
alone cannot tell us which prompts were avoidable.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Judge a new finding on its merits (Priority: P1)

As a maintainer, I want triage to handle a verifiable correction even if
other findings have already taken several rounds.

**Why this priority**: Earlier work on unrelated defects does not make
this correction ambiguous.

**Independent Test**: Present the same new defect in rounds one, four and
twenty with equal evidence and sufficient budget. Compare dispositions.

**Acceptance Scenarios**:

1. **Given** a new in-scope defect with independent proof, **When** triage
   reviews it late, **Then** it applies and verifies the correction under
   the same rules as in round one, without asking solely because of age.
2. **Given** that defect alongside a request to change approved scope,
   **When** triage handles the batch, **Then** it asks about intent before
   attempting the scope change and still handles the independent defect.

---

### User Story 2 - Stop unsuccessful repairs (Priority: P1)

As a reviewer, I need to know why a repair stopped, what has already been
tried and what I can do next.

**Why this priority**: Retrying the same fix under a new thread or filename
can hide a stalled decision and consume the budget for other work.

**Independent Test**: Replay three unsuccessful corrections across a rename
and a reopened report. Separately replay a reversal after the first fix.

**Acceptance Scenarios**:

1. **Given** two failed attempts, **When** a third fails and the same
   defect reappears, **Then** show all three attempts and evidence, ask for
   one specific action and make no fourth automatic attempt.
2. **Given** the next proposal would undo the previous correction and
   restore a known failure, **When** that conflict becomes apparent,
   **Then** escalate before applying it, even below the limit.
3. **Given** the PR budget is exhausted, **When** an authorized decision
   arrives alongside a new defect, **Then** process the decision under
   existing safeguards and identify what still needs human action.

---

### User Story 3 - See only what needs attention (Priority: P2)

As a maintainer, I want one current list and a short account of what changed
without losing any thread's history.

**Why this priority**: Repeating settled requests obscures new decisions.

**Independent Test**: Interrupt publication between two thread outcomes,
add a human reply, then deliver the earlier events again in reverse order.

**Acceptance Scenarios**:

1. **Given** one unchanged request, one answered request and a new one,
   **When** the notice is about to go out, **Then** ask only about the new
   decision and show each thread's current status in **Review decisions**.
2. **Given** a published reply but missing resolution, **When** publication
   resumes, **Then** preserve the reply, show the outstanding action and
   keep the gate blocked until required work is verified complete.

---

### Edge Cases

- Two defects on the same line can be independent. Two threads at different
  locations can describe one defect. Neither location nor wording alone
  establishes identity. If uncertain, ask rather than merge or reset.
- A delayed report against an older revision is not proof a fix failed.
  A reopened finding needs current evidence, not a fresh allowance.
- A batch larger than the remaining budget or publication capacity must
  leave every unprocessed item visible and pending.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: By default, triage MUST decide each finding independently.
  For escalation, the PR round is reporting only. Keep the usual rules for
  applying a verified fix or rejecting a report with evidence.
- **FR-002**: Triage, the sweep, notifications and SDD gates MUST agree on
  finding identity and outstanding actions for the same trusted history.
  Match the violated requirement and failure against evidence across
  revisions. Preserve prior attempts and unresolved decisions, including
  those predating this change. Missing or contradictory evidence MUST
  block affected action and gate success, naming the gap and recovery step.
- **FR-003**: Count each distinct substantive automatic repair once for
  its finding across duplicate reports, pushes, renames and reopenings.
  Replayed events and bookkeeping MUST neither consume nor reset attempts.
  Stop immediately after three unsuccessful attempts.
  [NEEDS CLARIFICATION: Which unsuccessful corrections count before publication?]
- **FR-004**: Escalate immediately for oscillation, uncertain identity,
  unavailable proof, a protected path, an unsafe change or an intent or
  scope decision. Each escalation MUST give the reason, attempted fixes
  (or none), supporting or missing evidence and one concrete next action.
- **FR-005**: Enforce a finite PR-wide ceiling on automatic work across
  revisions, in addition to existing workflow limits. Never start work
  beyond it. Surface exhaustion and the remaining decisions.
  [NEEDS CLARIFICATION: What unit and limit bound automatic work per PR?]
- **FR-006**: Neither limit cancels a maintainer instruction. Continue to
  process authorized inline and grouped decisions with current evidence,
  attribution and existing safeguards. Explain blocked instructions.
  An explanation, a closed conversation alone or a new revision MUST NOT
  satisfy an outstanding decision.
- **FR-007**: Refresh the existing **Review decisions** index, retaining
  thread links, dispositions, next actors, grouped eligibility, inline
  fallback and the separate thread audit. Recheck current evidence and
  decisions before publishing. If a publication partially succeeds,
  reconcile what landed and finish only missing effects. An unverified
  outcome MUST NOT clear a blocker or authorize repeating a repair.
- **FR-008**: Notify only for a new request, a material change to what a
  person must decide (reason, relevant proof, actor or required action),
  or a bounded explicit reminder. Show a short delta since the last
  confirmed notice. Do not repeat settled requests. Formatting, a round
  increment, a refreshed selection code or a push alone is not material.
  [NEEDS CLARIFICATION: What explicit reminder, if any, may repeat an unchanged request?]

### Key Entities *(include if feature involves data)*

- **Finding**: One underlying defect on a PR, its evidence and all reports
  of it. Sharing an attempt history does not transfer a human decision.
- **Attempt**: A distinct correction with a target finding, revision,
  evidence and outcome. Unknown is neither success nor a clean slate.
- **Decision**: A thread's current disposition, supporting history and
  next actor. A notice describes a decision; it cannot make one.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the round comparison, 100% of otherwise identical new
  findings receive the same disposition. In a mixed batch, every finding
  has its own outcome and every escalation names one next action.
- **SC-002**: Deterministic replays show zero fourth automatic attempts,
  zero attempts after an earlier stop or beyond the PR ceiling, and no
  skipped authorized decisions because of either limit.
- **SC-003**: Replaying duplicate, delayed, reopened and partially published
  cases yields the same outstanding decisions as an uninterrupted history:
  zero dropped decisions, duplicate reminders or false gate successes.
  Incomplete or untrusted histories never produce a clean gate.
- **SC-004**: Compare the same replay histories under both policies. Report
  human prompts by finding and decision change, separating those caused
  solely by the old cutoff from actual ambiguity, other safety stops,
  exhausted budgets and unknown causes. Count reminders separately.
  Do not infer causes or savings from the sample totals.

## Assumptions

- Reuse #154's index, #191's guidance and #215's history safeguards.
  Integrate after #185, preserving its finding accountability. Coordinate
  shared changes with #180 without taking on its acknowledgment fast path.
- Replace the old policy in both review instructions and workflow behavior,
  keeping the published workflow in sync. No second policy switch, routing
  redesign, permission, billing, required review, approval or merge changes.
