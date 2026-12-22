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
| Timeline `review_requested` events | Record when a Copilot review was requested and by which account. Native ruleset requests carry a person's account, so only requests made with the workflow token (`github-actions[bot]`) are recognizable as automation | GitHub REST timeline |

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

## Clarifications

### Session 2026-12-22

Answers to presentation `P271-c1`, chosen by @marvinbuss in the Project
clarification form and relayed by the coordinator. The
[answer record](questions.md#answers) has the provenance. They are
clarification choices, not approval to implement or roll out.

- Q1: How is final coverage enforced? → A: Blocking. SDD gates fails on a
  ready SDD pull request until a completed Copilot review covers the final
  material revision (FR-005, US3).
- Q2: What counts as bookkeeping? → B: No change of the pull request's own
  (for example a clean merge of `main`), or differences confined to counter
  fields and appended History lines of the owning `gates.md`, checked line by
  line (FR-004).
- Q3: Who re-requests after a consolidated repair? → A: Triage's finish step,
  once per round that pushed material fixes; CI recovery keeps its existing
  request. Any other material edit is caught by Q1's check (FR-003).
- Q4: What does the budget of three count, and what resets it? → A: Requests
  made by automation since the pull request last became ready; a person's
  requests don't count (FR-006, FR-007).
- Q5: Does the shipped ruleset template change? → A: No. `main.json` keeps
  `review_on_push: true`; the one-line switch, its proof and its revert are
  documented for a separately authorized change (FR-010).

### Session 2026-12-22 (review round 1 escalations)

Decisions by @marvinbuss on the four escalated review threads of pull
request #273, in [one comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7951744368).
The [answer record](questions.md#clarify-round-2) has the provenance. They
change the design, so implementing them needs a fresh approval.

- E5017235565: Does a newer unsuccessful Copilot review invalidate an older
  qualifying one? → A later technical error doesn't erase valid coverage of
  the same material revision and never counts as coverage. Earlier coverage
  never overrides an outstanding change request: it blocks until a valid
  approval supersedes it or it is dismissed. Dismissed approvals never count.
  Ancestry and current-evidence checks stay (FR-005).
- E5017285032: What makes a triage round a material repair? → Its own
  before and after revisions prove a material change; a nonempty pushed SHA
  alone doesn't (FR-003).
- E5017285065: How do the two automatic requesters avoid duplicate or lost
  requests? → Coordinate them per pull request with existing GitHub controls,
  and refresh the evidence before requesting (FR-003, FR-006).
- E5017285043: Do ready fork pull requests get the refresh after a clean
  review? → Yes, from trusted check-only logic that admits forks to no write,
  triage or CI-recovery path and adds no permission (FR-005, US3.4).

### Session 2026-12-22 (review round 6 handoff)

Decision by @marvinbuss on the escalated review thread E5018566993, in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5019101863)
and [PR #273 comment 7956290205](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7956290205).
The [answer record](questions.md#clarify-round-3) has the provenance. It
changes the design, so implementing it needs a fresh approval.

- E5018566993: May a checkpoint request another automatic review while a
  Copilot change request is outstanding? → Only with positive evidence of a
  material repair since the revision that change request reviewed. Unchanged,
  bookkeeping-only and unproven heads get no request and use no slot; an
  unknown comparison is no proof. Pending, deduplication and budget checks
  still apply, and a request never clears the blocking verdict (FR-003,
  FR-005).

### Session 2026-12-22 (review round 11 handoff)

Decision by @marvinbuss on the escalated review thread
[E5023292708](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5023292708).
The [answer record](questions.md#clarify-round-4) has the provenance. It
changes the design, so implementing it needs a fresh approval.

- E5023292708: Does SDD gates refresh after a decisive Copilot change request?
  → Yes, check only: an earlier pass is evaluated again, not only a failed or
  cancelled run. The ownership and targeting checks stay, no permission is
  added, and a change request never counts as coverage (US3.6, FR-005).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One review per completed increment (Priority: P1)

A maintainer marks a converged SDD pull request ready. Copilot reviews it once.
Later pushes that are only bookkeeping (ledger counters, merges of `main` that
leave the pull request's net change unchanged) don't start another review.

**Why this priority**: It removes the redundant reviews the issue reports and
needs no new logic beyond turning off per-push requests. The benefit starts
only with the separately authorized ruleset switch (FR-010).

**Independent Test**: Replay a recorded pull request timeline offline: one
ready event and several later bookkeeping pushes produce exactly one
automatic Copilot review request.

**Acceptance Scenarios**:

1. **Given** a draft SDD pull request that Copilot hasn't reviewed, **When** it
   leaves draft, **Then** exactly one Copilot code review is requested, and a pending
   or completed request for the same checkpoint is reused rather than repeated.
2. **Given** a ready pull request already reviewed by Copilot and per-push
   review turned off, **When** several intermediate or bookkeeping-only pushes land, **Then** no new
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
   repaired head unless one is already pending or a completed one covers it.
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
   determined, **When** a ready pull request is evaluated, **Then** SDD gates
   fails with "review required", the last reviewed revision and the next step.
3. **Given** any coverage result, **When** required checks run, **Then** they
   still run and are evaluated on the current head.
4. **Given** SDD gates failed only because the review was outstanding, **When**
   a completed review with no findings arrives, **Then** the check is
   refreshed without a person or a push, also on a pull request from a fork.
5. **Given** an outstanding Copilot review that requests changes, **When** a
   ready pull request is evaluated, **Then** it is "review required" even if an
   earlier review covers the head, until a later Copilot approval supersedes
   the change request or it is dismissed.
6. **Given** SDD gates passed on the current head, **When** a Copilot review
   then requests changes, **Then** the check is evaluated again and fails
   without a person or a push, also on a pull request from a fork; **When**
   that change request is later dismissed, **Then** it is evaluated again.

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
- The latest Copilot review says it failed with an error and reviewed nothing:
  it is not a completed review, and it doesn't erase an earlier completed
  review, which still covers the head if nothing material changed since.
- A Copilot review requests changes after an earlier clean review: the change
  request blocks until a later Copilot approval or a dismissal; a later
  comment-only review doesn't supersede it.
- A Copilot review requests changes after SDD gates passed: the pass is stale.
  Until the check is evaluated again it still shows green; coverage and
  requests already treat the change request as outstanding.
- A Copilot approval that superseded a change request is dismissed: the change
  request is outstanding again, and a pass from in between is stale.
- A checkpoint arrives while a Copilot change request is outstanding: it
  requests nothing, uses no slot and posts no budget notice unless the head
  provably changed material content since the commit that change request
  reviewed. An unchanged or bookkeeping-only head, a missing or rewritten
  reviewed commit and a comparison that fails all request nothing; SDD gates
  stays blocked either way.
- A triage round pushes only bookkeeping while the head already lacks
  coverage for an earlier material edit: the round requests nothing; SDD gates
  still shows "review required".
- Someone pushes after a triage round's push and before its request: the
  round requests nothing for the newer head; SDD gates evaluates it.
- Triage's finish step and CI recovery reach the same pull request at the
  same time: one acts at a time, and each re-reads the evidence first.
- A ready pull request from a fork: a refresh only reruns its own existing SDD
  gates run; triage, CI recovery and every write path stay closed to it. If
  the run may belong to another pull request, a person reruns it.
- GitHub dismisses an earlier Copilot approval when a new Copilot review is
  requested: the dismissed review no longer covers anything, so an unneeded
  request would remove coverage. Requests are skipped when the head is covered.
- A verified CI repair waits for required checks before it requests a review,
  while SDD gates waits for that review: the missing review alone MUST NOT
  block the request for it.
- A pull request returns to draft and becomes ready again: existing coverage
  still counts. If material changed, the check asks a person to re-request;
  no extra automation does (Q3).
- Drafts, `sdd:exempt` pull requests, assessments and pull requests without a
  feature directory: the coverage check doesn't apply. Native request timing
  is the same for all of them.
- Automation is off or Copilot code review isn't available: the check still
  fails closed. A person requests the review and reruns SDD gates.
- A personal *automatic review* setting of a pull request author can still
  request reviews on push; this feature can't suppress it and doesn't need to.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Leaving draft for the first time MUST lead to exactly one Copilot
  code review request, using the native automatic review and
  the existing spec-review fallback; a pending or completed request for the
  same checkpoint MUST be reused.
- **FR-002**: Once per-push review is turned off (FR-010), intermediate pushes (tasks, replies, ledger
  updates, merges of `main`) MUST NOT by themselves cause an automatic Copilot
  review request.
- **FR-003**: At a consolidated repair checkpoint (a triage round or a
  verified CI repair that pushed material changes) the automation MUST request
  at most one Copilot re-review for the resulting head, and none when one is
  already pending or a completed one covers the head. The triage round's
  finish step and the existing CI-recovery request are the only requesters. Duplicate events MUST NOT create
  additional requests. A triage round counts as material only when FR-004's
  comparison between the round's own starting head and the commit it pushed
  says so, and it requests only while that pushed commit is still the head.
  Without the starting head, the round requests nothing: a pushed commit
  alone doesn't prove a material change.
  The two requesters MUST act one at a time per pull request, using existing
  GitHub controls, and MUST re-read the head, pending requests, reviews and
  budget evidence immediately before requesting or posting the notice.
  While a Copilot change request is outstanding (FR-005), neither requester
  MUST request, count a request or post the budget notice unless FR-004's
  comparison of the head against the commit that change request reviewed
  succeeds and finds a material difference. Here, unlike FR-004's coverage
  rule, a comparison that can't be computed proves nothing and blocks the
  request. Pending, deduplication and budget checks still apply after such a
  repair, and a request never supersedes the change request.
- **FR-004**: A revision MUST count as bookkeeping-only relative to the last
  reviewed revision only when a content comparison proves it: the revision
  equals the reviewed revision combined with a clean merge of its base, or
  differs from that only in the owning `gates.md`, and there only in counter
  fields (`clarify_rounds`, `analyze_passes`, `converge_passes`,
  `converge_gap_passes`, `review_rounds`), the `updated` date and appended
  History lines. Gate states, `awaiting`, approval fields, accepted risks,
  changed or removed History lines and `tasks.md` are material. A file name alone MUST NOT prove it. Any other difference, or a comparison
  that can't be computed, MUST count as material.
- **FR-005**: On a ready SDD pull request, SDD gates MUST fail until a
  completed Copilot code review covers the final material revision, and MUST
  show the last reviewed revision and the next step. Dismissed reviews,
  reviews that request changes and reviews that report an error are not
  completed coverage; an error doesn't erase an earlier completed review.
  An outstanding Copilot change request MUST block coverage until a later
  Copilot approval supersedes it or it is dismissed. The reviewed commit MUST
  be an ancestor of the head. The check MUST refresh after a review without
  findings, after a Copilot change request becomes outstanding, also when the
  check had passed, and after that change request is dismissed. Each such
  change MUST repeat any one run at most once. This includes a ready pull request
  from a fork, through check-only logic that grants forks no write, triage or
  CI-recovery path and no added permission. The check MUST apply in the merge
  queue to the pull request's own head.
- **FR-006**: Automatic Copilot review requests MUST stop after three for the
  increment, counted since the pull request last became ready for review. The
  request made at readiness counts as one. At the limit
  the automation MUST post one notice with one concrete decision for a person,
  MUST NOT treat the limit as acceptance, and MUST NOT count or block a
  person's own request.
- **FR-007**: The count in FR-006 MUST reuse existing records (the pull
  request timeline's review requests) rather than a new store. Automation
  outside readiness MUST request with the workflow token so its requests are
  recognizable. The first Copilot request after readiness counts as the
  readiness request, whichever account it shows. The count MUST be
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
  bookkeeping-only change, a late material edit, an exhausted budget, a
  checkpoint during an outstanding change request (unchanged, bookkeeping-only,
  unproven, moved and proven repair), and a refresh after a change request
  (stale pass, repeated sweep, dismissal, and a fork run that isn't provably
  its own).

### Key Entities

- **Checkpoint**: a head revision at which automation may request review:
  readiness or a consolidated repair.
- **Reviewed revision**: the commit named by the latest completed Copilot
  review (FR-005 defines completed).
- **Coverage result**: covered, review required, or pending, for the current
  head relative to the reviewed revision.
- **Automatic request**: the readiness request, or a Copilot review request
  made with the workflow token; counted toward the budget.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the offline replay of a pull request with one readiness, five
  bookkeeping pushes and one repair round, with per-push review off, exactly two
  automatic Copilot review requests are made (readiness and repair), compared
  with seven or more under per-push review.
- **SC-002**: In every offline scenario with a late material edit, the result
  is "review required" until a completed review covers that revision.
- **SC-003**: No offline scenario produces a fourth automatic request for an
  increment, and every exhausted-budget scenario produces exactly one decision
  notice.
- **SC-004**: The existing harness tests keep passing, and the live ruleset
  and repository settings are unchanged by the pull request.

## Assumptions

- With *Review new pushes* off, the native rule requests one review when a
  non-draft pull request first qualifies (GitHub Docs). The plan verifies this
  against a test pull request only after separate rollout authorization.
- The workflow token can request a Copilot review: the spec review's fallback
  already does so on this repository. No new permission or secret.
- While `review_on_push` stays `true`, native per-push requests look like a
  person's and aren't counted; the budget then limits only the added requests.
- If a person requests Copilot before the native readiness request appears,
  that request takes the readiness slot; the count stays the same.
- #180 may later remove ledger-only commits; this feature must work before and
  after it.
- The triage round limit (three summaries) stays as is; #181 may change it.
