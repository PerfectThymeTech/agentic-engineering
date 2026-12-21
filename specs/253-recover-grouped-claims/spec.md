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

1. **Given** an expired claim, a uniquely bound failed round that stopped
   before publication, complete proof of no effects and no competing writer,
   **when** recovery is eligible, **then** refresh the same index once with
   a new code and current outstanding findings. Only a new authorized
   response can request work. No previous response becomes valid again.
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
  Include events at the boundary; block
  ambiguous ordering. Recheck before writes. Do not weaken routine checks
  or require unrelated historical totals to match.
- **FR-003**: Fail closed on missing, contradictory, stale or unbounded
  evidence. Distinguish routine coverage from grouped evidence. Report
  stable, separate reasons for missing or changed selection, claim mismatch,
  selected response mismatch, incomplete or disagreeing lock history,
  missing, repeated or wrong-owner lock, unverifiable original, changed
  checkout or threads, invalid outputs and unavailable authority.
  Preserve the actual cause even when selection itself checks the claim.
- **FR-004**: Show the stage, first proven reason, next actor and corrective
  step on one line in the PR's existing sweep summary row and in the
  failing step's error. Distinguish waiting, unverifiable run, possible
  publication and fresh choice. Expose no private identifiers, raw history,
  submitted content, codes in diagnostics or credentials. Do not update the
  claim's age or authority merely to report failure.
- **FR-005**: Require expiry of the existing three-hour protection window,
  one proven corresponding terminal failed run that took and released the
  claim's lock, all attempts accounted for, proof publication never began
  and complete confirmation of zero effects from this claim (including
  pushes, replies, handoffs and resolutions). Changes by others after the
  failure do not block recovery. Reconfirm no active, queued or competing
  writer under existing exclusive control. Never unlock work.
  The next eligible routine or targeted sweep for the PR performs recovery.
- **FR-006**: Only on full proof, retire once in the existing index and
  require a fresh decision. Do not dispatch, retry, publish outcomes, change
  findings or clear gates on that basis. Keep attempted publication and
  unknown or partial effects blocked for separate verified reconciliation;
  their status names the manual reset: after confirming the round ended
  without publishing, a maintainer deletes the decision index and the next
  sweep posts a fresh one. Preserve normal completed-round handling.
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
- **SC-003**: The first eligible recovery produces one fresh selection.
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
