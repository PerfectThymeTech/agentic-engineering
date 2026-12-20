# Feature Specification: Escalate stalled findings instead of every late review

**Feature Branch**: `copilot/feature-escalate-stalled-findings`

**Issue**: #181

**Created**: 2026-12-20

**Status**: Draft

**Input**: [Issue #181](https://github.com/PerfectThymeTech/agentic-engineering/issues/181)
reports 163 mentions of 48 distinct threads in 27 notices. Those totals
alone cannot tell us which prompts were avoidable.

## Clarifications

### Session 2026-12-20

[@marvinbuss’s reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/249#issuecomment-7896777913)
to [P7K4M, round 1](https://github.com/PerfectThymeTech/agentic-engineering/blob/e36a50933b6ee2bf34fd85fa496743b12292bdaf/specs/181-escalate-stalled-findings/questions.md)
on specification `46d7c4b`:

- Q1 (FR-005, FR-006): How much automatic work per PR? → A: 30 distinct finding evaluations, including retries, across all revisions.
- Q2 (FR-003, FR-004): Do failed fixes count before a push? → A: Yes, when trusted history records the correction and failed check.
- Q3 (FR-007, FR-008): What appears first? → A: A short change summary above one current list with reasons and next actors.
- Q4 (FR-008): When may a request repeat? → A: Once per unchanged decision, only at an authorized maintainer’s explicit request.
- Q5 (FR-002, FR-003): When do threads share repair history? → A: A trusted shared finding reference or independent proof of the same failure and requirement.

[@marvinbuss’s reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/249#issuecomment-7896948314)
to [P8V2N, round 2](https://github.com/PerfectThymeTech/agentic-engineering/blob/3072afad048eefb79fcad6bc4274724d263bffd0/specs/181-escalate-stalled-findings/questions.md)
on specification `b76ce18`:

- Q6 (FR-001): Should late rounds force the stronger model? → A: No. Remove only the round-based tier rule.
- Q7 (FR-008): Where can a maintainer request a reminder? → A: Only in the affected thread, using a distinct reminder request.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Judge a new finding on its merits (Priority: P1)

As a maintainer, I want triage to handle a verifiable correction even if
other findings have already taken several rounds.

**Why this priority**: Earlier work on unrelated defects does not make
this correction ambiguous.

**Independent Test**: Present the same new defect in rounds one, four and
twenty with equal evidence and sufficient budget. Compare dispositions
and model tiers for both routine and security-relevant findings.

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

1. **Given** two failed attempts, one documented before a push, **When**
   a third fails and a new thread independently proves the same failure
   of the same requirement after a rename, **Then** show all three attempts
   and evidence, ask for one action and make no fourth automatic attempt.
2. **Given** the next proposal would undo the previous correction and
   restore a known failure, **When** that conflict becomes apparent,
   **Then** escalate before applying it, even below the limit.
3. **Given** 29 automatic evaluations, **When** a retry uses the last slot
   without producing a fix, **Then** a duplicate event costs nothing and
   a new defect after a push stays visible without a 31st evaluation.
   Still process an authorized decision under existing safeguards.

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
   decision and show changes first in **Review decisions**, followed by
   the full list with each thread's reason, status and next actor.
2. **Given** a published reply but missing resolution, **When** publication
   resumes, **Then** preserve the reply, show the outstanding action and
   keep the gate blocked until required work is verified complete.
3. **Given** an unchanged pending request, **When** an authorized maintainer
   requests a reminder twice in that thread and both events are replayed,
   **Then** send one reminder for that thread only. Unauthorized, top-level
   and grouped requests send none. No reminder replaces an instruction,
   supplies evidence or clears a blocker.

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
  The PR round is for reporting only. It MUST NOT trigger escalation or
  select a model tier. Preserve all other model selection and workflow
  routing rules, including stronger handling of security-relevant work.
  Keep the usual rules for applying a verified fix or rejecting a report
  with evidence.
- **FR-002**: Triage, the sweep, notifications and SDD gates MUST agree on
  finding identity and outstanding actions for the same trusted history.
  Share repair history across threads only with a trusted shared finding
  reference or independent proof of the same failure and violated
  requirement. Never transfer human decisions between threads. Preserve
  prior attempts and unresolved decisions, including those predating this
  change. Missing or contradictory evidence MUST block affected action
  and gate success, naming the gap and recovery step.
- **FR-003**: Count each distinct substantive automatic repair once for
  its finding across duplicate reports, pushes, renames and reopenings.
  Count a pushed correction shown not to fix the defect or a distinct
  pre-push correction whose relevant failed check and change are recorded
  in trusted history. Do not count the same correction twice. Rerunning
  checks, replaying events and bookkeeping MUST neither consume nor reset
  attempts. Stop immediately after three unsuccessful attempts.
- **FR-004**: Escalate immediately for oscillation, uncertain identity,
  unavailable proof, a protected path, an unsafe change or an intent or
  scope decision. Each escalation MUST give the reason, attempted fixes
  (or none), supporting or missing evidence and one concrete next action.
- **FR-005**: Allow at most 30 distinct automatic finding evaluations per
  PR across all revisions, subject to existing workflow limits. Assessing
  one finding for automatic action consumes one evaluation, including
  retries and assessments without a fix. Reading duplicate reports or
  replaying the same assessment consumes none. At exhaustion, stop new
  automatic work and surface the limit and remaining decisions.
- **FR-006**: Neither limit cancels a maintainer instruction. Continue to
  process authorized inline and grouped decisions with current evidence,
  attribution and existing safeguards. Explain blocked instructions.
  An explanation, a closed conversation alone or a new revision MUST NOT
  satisfy an outstanding decision.
- **FR-007**: Refresh the existing **Review decisions** index with a short
  summary of changes since the last confirmed notice above one current
  list of thread links, reasons, dispositions and next actors. Retain
  grouped eligibility, inline fallback and the separate thread audit.
  Recheck current evidence and decisions before publishing. If a
  publication partially succeeds, reconcile what landed and finish only
  missing effects. An unverified
  outcome MUST NOT clear a blocker or authorize repeating a repair.
- **FR-008**: Notify only for a new request, a material change to what a
  person must decide (reason, relevant proof, actor or required action),
  or one reminder per unchanged pending decision explicitly requested by
  an authorized maintainer in the affected thread only. The request MUST
  be distinct from a decision or explanation, never grouped, and leave
  instructions, evidence and gate status unchanged. Show a short
  delta since the last confirmed notice. Do not repeat settled requests.
  Formatting, reruns, round increments, refreshed selection codes and
  pushes alone are neither material changes nor reminder requests.

### Key Entities *(include if feature involves data)*

- **Finding**: One underlying defect on a PR, its evidence and all reports
  of it. Sharing an attempt history does not transfer a human decision.
- **Evaluation**: An assessment of one finding for automatic action. It
  consumes PR budget even when no correction is attempted.
- **Attempt**: A distinct correction with a target finding, revision,
  evidence and outcome. Unknown is neither success nor a clean slate.
- **Decision**: A thread's current disposition, supporting history and
  next actor. A notice describes a decision; it cannot make one.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the round comparison, 100% of otherwise identical new
  findings receive the same disposition and model tier. In a mixed batch, every finding
  has its own outcome and every escalation names one next action.
- **SC-002**: Deterministic replays show no fourth automatic attempt, no
  repair after an earlier stop, no 31st automatic evaluation on a PR and
  no skipped authorized decisions because of either limit.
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
