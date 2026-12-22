# Feature Specification: Recover failed grouped review claims

**Feature Branch**: `marvinbuss-grouped-review-claim-recovery`

**Issue**: #253

**Created**: 2026-12-21

**Status**: Draft

**Input**: [Bug #253](https://github.com/PerfectThymeTech/agentic-engineering/issues/253).
On #224 a 30-item request stopped in locked preparation. The refusal did
not identify the failed check. A later refresh retired the claim, not the
findings. Archived counts indicate that one hosted history never showed
the round's lock events, but no log records the failed check. The cause of
the omission is the subject of #241.

Restores [FR-003, FR-004 and FR-008 of #154](../154-review-evidence-decisions/spec.md#functional-requirements):
show the next action, reject stale or replayed decisions, and make uncertainty
actionable without repeating effects. Preserve [#215's resolved-thread
checks](../215-fix-review-history/spec.md#functional-requirements); these
do not by themselves establish the history of a grouped claim.

**Design revision (PR #266 review)**: Nine escalated review findings (E1–E9,
mapped in [research.md](research.md#pr-266-review-findings)) showed that the
implemented recovery treated evidence as proof that FR-002 and FR-005 did not
allow. A failed run was not tied to the exact claim, the lock pair was not
tied to that run, unclassified runs could hide publication, and the sweep had
no exclusive writer control at the final check and write. This revision
states those obligations explicitly and retains the claim whenever any of
them is unproven.

## Clarifications

### Session 2026-12-21

- Q: Once every safety check passes for an expired failed request, which sweep may offer a fresh decision? → A: [Q1 A](questions.md#answers-p5250f46e). The next eligible routine or targeted sweep for the PR; no separate maintainer request. *Superseded by Q18 A: this delivery has no automatic retirement.*
- Q: How should the existing run summary show a blocked grouped decision at a glance? → A: [Q2 A](questions.md#answers-p5250f46e). One line: stage, reason, next actor and action.
- Q: If the PR, the original response or its author's access changes after a round failed without publishing, may the sweep still offer a fresh decision? → A: [Q3 A](questions.md#answers-p5b00fdcb). Yes; the fresh index shows the current findings. *Superseded by Q18 A.*
- Q: When the sweep cannot prove a failed claim is safe to retire, what reset should the status tell a maintainer to use? → A: [Q4 A](questions.md#answers-p5b00fdcb). After confirming the round ended without publishing, delete the decision index; the next sweep posts a fresh one.

### Session 2026-12-21 (PR #266 review revision)

- Q: With no workflow change and no evidence binding a failed run to the exact claim or giving the sweep exclusive writer control, how should this feature handle failed-before-publication claims? → A: [Q18 A](questions.md#answers-p794f0d69). Retain every failed claim; after the three-hour window the status names the manual reset. Automatic retirement moves to [#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267). This supersedes Q1 and Q3.
- Q: How should a run of unknown kind (grouped or inline) affect rotation? → A: [Q19 A](questions.md#answers-p794f0d69). Block every rotation when its publisher ran in any attempt, success included; incomplete evidence is unverifiable; a run whose publisher never ran does not block.
- Q: How should a new selection report an original response that cannot be read? → A: [Q20 A](questions.md#answers-p794f0d69). `original_unverified` at the selection stage; nothing is claimed.

### Session 2026-12-22 (review finding E5009900275)

- Q: How should a sweep finish a completed grouped round when no supported coordination can stop a person's edit landing between the live-index reread and the rotation write? → A: [Q23 A](questions.md#answers-pf7ad17c9). Never rewrite a claimed index. A completed round keeps the claim, makes no index write and reports `recovery: rotation_unproven`; a maintainer confirms the round's replies and deletes the decision index so the next sweep posts a fresh one. This replaces the live-index reread and the completed-round rotation of FR-006.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust only the current round (Priority: P1)

A reviewer submitting one decision for several findings needs the same
selection protected through preparation and publication.

**Why this priority**: A missing later round can make a spent request look valid.

**Independent Test**: Replay a 30-item request offline. Vary the history of
the claim without changing the earlier replies that determine outstanding work.

**Acceptance Scenarios**:

1. **Given** an intact current selection and no competing writer, **when**
   both histories prove the expected sequence at each stage, **then** this
   check permits normal validation, never automatic resolution.
2. **Given** identical routine results, **when** one history misses the
   current or a subsequent start, **then** stop the affected grouped action,
   even if the other history alone would allow it.
3. **Given** only older differences, **when** every required earlier boundary
   and the complete relevant sequence are independently proven, **then**
   totals alone neither block nor authorize the action.

---

### User Story 2 - Know why an action stopped (Priority: P1)

A maintainer needs to distinguish an invalid selection from unavailable
evidence without inspecting another person's history.

**Why this priority**: Repeating a request cannot fix missing evidence.

**Independent Test**: Change one prerequisite at a time, then several together,
and inspect the reported stage, reason, next actor and safe action.

**Acceptance Scenarios**:

1. **Given** changed entries, a different claim, a mismatched response
   reference, zero or multiple starts, or an unverifiable original, **when**
   validation stops, **then** identify the first established blocker and do
   not claim that later checks ran.
2. **Given** missing evidence or an active round, **when** a sweep cannot
   retire the claim, **then** distinguish a wait from a need to reconcile.
   Never present an uncertain decision as complete or ask for a replay.

---

### User Story 3 - Request a fresh decision safely (Priority: P1)

After a failed round, a maintainer can make a new choice once the old one
is confirmed spent with no published work. In this delivery the sweep never
retires a failed claim itself (Q18); it says when and how to reset.

**Why this priority**: A stalled index hides work; premature reuse can duplicate it.

**Independent Test**: Sweep before and after expiry with terminal, active,
missing and conflicting evidence. Repeat each event and deliver it late.

**Acceptance Scenarios**:

1. **Given** an expired claim whose rounds all ended without publication
   starting, **when** a sweep runs, **then** keep the claim, write nothing,
   and report one status line that names the manual reset. After a
   maintainer confirms nothing was published and deletes the decision
   index, the next sweep posts a fresh index with a new code and the current
   findings. Only a new authorized response can request work. No previous
   response becomes valid again.
2. **Given** an unexpired claim, a live or unaccounted attempt, a held
   lock, or uncertain effects, **when** a sweep evaluates the claim, **then**
   preserve the claim and report a wait or the blocker. The original
   response's current state or lookup is not part of this evaluation.
3. **Given** publication started, failed, or partly succeeded, **when** a
   sweep runs, **then** this recovery path neither retires the claim nor
   continues publication. Direct the maintainer to confirm the actual
   effects, then delete the decision index so the next sweep posts a fresh one.
4. **Given** a completed round, a repeated or delayed sweep or a concurrent
   change, **when** a sweep evaluates the claim, **then** keep the claim,
   write nothing and report `rotation_unproven` with the manual step: confirm
   the round's replies, then delete the decision index so the next sweep
   posts a fresh one (Q23). Never rewrite a claimed index, overwrite a newer
   decision or issue a replacement for the same claim.

### Edge Cases

- Equal timestamps, repeated pages, incomplete reads, reordered events,
  differing identities at identical times and interrupted reads cannot
  establish an ambiguous order. Counts alone are insufficient.
- Include changes to unselected entries, competing or edited responses,
  withheld permissions, repeated attempts, later locks and delayed releases.
- A skipped publisher alone, empty replies, elapsed time, a failure result,
  or an absent lock alone does not prove no effects or exclusive ownership.
- A run that reached the grouped binding step proves only that it received
  some locator, not this claim's: a delayed dispatch for an older claim
  fails the same way. A visible acquire and release pair may belong to an
  unrelated inline round.
- A run whose kind (grouped or inline) cannot be determined may still have
  published. A triage round can start while the sweep collects evidence.
- A person can edit the index between any read and a later write, and
  GitHub offers no conditional comment update, so no sweep write to a
  claimed index can be proven not to overwrite a newer decision (Q23).
- A spent claim's original response can be edited, hidden or unreadable;
  that neither blocks nor enables recovery. An unreadable original during
  a new selection must not be claimed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Preserve the whole current selection, explicit 1-30 distinct
  eligible entries, single-use code, newest eligible original unedited
  human response, current unblocked write access, claim, reference, branch,
  revision, locked threads, output checks and existing limits. Preserve
  inline decisions, independent review and unrelated blockers.
- **FR-002**: Independently establish complete ordered lock evidence for
  this decision at selection, locked preparation, publication and recovery.
  At selection exclude conflicting work; under lock require exactly one
  matching acquisition since the claim, still owned by the original round.
  At recovery the lock history only decides whether to wait or which
  reason to report; it never retires a failed claim. Binding means trusted
  evidence ties the exact claim locator, the run, the attempt and the lock
  acquire and release pair to each other. A run, an attempt or a lock pair
  not proven to belong to this claim proves nothing about it. In this
  delivery the only binding relied on is a successful publication, whose
  live-claim check proves it; other binding evidence belongs to #267. Include events at the boundary; block
  ambiguous ordering. Recheck before writes. Do not weaken routine checks
  or require unrelated historical totals to match. The grouped lock-history
  read never issues a request beyond its ten-page limit: when the last
  allowed page reports more, the history is incomplete.
- **FR-003**: Fail closed on missing, contradictory, stale or unbounded
  evidence. Distinguish routine coverage from grouped evidence. Report
  stable, separate reasons for missing or changed selection, claim mismatch,
  selected response mismatch, incomplete or disagreeing lock history,
  missing, repeated or wrong-owner lock, unverifiable original, changed
  checkout or threads, invalid outputs and unavailable authority.
  Preserve the actual cause even when selection itself checks the claim.
  At selection, an original response that cannot be read is not claimed and
  is reported separately from a verified edited or hidden one. At recovery,
  also report unbound or unclassified runs and a completed round whose
  index the sweep does not rewrite (`rotation_unproven`).
- **FR-004**: Show the stage, first proven reason, next actor and corrective
  step on one line in the PR's existing sweep summary row and in the
  failing step's error. Distinguish waiting, unverifiable run, possible
  publication and fresh choice. Expose no private identifiers, raw history,
  submitted content, codes in diagnostics or credentials. Do not update the
  claim's age or authority merely to report failure. An unreadable original
  at selection is `original_unverified` at that stage (Q20). Every stopped grouped
  decision the sweep evaluates gets exactly one line, including a failed
  lookup that would otherwise leave no status.
- **FR-005**: Never retire a failed claim automatically (Q18). Retiring one
  would need expiry, a failed run whose claim locator, attempt and lock
  acquire and release pair are proven bound to this claim (FR-002), every
  attempt of every #N triage run accounted for and classified, proof that
  publication never began, complete confirmation of zero effects and
  exclusive writer control through the final check and write. The current
  contract cannot prove the binding or the exclusive control, so this is
  [#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267).
  Instead, retain the claim. Wait while a round is unfinished, the lock is
  held or the claim is within the existing three-hour window. After that,
  report the manual reset, or the specific blocker when evidence is
  incomplete or publication may have started. Evaluate a spent claim on
  recovery evidence alone: the original response's current state or lookup
  neither blocks nor enables anything. Never unlock work.
- **FR-006**: Never rewrite a claimed index (Q23). A completed round is
  exactly one grouped run since the claim whose `safe_outputs` succeeded.
  Before reporting it, account for every run of unknown kind (grouped or
  inline): any whose publisher ran in any attempt, success included, is
  possible publication (`publication_possible`), and incomplete job evidence is unverifiable (Q19).
  A completed round with no such blocker keeps the claim, makes no index
  write and reports `rotation_unproven`; its status names the manual step:
  confirm the round's replies, then delete the decision index so the next
  sweep posts a fresh one. Do not dispatch, retry, publish outcomes, change
  findings or clear gates. Keep attempted publication, unknown or partial
  effects and every failed claim blocked for manual reconciliation; their
  status names the manual reset: after confirming the round ended without
  publishing, a maintainer deletes the decision index and the next sweep
  posts a fresh one.
- **FR-007**: Document the operator steps for waiting, restoring evidence,
  confirming possible effects, the manual reset and answering a newly
  issued selection. Replies already posted to threads remain the record of
  completed work. Reproduce the failure offline first using synthetic data,
  not live actions.

### Key Entities

- **Claim**: one consumed human response bound to the exact selection,
  revision and review round; not continuing permission to act.
- **Recovery evidence**: independent history, ownership, termination and
  publication facts that decide whether a claim waits, is blocked, needs
  the manual reset or reports a completed round; never a substitute
  decision and, in this delivery, never grounds to retire a failed claim or
  rewrite a claimed index.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every incomplete or conflicting relevant history in the
  offline matrix blocks the affected action; all intact controls retain
  existing behavior, including one and 30 entries.
- **SC-002**: Each isolated refusal yields its distinct reason, stage,
  responsible actor and safe next action, with zero sensitive disclosures.
- **SC-003**: A completed round keeps its claim with a `rotation_unproven`
  status and zero index writes, and a deleted index yields one fresh
  selection. Every failed claim is retained with its status; the sweep
  never retires one itself.
  Repeated, delayed, overlapping or uncertain cases produce zero duplicate
  writes, replays, false resolutions or automatic unlocks.
- **SC-004**: A maintainer following the operator guidance can distinguish
  wait, reset and decide again in each scenario without raw logs.

## Assumptions

- Existing GitHub evidence, permissions, bounded PR-specific reads and
  writer controls are the limit. If even an older claim cannot be proven,
  it stays blocked. No new trust source, live experiment or activation.
- #241 concerns hosted history, #180 interrupted publication and model-free
  verification, #181 escalation and #252 repair authority. This change
  neither implements nor depends on those proposals. It does not establish
  the cause of another incident or authorize work on #224.
- While the hosted histories disagree about a claim's lock events (#241),
  the claim stays blocked with that reason. This change neither works
  around nor resolves the disagreement.
- Limits of the current contract (verified at revision `c0823e7`): this
  feature changes no workflow, and repository rules put any `.github/`
  change in a dedicated pull request. Within that contract, no existing
  trusted record names the claim locator a triage run checked (the run
  name carries only the PR number), and the sweep and event-triggered
  triage use separate concurrency groups with no shared mutex (triage
  adds its lock label without checking it). So a failed run cannot be
  bound to the exact claim, and the sweep cannot prove exclusive writer
  control. A grouped run whose publication succeeded is different: publication
  validates the live claim, so it proves the binding for completed-round
  handling. GitHub's issue-comment update (REST and GraphQL) has no
  conditional or versioned form, so no writer can refuse a stale write to
  the index; Q23 A therefore never rewrites a claimed index. Q18 A keeps
  this delivery inside that contract; a new trust
  source or coordination for automatic retirement is
  [#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267).
