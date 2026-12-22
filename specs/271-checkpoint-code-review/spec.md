# Feature Specification: Request Copilot code review at completed SDD checkpoints

**Feature Branch**: `marvinbuss-checkpoint-copilot-reviews`

**Issue**: #271

**Created**: 2026-12-22

**Status**: Draft

**Input**: [Issue #271](https://github.com/PerfectThymeTech/agentic-engineering/issues/271):
"Request Copilot code review at completed SDD checkpoints instead of every push".

## Context: what already exists

This feature changes request timing only. It reuses these existing mechanisms
and adds no new service, state store, scheduler or permission:

| Mechanism | What it does today | Source |
| --- | --- | --- |
| Ruleset rule `copilot_code_review` | `review_on_push: true`, `review_draft_pull_requests: false`: a review on leaving draft and again on **every** push | `tooling/repo/rulesets/main.json` |
| Native setting without *Review new pushes* | GitHub requests one automatic review per pull request ("Copilot will only review the pull request once") | GitHub Docs, *Configuring code review by GitHub Copilot* |
| Spec-conformance review, step 1 | Requests Copilot code review once if no Copilot review or pending request exists | `.github/workflows/sdd-spec-review.md` |
| CI recovery | After a verified repair and passing CI, requests a missing Copilot review on the repaired head (once per head) | `tooling/ci/ci_recovery.py` `missing_review`, `tooling/ci/ci_recovery_github.py` `request_review` |
| Human re-request | A person selects *Re-request review* for Copilot, or `gh pr edit --add-reviewer @copilot` | GitHub UI |
| Triage sweep | Waits for a requested Copilot review and dispatches triage for its threads | `tooling/ci/triage_sweep.py` |
| Timeline `review_requested` events | Record who requested a Copilot review and when | GitHub REST timeline |

Observed problem: with `review_on_push: true`, pushes that change nothing a
reviewer needs to see (for example triage recording its round in the ledger,
[#224](https://github.com/PerfectThymeTech/agentic-engineering/commit/fa06449a3b7f20a82b945591eb079ba3904d79a4),
[#234](https://github.com/PerfectThymeTech/agentic-engineering/commit/e799f93c29d294ba8efc26f1e8acf80bcd58964f))
and merges of `main` each start a new full Copilot review.

Today nothing checks that the final material revision actually received a
completed Copilot review; `review_on_push` only *requests* one per push.

Out of scope and owned elsewhere:

- What the spec-conformance review covers and when it repeats: #184.
- Per-finding retry and escalation accounting after round three: #181.
- Batched acknowledgment receipts and removal of ledger-only commits: #180.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One review per completed increment (Priority: P1)

A maintainer marks a converged SDD pull request ready. Copilot reviews it once.
Later pushes that are only bookkeeping (ledger counters, merges of `main` that
leave the pull request's net change unchanged) don't start another review.

**Why this priority**: It removes the redundant reviews the issue reports and
needs no new logic beyond turning off per-push requests.

**Independent Test**: Replay a recorded pull request timeline offline: one
ready event and several later bookkeeping pushes produce exactly one
automatic Copilot review request.

**Acceptance Scenarios**:

1. **Given** a draft SDD pull request, **When** it leaves draft, **Then**
   exactly one Copilot code review is requested for that head, and a pending
   or completed request for the same checkpoint is reused rather than repeated.
2. **Given** a ready pull request already reviewed by Copilot, **When**
   several intermediate or bookkeeping-only pushes land, **Then** no new
   automatic Copilot review is requested for them.
3. **Given** duplicate events for the same checkpoint (for example the
   ready event and the spec review's request, or two sweep runs), **When**
   they are processed, **Then** at most one Copilot review request exists for
   that checkpoint.

---

### User Story 2 - One recheck after a consolidated repair (Priority: P1)

Review triage applies several findings in one round and pushes them together.
Copilot reviews the resulting head once, not once per fix and not again for
the round's ledger update.

**Why this priority**: Without it, turning off per-push review would leave
repairs unreviewed.

**Independent Test**: Offline replay of a triage round that pushes fixes and
then a ledger update: one re-review request for the repaired head.

**Acceptance Scenarios**:

1. **Given** a triage round that pushed at least one material fix, **When**
   the round finishes, **Then** one Copilot re-review is requested for the
   repaired head unless one is already pending or completed for it.
2. **Given** a triage round that only replied, rejected or escalated
   (no material push), **When** it finishes, **Then** no re-review is requested.
3. **Given** a verified CI repair, **When** CI passes, **Then** the existing
   CI-recovery request remains the only automatic request for that head.

---

### User Story 3 - The final material revision is always reviewed (Priority: P1)

A late material edit arrives after the last Copilot review (a developer
follow-up, a human push or a conflict resolution). The maintainer can see,
before merging, that the final material revision has no completed independent
code review, and what to do.

**Why this priority**: The issue requires independent coverage of the final
material revision; fewer automatic requests must not reduce it.

**Independent Test**: Offline: a late material edit after the last reviewed
revision yields "review required" with the exact next step; a bookkeeping-only
change after it yields "covered".

**Acceptance Scenarios**:

1. **Given** the last completed Copilot review covers revision R, **When** the
   head differs from R only by bookkeeping as defined in FR-004, **Then** R's
   review covers the head.
2. **Given** the head differs materially from R, or coverage can't be
   determined, **When** the pull request is evaluated, **Then** the result is
   "review required" and names the next step [NEEDS CLARIFICATION: blocking
   required check or advisory status (Q1)].
3. **Given** any coverage result, **When** required checks run, **Then** they
   still run and are evaluated on the current head.

---

### User Story 4 - A bounded number of automatic cycles (Priority: P2)

After three automatic Copilot review cycles for an increment, automation stops
requesting and asks a person for one concrete decision. People can still
request a review at any time.

**Why this priority**: Bounds cost; the round limit in triage already bounds
the decisions, but not the review requests.

**Independent Test**: Offline: a fourth automatic request is suppressed and
one decision notice is produced; a person's request is never suppressed.

**Acceptance Scenarios**:

1. **Given** three automatic Copilot review requests for the increment,
   **When** another checkpoint would request one, **Then** no request is
   made and one notice asks a person to re-request review or stop.
2. **Given** the budget is exhausted, **When** a person requests a Copilot
   review, **Then** the request stands and is not counted as automatic.
3. **Given** the budget is exhausted, **When** the final material revision
   is unreviewed, **Then** it remains "review required"; the limit never
   counts as acceptance.

### Edge Cases

- The reviewed commit is no longer reachable (force push or history rewrite):
  coverage is uncertain, so "review required".
- A merge of `main` with conflict resolution changes the pull request's net
  change: material.
- A merge of `main` that leaves the net change identical: bookkeeping.
- A pending Copilot request exists when a new checkpoint arrives: reuse it;
  the completed review then covers only the commit it names.
- A Copilot review completes with no findings: triage doesn't run, but the
  coverage result must still update.
- `sdd:exempt` pull requests follow the same timing.
- A personal *automatic review* setting of a pull request author can still
  request reviews on push; this feature can't suppress it and doesn't need to.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Leaving draft MUST lead to exactly one Copilot code review
  request for the pull request's head, using the native automatic review and
  the existing spec-review fallback; a pending or completed request for the
  same checkpoint MUST be reused.
- **FR-002**: After readiness, intermediate pushes (tasks, replies, ledger
  updates, merges of `main`) MUST NOT by themselves cause an automatic Copilot
  review request.
- **FR-003**: At a consolidated repair checkpoint (a triage round or a
  verified CI repair that pushed material changes) the automation MUST request
  at most one Copilot re-review for the resulting head, and none when one is
  already pending or completed for it. Duplicate events MUST NOT create
  additional requests.
- **FR-004**: A revision MUST count as bookkeeping-only relative to the last
  reviewed revision only when a content comparison proves it: the pull
  request's net change against its base is identical, or differs only in
  [NEEDS CLARIFICATION: which ledger content counts as bookkeeping (Q2)].
  A file name alone MUST NOT prove it. Any other difference, or a comparison
  that can't be computed, MUST count as material.
- **FR-005**: The final material revision MUST have a completed independent
  Copilot code review before it can be merged, shown with the reviewed
  revision and the next step when missing.
- **FR-006**: Automatic Copilot review requests MUST stop after three for the
  increment [NEEDS CLARIFICATION: what resets the count (Q4)]. At the limit
  the automation MUST post one notice with one concrete decision for a person,
  MUST NOT treat the limit as acceptance, and MUST NOT count or block a
  person's own request.
- **FR-007**: The count in FR-006 MUST reuse existing records (the pull
  request timeline's review requests) rather than a new store, and MUST be
  independent of triage round counts (#181) and receipts (#180).
- **FR-008**: The feature MUST NOT change when or what the spec-conformance
  review reviews (#184).
- **FR-009**: Required checks MUST remain evaluated on the current head;
  CI, unresolved review threads, open findings and the human merge decision
  MUST keep their current effect.
- **FR-010**: The live ruleset MUST stay unchanged by this feature. The
  documented rollout MUST keep per-push review until the replacement is proven
  and a maintainer separately authorizes the switch, and MUST state how to
  revert it.
- **FR-011**: Focused offline tests MUST demonstrate: initial review,
  several intermediate pushes, one repair checkpoint, duplicate events, a
  bookkeeping-only change, a late material edit, and an exhausted budget.

### Key Entities

- **Checkpoint**: a head revision at which automation may request review:
  readiness or a consolidated repair.
- **Reviewed revision**: the commit named by the latest completed Copilot
  review.
- **Coverage result**: covered, review required, or pending, for the current
  head relative to the reviewed revision.
- **Automatic request**: a Copilot review request made by automation (not a
  person), counted toward the budget.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the offline replay of a pull request with one readiness, five
  intermediate or bookkeeping pushes and one repair round, exactly two
  automatic Copilot review requests are made (readiness and repair), compared
  with seven or more under per-push review.
- **SC-002**: In every offline scenario with a late material edit, the result
  is "review required" until a completed review names that revision.
- **SC-003**: No offline scenario produces a fourth automatic request for an
  increment, and every exhausted-budget scenario produces exactly one decision
  notice.
- **SC-004**: The existing harness tests keep passing, and the live ruleset
  and repository settings are unchanged by the pull request.

## Assumptions

- With *Review new pushes* off, the native rule requests one review when a
  non-draft pull request first qualifies (GitHub Docs). The plan verifies this
  against a test pull request only after separate rollout authorization.
- Requesting a Copilot review from automation uses an existing path (gh-aw's
  `add-reviewer` safe output or the existing relay token); no new permission.
- #180 may later remove ledger-only commits; this feature must work before and
  after it.
- The triage round limit (three summaries) stays as is; #181 may change it.
