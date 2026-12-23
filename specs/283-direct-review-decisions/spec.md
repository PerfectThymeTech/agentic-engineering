# Feature Specification: Decide review findings from direct replies

**Feature Branch**: `copilot/decide-review-findings-direct-replies`

**Issue**: #283

**Created**: 2026-12-23

**Status**: Draft

**Input**: [Issue #283](https://github.com/PerfectThymeTech/agentic-engineering/issues/283):
decide review findings from direct GitHub replies, not label history.

Replaces the round-boundary trust rule of
[#215 FR-004](../215-fix-review-history/spec.md#functional-requirements)
and [#241 FR-002–FR-004](../241-hosted-lock-history/spec.md#functional-requirements):
a human decision's status no longer depends on which `sdd:review-triage`
acquisition preceded a trusted triage reply. This is a deliberate trust
change that needs explicit human approval before implementation; it does
not silently relax the old rule. Preserves who may decide, grouped
selection, the [decision index](../261-keep-escalations-visible/contracts/decision-index.md),
the [grouped status codes](../253-recover-grouped-claims/contracts/grouped-status.md)
and every other merge requirement.

The [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
stands. Nothing here authorizes a live diagnostic, a lock or triage run on
#185, retroactive approval or a bypass.

### Evidence (from the issue)

| Observation | Round starts: one history vs the other |
| --- | --- |
| [#185 gate](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/51188555169) | 12 vs 19 |
| [#251 gate](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/51311422751) | 26 vs 27 |

The same stop affects #224, #237, #250 and #257. The counts show that the
two histories disagree, not which one is correct. Every check that needs a
round start to decide a resolved thread stops with “round starts disagree”
or “missing round start”, so a maintainer's answer cannot clear the
finding however often it is given.

## Clarifications

### Session 2026-12-23

Answers from [@marvinbuss on P283a](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788) (clarify round 1, specification
`83a8503`). None of them approves implementation or lifts the #185 hold.

- Q1: Should a grouped decision's selection use only the live lock label,
  while the locked round keeps its #253 lock-sequence checks? → A: C.
  Selection reads only the live `sdd:review-triage` label; preparation,
  publication and recovery keep their #253 checks (FR-010).
- Q2: Besides grouped audit lines, inline recheck lines and handoff
  receipts, may any other legacy evidence tie a decision to its outcome?
  → A: A. No; only those three existing link lines count (FR-008).
- Q3: How should a decision that is edited after a trusted reply already
  linked it be treated? → A: C. The finding needs a human and blocks
  until a fresh, explicit decision (FR-007).
- Q4: Do you accept replacing the #215/#241 round-start rule with the
  direct-link rule of FR-003 and FR-004? → A: A. Yes; a decision is
  handled only when a later trusted reply links it with outcome evidence,
  and a new-format reply that doesn't link it leaves it pending for
  triage (FR-003, FR-004).
- Q5: Should the triage pre-check run the shared Python rule from the
  trusted harness instead of its own JavaScript copy? → A: A. All five
  readers call one Python rule; the pre-check loads the trusted harness
  and its JavaScript copy is removed (FR-004).

Analyze pass 1 answers from [@marvinbuss on P283b](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421)
(design `07a27f6`). Q6, Q8 and Q10 changed the data model and tasks only.
None of them approves implementation or lifts the #185 hold.

- Q7: Should a `triage: reject` in a resolved thread still need a linked
  triage reply? → A: A. Yes. Thread resolution is never outcome evidence,
  so triage posts a linked `Not applied: <reason>` reply. FR-011 names
  this change to the sweep's dispatch rules (FR-004, FR-011).
- Q9: What outcome evidence handles a `triage: <instructions>` decision?
  → A: A. Apply's fix evidence, or a reasoned `Not applied: <reason>`
  (FR-004).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Answer a finding once (Priority: P1)

A maintainer answers an escalated finding once, inline in its thread or
with a grouped command in **Review decisions**, from mobile or desktop.
Every SDD check then agrees whether that finding still needs a person,
still needs triage to carry out the answer, or is handled, and a reviewer
can follow the link from the answer to what was carried out.

**Why this priority**: Today a correct answer can stay blocked forever when
the two label histories disagree.

**Independent Test**: Offline, replay synthetic threads in which a
maintainer answers a finding and triage carries it out, with lock
histories that are missing events, reordered, or 0 or 1,000 events long.
Compare each finding's state and pending decision across every reader.

**Acceptance Scenarios**:

1. **Given** an escalated finding with one authorized inline
   `triage: apply` and no later trusted reply, **when** gates, sweep,
   triage pre-check, the locked snapshot and publication evaluate the PR,
   **then** each reports that finding as *needs follow-through* with that
   decision, and none reads lock history to decide it.
2. **Given** a trusted triage reply that links that exact decision and
   carries verified evidence of the fix, **when** the checks run again,
   **then** each reports the finding as *handled*, regardless of the lock
   history's length, order or gaps.
3. **Given** a grouped command `triage: apply E101 E102 @code` selected and
   carried out for E101 only, **when** the checks run, **then** E101 is
   *handled* and E102 is *needs follow-through*, each with a link to the
   grouped response.
4. **Given** a trusted triage reply that links a decision but whose
   evidence is only a request (`apply`) without a verified fix, **when** the
   checks run, **then** the finding is *needs follow-through*, not handled.

---

### User Story 2 - Unrelated activity cannot invalidate a decision (Priority: P1)

A second finding, a bookkeeping push, a missing or extra label event, or an
automatic thread resolution does not change the state of an unrelated
decided finding. A reopened or materially changed finding never inherits
an answer given to an earlier occurrence.

**Why this priority**: False blockers and silently inherited answers both
undermine trust in the gate.

**Independent Test**: Vary one input at a time against a fixed baseline
and compare the full set of pending finding IDs and actions, not totals.

**Acceptance Scenarios**:

1. **Given** decisions on two different threads, **when** triage carries
   out only one, **then** the other stays *needs follow-through*.
2. **Given** a maintainer replies while a triage round holds the lock and
   that round's reply in the same thread does not link the new reply,
   **when** the checks run, **then** the new reply is *needs
   follow-through* and is carried out by a later round, never dropped.
3. **Given** a decided finding that Copilot code review or a person
   resolves on GitHub, **when** the checks run, **then** resolution changes
   neither consent nor proof: an undecided finding stays *needs a human*
   and a decided one keeps its state.
4. **Given** triage escalates the same thread again after a decision (a new
   occurrence), **when** the checks run, **then** the earlier decision does
   not answer the new escalation unless that escalation itself links it as
   blocked (an existing handoff).
5. **Given** a decision from a person without write access, a blocked
   person, a bot, or a comment from another PR, **when** the checks run,
   **then** it is ignored as a decision and the finding stays *needs a
   human*.
6. **Given** the same dispatch or publication is delivered twice, **when**
   the second delivery runs, **then** it repeats no work and publishes
   nothing new; a decision newer than the one it carries stops the
   affected thread's publication and stays pending.

---

### User Story 3 - Legacy findings ask for one concrete action (Priority: P2)

On a PR reviewed before this change, a finding whose existing decision
cannot be tied directly to the reply that handled it stays blocking. The
maintainer sees a link to that finding and one concrete action, not a
request to replay the whole PR.

**Why this priority**: Old decisions may never have been linked; guessing
from round starts is exactly what this feature removes.

**Independent Test**: Replay a synthetic legacy PR with linked and
unlinked historical replies, and check which findings block and what each
asks the maintainer to do.

**Acceptance Scenarios**:

1. **Given** a legacy reply that already links its decision (a grouped
   audit line, an inline recheck line or a handoff receipt), **when** the
   checks run, **then** the finding is resolved directly from that link.
2. **Given** a legacy decision followed by a trusted reply that does not
   link it, **when** the checks run, **then** the finding is *needs a
   human*, with a link to the thread and the request to answer it again
   inline or through **Review decisions**.
3. **Given** the maintainer answers that legacy finding again, **when**
   triage carries it out and links the new decision, **then** the finding
   is *handled* and nothing else on the PR changes.

### Edge Cases

- A decision posted after a round took the lock but before its reply: the
  round's reply states which decision it acted on, so the newer one stays
  pending. Reply time alone never proves a decision was read.
- A decision edited after a trusted reply linked it: the finding needs a
  fresh decision (FR-007).
- A trusted reply edited or minimized after publication never proves an
  outcome.
- Two decisions in one thread with the same timestamp: the later one in the
  thread wins, as today.
- A missing page, missing author, unknown permission, changed head during
  the read, or an unverifiable trusted reply stops the affected check
  visibly. It never reports the read as clean or counts zero.
- A grouped selection carried out in part: each selected finding keeps its
  own state; the rest of the selection is not inferred from the part that
  landed.
- An unanswered `triage: explain` question still waits on a person, and an
  answered one is not a decision.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (Finding occurrence)**: Identify each finding by this PR, its
  review thread, the thread's root comment and the trusted escalation (if
  any) that asks for a decision. A new escalation in the same thread is a
  new occurrence. A root comment or escalation edited after a decision
  makes that decision stale for the occurrence. Reuse the existing GitHub
  identifiers; introduce no new store or identifier scheme.
- **FR-002 (Decision binding)**: A decision is an authorized person's
  inline `triage:` reply in the finding's thread, or a valid grouped
  command naming the finding's `E<root>` ID with the current code, bound
  to the occurrence it answers. Reuse the current inline syntax, grouped
  selection validation, write-access and blocked-user checks, and
  workflow attribution. A marker, a label, an index entry or a thread
  resolution alone is never consent.
- **FR-003 (Direct outcome link)**: Every trusted triage reply that acts
  on a finding states the exact decision it acted on by link to that
  decision, or states that it acted on no human decision. Publication
  rejects a reply that omits or misstates this for its thread. A trusted
  reply is one that existing rules recognize as triage output (trusted
  author and workflow attribution), unedited and not minimized.
- **FR-004 (One decision rule)**: One shared rule assigns every finding
  exactly one state: *needs a human*, *needs follow-through* (with the
  pending decision) or *handled*. A decision is handled only when a later
  trusted reply in the same thread links it and carries the outcome
  evidence its action requires (a verified fix, a reasoned rejection, a
  verified existing fix or an answered question). `triage: <instructions>`
  requires a verified fix or a reasoned `Not applied: <reason>`; an
  acknowledgment alone is not evidence. An apply request is not proof of
  a fix, and thread resolution is never outcome evidence, including for
  `triage: reject`. A trusted reply in the new format that doesn't link a
  decision leaves that decision *needs follow-through*, for a later round
  to carry out. Gates, sweep, triage pre-check, the locked snapshot and
  publication MUST call one shared Python implementation of this rule
  from the trusted harness and agree on every finding for the same
  observation. The pre-check's JavaScript copy is removed.
- **FR-005 (No round inference)**: Remove the round-boundary inference and
  both label-history reads used to attribute decisions, from every reader
  that has them. With the rule of FR-004, no reader requests lock history
  to decide a finding's state. Keep the live `sdd:review-triage` lock for
  mutual exclusion and cleanup, and the locked-round claim checks of
  FR-010. Add no fallback, third history, vote,
  switch, dual-run period or background migration.
- **FR-006 (Revalidate before writing)**: Before the locked snapshot and
  before publication, re-read the relevant decision and PR revision. If a
  newer decision, an edit, a new head or a changed thread affects a
  finding, publish nothing for it that relies on the old decision; the
  newer decision stays pending. A repeated delivery of the same dispatch
  or publication repeats no work.
- **FR-007 (Edited decisions)**: A decision edited after a trusted reply
  linked it makes the finding *needs a human*: it blocks, links the
  finding and asks for a fresh, explicit decision through the same inline
  or grouped path. The edited text is never carried out and the earlier
  outcome no longer counts as handled. An edit before any linked reply
  keeps today's rule: the latest wording governs and publication stops if
  it changed during the round.
- **FR-008 (Legacy findings)**: Resolve a legacy finding directly when
  existing evidence links its decision: a grouped audit line, an inline
  recheck line or a handoff receipt. Otherwise, a legacy decision that a
  later trusted reply does not link is *needs a human*: block, link the
  finding and ask for a fresh explicit decision through the same inline or
  grouped path. No other legacy evidence counts as a link: no inference
  from a reply's outcome kind, timing or round. No blanket
  grandfathering.
- **FR-009 (Stop safely)**: If the set of findings, a decision's
  authority, a reply's trust or the needed evidence cannot be established,
  the affected check stops visibly with a recovery step before any count,
  dispatch, write or “no work” result. Never retry triage to repair a read.
  Preserve lock cleanup.
- **FR-010 (Grouped claims)**: Grouped claims keep their selection,
  single-use code, status codes, recovery rules and manual reset. Grouped
  selection reads only whether the live `sdd:review-triage` label is on
  the PR, never lock history. Preparation, publication and recovery keep
  their #253 [lock-sequence checks](../253-recover-grouped-claims/contracts/lock-sequence.md)
  as mutual exclusion for the locked round; they never decide a finding's
  state.
- **FR-011 (Preserve boundaries)**: Preserve every human gate, higher
  priority hold (including #185), CI, branch protection, merge queue and
  permission boundary. Keep gates' outputs (`unresolved`, `escalated`,
  `escalated_ids`), the pre-check's `needs_triage` and the sweep's
  dispatch rules, except where they depended on round starts or on
  thread resolution as evidence. One such change is deliberate: a
  `triage: reject` in a resolved thread no longer counts as carried out
  by the resolution (#109). It stays *needs follow-through* until a
  linked `Not applied: <reason>` reply.
- **FR-012 (Documentation)**: Update the review process docs and the
  decision contract with one inline, one grouped and one legacy example,
  and list the code paths and GitHub API calls removed. Keep generated
  workflow copies consistent with their sources.

### Key Entities

- **Finding occurrence**: A review thread on this PR, its root comment and
  the trusted escalation asking for a decision, if any.
- **Decision**: An authorized person's inline `triage:` reply or grouped
  command, bound to one occurrence.
- **Outcome receipt**: A trusted triage reply that links the decision it
  acted on (or states none) and carries the outcome evidence.
- **Finding state**: *needs a human*, *needs follow-through* or *handled*.
- **Live lock**: The `sdd:review-triage` label, held during a round for
  mutual exclusion; no longer evidence of what a round read.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Offline synthetic cases cover missing and reordered lock
  events, two decisions on different threads, a response during triage,
  stale and edited replies, an unauthorized actor, a wrong PR, missing and
  partial evidence, superseded and reopened findings, automatic thread
  resolution, grouped partial completion and repeat delivery. In every
  case all five readers report the same pending finding IDs and actions,
  compared by ID, not by totals.
- **SC-002**: With 0 and with 1,000 unrelated lock events, every reader
  reports identical finding states and makes zero lock-history requests to
  attribute decisions.
- **SC-003**: Every incomplete or unverifiable case stops visibly with zero
  downstream writes or dispatches based on that read and no stranded lock.
- **SC-004**: For each legacy finding that cannot be tied to its decision,
  the maintainer sees a link to that finding and exactly one action, and
  answering it once clears that finding without touching any other.
- **SC-005**: The docs show one inline, one grouped and one legacy example
  and list the removed code paths and API calls.

## Assumptions

- The decision contract is written in this feature's `contracts/`; docs
  link it. Earlier features' directories are not edited.
- Inline and grouped syntax, the decision index, grouped status codes and
  the 30-reply limit stay as they are; only how an outcome is tied to its
  decision changes.
- Retry budgets (#181), batch reporting (#180), recovery (#267) and
  code-review scheduling (#271) are out of scope. Shared edits are
  coordinated with #185; #278's diagnostic is independent.
- Offline synthetic fixtures are the proof; no live run is authorized.
