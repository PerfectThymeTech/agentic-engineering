# Feature Specification: Controlled verification of the two locked review stages on #185

**Feature Branch**: `258-locked-stage-verification`

**Issue**: #258

**Created**: 2026-12-21

**Status**: Draft — procedure design only, proposed and **unverified**

**Input**: [Issue #258](https://github.com/PerfectThymeTech/agentic-engineering/issues/258):
"Define controlled verification for the two locked review stages on #185."
Design and independently review the controlled integration procedure for the
**locked snapshot** and **publication** stages of #185 under #247
([P241d Q10 A, Q11 A](../241-hosted-lock-history/spec.md#clarifications)).
#254 / #257 own the three stages a read-only diagnostic can reach (Level 1);
this feature owns the two it cannot.

> **What this feature is not.** This specification describes a *procedure*
> and its *review*. It authorizes nothing: no workflow run, lock, dispatch,
> retry, private evidence collection, pull request write on #185, settings or
> permission change, publication, activation, or release of the
> [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
> All five hosted stages of #241 remain **unverified**. No part of this
> design, its review, its offline tests or a later passing run is evidence of
> recovery or permission to resume #185.

### Binding inputs

| Input | State | Used for |
| --- | --- | --- |
| [`specs/241-hosted-lock-history`](../241-hosted-lock-history/spec.md) (merged) | Binding | FR-003, FR-007, SC-002/003, Q1, Q10, Q11; the [incident reference contract](../241-hosted-lock-history/contracts/incident-reference.md); the historical observations |
| #257 (`specs/254-review-history-diagnostic`) | **Open, not approved** | Level 1 contract reused here: reviewed aggregate digests, recording transport, derivation, caps, outcome set, run authorization |
| Incident reference `185-replay-v1` | Approved for offline use only | Source of the pinned incident set, reached only through #257's reviewed digests |
| Trusted triage workflow on `main` | Read-only | Today's lock, snapshot, publication and release stages (`.github/workflows/sdd-review-triage.md`) |

### Today's locked stages (observed on `main` at `8e65ebe`, configuration only)

| Stage | Where it runs | Runs when |
| --- | --- | --- |
| Lock | Triage lock job, step `opening`: adds `sdd:review-triage`, dispatches SDD gates on the head and waits | The read-only pre-check found triage work |
| **Locked snapshot** | Lock job, step `snapshot`: GraphQL label timeline, then REST timeline | The lock was verified |
| **Publication** | Safe-output job, step "Verify live decisions and handoffs before publication" (`triage_sweep.py --verify-decisions`) | A real agent round produced a decision and threat detection passed |
| Release | Finish job: removes the label; may comment, approve held runs, dispatch CI, rerun SDD gates and restart the spec review | Always, after a lock job that ran |

Both readers log per-view counts only, never identities, so the unchanged
workflow cannot produce identity-level evidence. Reaching publication today
requires a real agent round whose passing check leads straight to
publication on #185, which the hold forbids. This is why Q1 chose a
verification round.

## Clarifications

### Session 2026-12-21

@marvinbuss answered presentation `P258a` (round 1, presented in the
pre-feature design draft before this directory existed; the frozen list is
preserved in [questions.md](questions.md#p258a-round-1-answered)) in a live
agent session on 2026-12-21: the GitHub Copilot app Project conversation
that coordinates this session relayed the choice Q1–Q5 all A. As an answer
line:

```text
P258a Q1: A, Q2: A, Q3: A, Q4: A, Q5: A
```

- Q1 (A, FR-001/002/011, SC-001): How does the procedure reach the two
  locked stages? → Through a **verification round**: a separate, later
  feature adds a dispatch-only, fail-closed mode to trusted triage that takes
  the real lock on #185 with the unchanged lock step, runs both unchanged
  readers under it, never starts the agent and never publishes, then
  releases. Independent review decides whether its publication reader
  qualifies as the publication stage; if not, publication stays unverified.
- Q2 (A, FR-005/006): What is the identity-level comparison target? → #257's
  independently reviewed per-view aggregate digests for `185-replay-v1`,
  unchanged, plus the run's own lock start as a separately typed allowance.
  No private reference enters the run.
- Q3 (A, FR-004/005/007): How are the own lock and release bound, and how
  does the run order against Level 1? → Exactly one new start by the workflow
  bot's stable actor ID inside the lock step's interval, identical in both
  views; exactly one release confirmed by a read-only check. Level 1 runs
  first; afterwards Level 1 reports `observation changed` until a new
  reviewed digest version accounts for the own events.
- Q4 (A, FR-009/010): Which externally visible effects may a run cause? →
  Bounded effects only: own lock add and remove, the lock step's single SDD
  gates dispatch, and at most one SDD gates rerun or dispatch at release.
  Verification mode skips held-run approval, CI dispatch, the
  spec-conformance restart and the failure comment.
- Q5 (A, FR-012): Who owns abort and stranded-lock recovery? → The
  authorizing maintainer cancels on any stop and, if the release is
  unconfirmed, removes the lock label by hand (pre-authorized for exactly
  that write) and confirms by read. No retry; a new run needs new
  authorization.

These answers are design choices. They grant no execution permission, and
the maintainer restated that when relaying them.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assess a future controlled run before deciding on the hold (Priority: P1)

A maintainer reads the procedure and can state, before deciding anything,
exactly which reader is exercised for each locked stage, what must be true
before a lock is taken, which events the run adds to #185, what else becomes
visible, how the run stops, who cleans up, and what evidence comes out.

**Why this priority**: The #185 hold can only be narrowed by an informed,
explicit decision (#258 scope). Without a complete impact statement no
authorization can be written.

**Independent Test**: Give the procedure to a maintainer who did not write
it. They can fill in every field of a run authorization (FR-013) and list
every permitted effect (FR-009) from the procedure alone.

**Acceptance Scenarios**:

1. **Given** the procedure, **When** a maintainer lists the externally
   visible effects of one run, **Then** the list equals FR-009 exactly and
   every other change on #185 is named a stop condition.
2. **Given** the procedure, **When** a maintainer asks what the run proves,
   **Then** it states per stage that only `agree` in both views, with the
   own start bound and the release confirmed, is Level 2 evidence for that
   stage at that time, and nothing more.

---

### User Story 2 - Keep the incident, history and the run's own events apart (Priority: P1)

An independent reviewer can tell, from the procedure and its data rules,
which events belong to the pinned incident (19 starts, 7 boundaries), which
are the immutable historical observations, and which are the future run's
own lock start and release, and can confirm no rule mixes them.

**Why this priority**: A new lock on #185 adds a 20th start. If it can be
counted toward 19/19 or move a boundary, the run proves nothing (#258 AC2).

**Independent Test**: Offline fixtures with zero, one, two, foreign,
same-second and cross-view-mismatched candidate starts; only the single,
bot-made, in-interval, identical-in-both-views start binds.

**Acceptance Scenarios**:

1. **Given** a recorded history with the pinned set plus one own start,
   **When** compared, **Then** the result reports 19/19 starts and 7/7
   boundaries plus a separate `own start: bound` line.
2. **Given** two candidate new starts, **When** compared, **Then** the stage
   result is `stopped` (`own lock unbound`) and no agreement is reported.
3. **Given** any post-cut-off event outside the run's own two events,
   **When** compared, **Then** the result is `observation changed`.

---

### User Story 3 - Independent review of the procedure (Priority: P2)

A reviewer independent of the author checks the procedure against fixed
criteria and produces a sanitized report bound to the exact design revision;
the maintainer approves that exact report or sends it back.

**Why this priority**: #258 AC4 requires independent review. Review is also
where the publication-stage equivalence of the verification round is decided
(Q1).

**Independent Test**: The review report lists pass or fail with reasons for
each criterion in FR-014 and names every open blocker with its owner.

**Acceptance Scenarios**:

1. **Given** a review report for an older revision, **When** the maintainer
   is asked to approve, **Then** the report is stale and blocks.
2. **Given** a report that judges the publication reader a replica, **When**
   recorded, **Then** publication stays unverified and the procedure says so
   without weakening any criterion.

---

### User Story 4 - Refuse unsupported or uncertain runs (Priority: P2)

When any precondition or binding cannot be established, the procedure
refuses before the lock or stops and releases, and reports a fixed reason.

**Why this priority**: #258 AC3 requires stopping on uncertainty, unexpected
writes, missing records, scope drift, competing actors or unsupported
isolation.

**Independent Test**: For each unsupported case in FR-015 an offline fixture
shows refusal or stop with release, and no comparison result.

**Acceptance Scenarios**:

1. **Given** the lock label already present on #185, **When** a run is
   requested, **Then** it refuses before any write.
2. **Given** a person comments on #185 during the window, **When** detected,
   **Then** the run stops (`competing actor`), releases, and is never retried
   under the same authorization.

### Edge Cases

- A same-second tie between the own start and another label event: unbound,
  stop.
- The lock step's label removal attempt for `sdd:re-triage` must leave no
  event; any such event is drift.
- The live head differs from the incident head: eligibility follows #257's
  eligibility-at-later-head rule; a head change during the window is an
  unexpected write.
- A reader stops early: the fault outcome applies; `source skipped` is only
  for intentional non-reads (#257 Q52).
- The release job does not run or fails: stranded lock, manual removal by the
  authorizing maintainer, stage result `stopped` (`release unconfirmed`)
  whatever the earlier outcome.
- A rerun of the run (attempt > 1): unsupported; refuse.
- Level 1 runs after a Level 2 run: `observation changed` until a new
  reviewed digest version exists.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 Qualifying stage.** For each locked stage separately, the
  procedure MUST name the exact reader that qualifies: the unchanged
  default-branch reader of that stage, running on #185 under a real trusted
  lock taken by the unchanged lock step. A replica pull request, a different
  PR, an unlocked or simulated lock, a substituted or reused result (Level 1,
  the other stage or set H) or a simulated guard MUST NOT qualify.
- **FR-002 Reaching the stages (Q1).** The procedure MUST reach both stages
  through a verification round that never starts the agent and never
  publishes. Whether its publication reader is the publication stage MUST be
  decided by the independent review (FR-014, R4); until then, and if review
  rejects it, publication MUST be reported unverified (infeasible under
  current constraints) without weakening any criterion.
- **FR-003 Three disjoint sets.** The procedure MUST keep three sets apart in
  every rule, comparison and report:
  **P** the pinned incident set (19 original `labeled sdd:review-triage`
  starts and 7 reply boundaries of `185-replay-v1`, reached only through
  #257's reviewed digests);
  **H** the historical observations (sweep run 50268672513, 09:51:08–09:51:15
  UTC, reader `beb46bd`; gate rerun 50267688441, 12:30:30–12:30:38 UTC,
  reader `2d6a099`), immutable and never re-read, re-keyed or repaired;
  **R** the run's own lock start and release. R MUST never enter P or H.
- **FR-004 Preconditions.** Before any write, the run MUST refuse unless:
  default-branch code, dispatch by a maintainer, attempt 1; a valid run
  authorization (FR-013); the reviewed digest file on the default branch
  matches repository, PR and reference version; #185 open, not draft,
  same-repository, live head equal to the authorized head; lock label absent
  and its last event in both views an `unlabeled`; no triage, sweep or SDD
  gates run for #185 queued or in progress; no post-cut-off event on #185
  other than those named in the authorization; rate-limit headroom at least
  50 %; and all planned Level 1 runs completed or recorded by the maintainer
  as not happening first (Q3).
- **FR-005 Own-start binding (Q2, Q3).** The own start MUST be exactly one
  `labeled sdd:review-triage` event that is after the cut-off, absent in the
  pre-read, made by the workflow bot's stable actor ID (never a login), timed
  inside the lock step's recorded interval, and present with the same
  identity in both views. Zero, several, foreign, same-second-tied or
  cross-view-mismatched candidates MUST give `stopped` (`own lock unbound`)
  and no comparison result. The own start MUST be reported on its own line
  and excluded from the 19/19 and 7/7 tallies; for each boundary the latest
  start at or before its trusted reply MUST still be the pinned start.
- **FR-006 Exact comparison per view and stage.** For each stage, in both the
  REST timeline and the GraphQL label timeline, the procedure MUST check
  event ID, actor ID, action, label, UTC time and order for each of the 19
  starts; thread, instruction, reply, start and eligibility for each of the 7
  boundaries; the reader's own decision against the derivation; and that the
  reader revision is the pinned default-branch commit. Agreement MUST NOT be
  inferred from counts, logins or timestamps alone, and one view, stage,
  pre-read or later read MUST NOT fill a gap in another.
- **FR-007 Release binding (Q3).** The own release MUST be exactly one
  `unlabeled sdd:review-triage` event by the same bot actor after both stage
  reads, with the label absent afterwards, confirmed by a read-only check
  after release. Otherwise the run result MUST be `stopped`
  (`release unconfirmed`) and the recovery path (FR-012) applies.
- **FR-008 Outcomes.** Each stage MUST report one outcome from #257's fixed
  set, with the Level 2 reasons `own lock unbound`, `release unconfirmed`,
  `unexpected write` and `competing actor`. Only `agree` in both views with
  the own start bound and the release confirmed is that stage's Level 2
  evidence, keyed by stage, reader revision, live head, read interval, run
  and attempt. A result MUST describe present agreement under that lock,
  never a reconstruction of the incident.
- **FR-009 Bounded effects (Q4).** A run MAY cause only: one own lock start
  and the label's presence; one own release; one SDD gates dispatch on #185's
  head from the lock step, with its run and checks; at most one SDD gates
  rerun or dispatch at release; and the resulting notifications, run
  metadata, logs and rate-limit use. Verification mode MUST skip held-run
  approval, CI dispatch, the spec-conformance restart and the failure
  comment. Any other change on #185 MUST be an `unexpected write` and stop
  the run.
- **FR-010 Containment.** Verification code MUST read only through a
  recording transport that refuses state-changing requests; only the
  unchanged lock and release steps write, and only the FR-009 effects. No
  agent, activation, threat detection or safe-output write MAY run in
  verification mode.
- **FR-011 Caps, reserves and stop conditions.** Each stage and the run MUST
  have request, page, time and rate-limit caps with exit reserves such that
  the release always runs [NEEDS CLARIFICATION: exact caps and reserves —
  see questions.md Q6]. The run MUST stop, release and report (never retry)
  on: uncertainty about any binding; unexpected write; missing or partial
  records; repeated cursor; drift; competing actor; scope drift; unsupported
  isolation; cap or rate-limit exhaustion; a binding read error or GitHub
  incident; attempt above 1; `own lock unbound`; `release unconfirmed`.
- **FR-012 Abort, cleanup and ownership (Q5).** The authorizing maintainer
  MUST own abort and recovery: they cancel the run on any stop; release runs
  even after cancellation or failure; if the release is unconfirmed they
  remove `sdd:review-triage` from #185 by hand (pre-authorized for exactly
  that one write) and confirm absence by read; they may rerun the SDD gates
  check once on the unchanged head. Agents MUST never perform that manual
  write. Recovery MUST never include a retry, a new lock, publication, or a
  change to the reference, digests or set H.
- **FR-013 Separate written authorization.** A run MUST need an unedited
  maintainer comment naming repository, PR `185`, head, reference version
  `185-replay-v1`, digest-file version, workflow file, run number, the exact
  FR-009 effects, the FR-012 manual write, and an explicit statement on the
  #185 hold. It MUST be single use, bound to that run number, and refused
  when missing, edited or ambiguous.
- **FR-014 Independent review criteria.** The procedure MUST define review
  criteria covering at least: R1 identity (stable IDs, time, order,
  eligibility, both views); R2 disjoint sets; R3 binding negatives; R4
  per-stage equivalence of reader, token permissions, runner, lock state and
  scope, with an explicit verdict on the verification round's publication
  reader; R5 containment; R6 caps and abort with release; R7 privacy; R8
  authorization; R9 non-claims. The review MUST be by a reviewer independent
  of the author [NEEDS CLARIFICATION: reviewer composition — see
  questions.md Q7], produce a sanitized report bound to the exact design
  revision with pass or fail per criterion and open blockers with owners,
  and need the maintainer's approval of that exact report. Self-review or a
  stale report MUST block. The review MUST check the reused Level 1 parts
  against a fixed #257 revision [NEEDS CLARIFICATION: review after #257 is
  approved and merged, or now against its open head — see questions.md Q9].
- **FR-015 Unsupported cases.** The procedure MUST refuse, leaving the stage
  unverified, when: agentic workflows are off; the lock is already present
  or its last event is `labeled`; #185 is closed, draft, cross-repository or
  at an unauthorized head; a competing run is queued or running, or an
  unauthorized post-cut-off event exists; the own start cannot be bound
  uniquely in both views; a reader skips a source; the attempt is above 1;
  any replica, simulated or substituted evidence is offered; any incident
  other than #185 (#224/#253, #237) is in scope.
- **FR-016 Sanitized evidence.** Per stage the run log MUST carry only:
  stage and level, outcome and fixed reason, reader revision, live head,
  observation interval, reference and digest-file versions, per view pages,
  events, starts `n/19`, boundaries `n/7`, sources read or skipped; own
  start bound or unbound; release confirmed or unconfirmed; unexpected
  writes none or a category; run and attempt. It MUST never carry event or
  actor IDs, logins, comment text, reference contents, digests, raw errors or
  credentials, and MUST NOT produce artifacts, caches or outputs used
  elsewhere. #254's diagnostic results MUST stay in their own report.
- **FR-017 Blockers and approvals.** The procedure MUST list open blockers
  with owners and the separate future approvals, each independent and none
  implying another: design approval; review-report approval; the
  verification-round feature (own issue, gates and merge); #257 merge, its
  implementation and digest file; each Level 1 run; written authorization
  for exactly one Level 2 run; approval of that run's report; and any
  decision to resume #185.

### Key Entities

- **Pinned incident set (P)**: 19 starts and 7 boundaries per view, frozen in
  `185-replay-v1` and represented in the run only by reviewed aggregate
  digests.
- **Historical observation (H)**: a completed hosted read keyed by reader,
  revision, head and interval; immutable.
- **Own lock events (R)**: the run's single start and single release, bound
  at run time by actor, interval and cross-view identity.
- **Stage observation**: a new Level 2 result keyed by stage, reader
  revision, live head, read interval, run and attempt.
- **Run authorization**: a single-use, unedited maintainer comment that
  names one run and its permitted effects.
- **Review report**: a sanitized, revision-bound pass or fail per criterion
  with blockers and owners.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For each of the two locked stages, an independent reader of the
  procedure names the same qualifying reader and the same prerequisites,
  with no reference to a replica, simulated lock or substituted result.
- **SC-002**: In offline binding fixtures, 100 % of zero, multiple, foreign,
  tied and cross-view-mismatched own-start cases stop with `own lock unbound`
  and report no agreement; the single valid case reports 19/19, 7/7 and a
  separate bound own start.
- **SC-003**: The effects list in the procedure and in a sample run
  authorization match item for item; every other change category maps to a
  stop condition.
- **SC-004**: An independent review report covers 100 % of the FR-014
  criteria with a verdict each, is bound to the reviewed revision, and names
  an owner for every open blocker.
- **SC-005**: A scan of all procedure examples and fixture outputs finds no
  event or actor IDs, logins, comment text, reference contents, digests or
  credentials.
- **SC-006**: No statement in the procedure or its review treats the design,
  the review, offline tests or a passing run as recovery, as permission to
  resume #185, or as proof for another stage or incident.

## Assumptions

- #257's Level 1 contract (digests, transport, derivation, outcomes,
  authorization) is reused as is. Until #257 is approved and merged, the
  reused parts are cited from its open head `9918fd9` and may change; when
  the review runs against them is Q9.
- The verification-round production change is a separate SDD feature opened
  by the maintainer. This feature delivers the procedure, its contract and
  its review only.
- The workflow bot account and the trusted triage workflow keep their current
  identity and step structure; any change reopens this design.
- Today's facts of #185 (open, not draft, head `c12efc1`, no lock label) are
  observations from public reads on 2026-12-21 and are rechecked by the
  run's preconditions, never assumed.
- Clarify question Q8 of the pre-feature draft (whether to move the design
  into this directory with a pull request) is withdrawn: the maintainer
  explicitly requested this draft pull request.
