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

- Q: Once every safety check passes for an expired failed request, which sweep may offer a fresh decision? → A: [Q1 A](questions.md#answers-p5250f46e). The next eligible routine or targeted sweep for the PR; no separate maintainer request.
- Q: How should the existing run summary show a blocked grouped decision at a glance? → A: [Q2 A](questions.md#answers-p5250f46e). One line: stage, reason, next actor and action.
- Q: If the PR, the original response or its author's access changes after a round failed without publishing, may the sweep still offer a fresh decision? → A: [Q3 A](questions.md#answers-p5b00fdcb). Yes; the fresh index shows the current findings.
- Q: When the sweep cannot prove a failed claim is safe to retire, what reset should the status tell a maintainer to use? → A: [Q4 A](questions.md#answers-p5b00fdcb). After confirming the round ended without publishing, delete the decision index; the next sweep posts a fresh one.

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
is proven spent with no published work.

**Why this priority**: A stalled index hides work; premature reuse can duplicate it.

**Independent Test**: Sweep before and after expiry with terminal, active,
missing and conflicting evidence. Repeat each event and deliver it late.

**Acceptance Scenarios**:

1. **Given** an expired claim, a failed round that stopped before
   publication and whose run, attempt and lock pair are proven to belong to
   this exact claim, complete proof of no effects and proven exclusive
   writer control through the final check and write, **when** recovery is
   eligible, **then** refresh the same index once with a new code and current
   outstanding findings. Only a new authorized response can request work. No
   previous response becomes valid again. [NEEDS CLARIFICATION: Q18, whether
   automatic retirement stays in this feature when the current contract
   cannot prove the binding or exclusive control]
2. **Given** an unexpired claim, a live or unaccounted attempt, missing
   release, or uncertain effects, **when** recovery is considered, **then**
   preserve the claim and all blockers. Changes by others after the
   failure, such as new commits, an edited or deleted response or changed
   access, do not block recovery on their own; the fresh index shows the
   current findings.
3. **Given** publication started, failed, or partly succeeded, **when** a
   sweep runs, **then** this recovery path neither retires the claim nor
   continues publication. Direct the maintainer to confirm the actual
   effects, then delete the decision index so the next sweep posts a fresh one.
4. **Given** a lost refresh confirmation or a concurrent change, **when**
   another sweep runs, **then** confirm current state before acting. Never
   overwrite a newer decision or issue a second replacement for the same claim.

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
- The final index reread can fail, return malformed data, or show a
  verified replacement; these are different outcomes.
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
  At recovery prove the same acquisition and its release by the bound
  round, with no other acquisition between them and none still held.
  Binding means trusted evidence ties the exact claim locator, the run, the
  attempt and the lock acquire and release pair to each other. A run, an
  attempt or a lock pair not proven to belong to this claim proves nothing
  about it. Include events at the boundary; block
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
  also report unbound or unclassified runs and an unreadable final index.
- **FR-004**: Show the stage, first proven reason, next actor and corrective
  step on one line in the PR's existing sweep summary row and in the
  failing step's error. Distinguish waiting, unverifiable run, possible
  publication and fresh choice. Expose no private identifiers, raw history,
  submitted content, codes in diagnostics or credentials. Do not update the
  claim's age or authority merely to report failure. Every stopped grouped
  decision the sweep evaluates gets exactly one line, including a failed
  lookup that would otherwise leave no status.
- **FR-005**: Retire a failed claim only with all of the following:
  expiry of the existing three-hour protection window; one terminal failed
  run whose claim locator, attempt and lock acquire and release pair are
  proven bound to this claim (FR-002); every attempt of every #N triage
  run since the claim accounted for and classified; proof that publication
  never began, including by any run whose kind cannot be determined; complete
  confirmation of zero effects from this claim (including pushes, replies,
  handoffs and resolutions); and exclusive writer control proven through
  the final evidence check and the write, so no active, queued or competing
  writer can start in between. Retain the claim whenever any of these is
  unproven. Evaluate a spent claim on recovery evidence alone: the original
  response's current state or lookup neither blocks nor enables recovery.
  Changes by others after the failure do not block recovery. Never unlock
  work. The next eligible routine or targeted sweep for the PR performs
  recovery. [NEEDS CLARIFICATION: Q18, how this feature proceeds when the
  current contract cannot prove the binding or exclusive control]
- **FR-006**: Only on full proof, retire once in the existing index and
  require a fresh decision. Do not dispatch, retry, publish outcomes, change
  findings or clear gates on that basis. Immediately before any write that
  retires a claim, reread the live index: a readable, changed index is a
  verified replacement and is skipped without a write or status; an
  unreadable or malformed reread retains the claim and reports why. Keep
  attempted publication, unknown or partial effects and unproven bindings
  blocked for separate verified reconciliation; their status names the
  manual reset: after confirming the round ended without publishing, a
  maintainer deletes the decision index and the next sweep posts a fresh
  one. Preserve normal completed-round handling, except that a run whose
  kind cannot be determined is handled as Q19 decides. [NEEDS
  CLARIFICATION: Q19]
- **FR-007**: Document the operator steps for waiting, restoring evidence,
  confirming possible effects, the manual reset and answering a newly
  issued selection. Replies already posted to threads remain the record of
  completed work. Reproduce the failure offline first using synthetic data,
  not live actions.

### Key Entities

- **Claim**: one consumed human response bound to the exact selection,
  revision and review round; not continuing permission to act.
- **Recovery evidence**: independent history, ownership, termination and
  publication facts needed to retire a claim, never a substitute decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every incomplete or conflicting relevant history in the
  offline matrix blocks the affected action; all intact controls retain
  existing behavior, including one and 30 entries.
- **SC-002**: Each isolated refusal yields its distinct reason, stage,
  responsible actor and safe next action, with zero sensitive disclosures.
- **SC-003**: The first eligible recovery produces one fresh selection, and
  every claim whose binding, no-publication proof or exclusive control is
  unproven is retained with its status.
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
  handling. Any new trust source or coordination is a human choice (Q18).
