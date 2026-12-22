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
| #257 (`specs/254-review-history-diagnostic`) | **Open, not approved**; head `1bd0d58` on 2026-12-21 (was `9918fd9` when this design started) | Level 1 contract reused here: reviewed aggregate digests, recording transport, derivation, caps, outcome set, run authorization. Reviewed only after merge (Q9) |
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

@marvinbuss answered presentation `P258b` (round 2, posted at `39b3bec`;
see [questions.md](questions.md#live-reply-to-p258b)) on 2026-12-21 for
#268: the same Project conversation relayed the choice Q6, Q7 and Q9 all A.
As an answer line:

```text
P258b Q6: A, Q7: A, Q9: A
```

- Q6 (A, FR-011, Edge Cases): Which caps bound one verification run? →
  #257's reader caps per stage (20 pages per view, 60 requests and 3 minutes
  per stage); at most 120 verification requests per run; the lock job keeps
  its 10 minutes; a publication-reader job of 8 minutes with a 2-minute exit
  reserve; the release job keeps its 12 minutes and releases first; never
  below 50 % rate-limit headroom. The full accounting, including binding
  reads and cleanup, is in [Cap accounting](#cap-accounting-q6).
- Q7 (A, FR-014, User Story 3): Who performs the independent review? → An
  agent independent of the author, from a different model family, plus the
  spec-conformance reviewer; the maintainer approves the exact report.
- Q9 (A, FR-014, Assumptions): When does the review check the parts reused
  from #257? → After #257 is approved and merged; the review checks the
  merged revision.

Because this pull request is design only (the maintainer's request for it
excludes workflow implementation) and Q1 puts the production change in a
separate feature, this feature specifies the offline fixtures as a catalog
with expected outcomes, and the verification-round feature executes them
(SC-002, SC-005). The maintainer confirmed this in P258c Q15 below.

@marvinbuss answered analyze presentation `P258c` (pass 1 at `7eda4dc`; see
[questions.md](questions.md#live-reply-to-p258c)) on 2026-12-21 for #268:
the same Project conversation relayed the choice Q10–Q18 all A. As an
answer line:

```text
P258c Q10: A, Q11: A, Q12: A, Q13: A, Q14: A, Q15: A, Q16: A, Q17: A, Q18: A
```

These answers are design choices too and grant no execution permission.
The ones that change this specification:

- Q: Which outcome applies to an event on #185 that is not one of the run's
  own two events? (Q10, FR-009, FR-011, US2) → A: Precedence: a change by
  the workflow bot outside FR-009 is `unexpected write`; an event by any
  other actor inside the run window is `competing actor`; a post-cut-off
  event before the window that the authorization doesn't name refuses the
  run before any write; `observation changed` only for a difference in P.
- Q: Where does the run authorization live and how is it bound to one run?
  (Q11, FR-013) → A: A comment on a tracking issue named in the dispatch
  input, never on #185; bound to the workflow's next `run_number`; a
  mismatch refuses.
- Q: Do the fixtures run only in the verification-round feature? (Q15,
  SC-002, US2, US4) → A: Confirmed; this feature checks that the catalog is
  complete against SC-002, US2, US4 and FR-015, and its blockers list
  assigns execution to the verification-round feature.
- Q: How is the possibly infeasible rate-limit pre-funding handled? (Q16,
  Cap accounting, FR-017) → A: Keep the rule; its feasibility is an open
  blocker owned by the verification-round feature.

Q12, Q13, Q14, Q17 and Q18 change only the plan, data model, contracts,
research and tasks.

@marvinbuss answered clarify presentation `P258d` (round 3 at `154ae6e`;
see [questions.md](questions.md#live-reply-to-p258d)) on 2026-12-21 for
#268: the same Project conversation relayed the choice Q19 A, with the
guidance that the shared bot identity alone doesn't prove which run made a
change, so a write that can't be attributed still stops the run, and that
an infeasible attribution is documented as a blocker. As an answer line:

```text
P258d Q19: A
```

- Q: May the SDD gates runs that the run starts change #185's labels,
  description or comments without stopping the run? (Q19, FR-009,
  FR-011) → A: Only their phase-label and `sdd:needs-input` sync and
  their generated status-block refresh on #185, counted separately and
  attributed by FR-009a; any comment stops the run, and so does every
  other or unattributable write.

@marvinbuss answered analyze presentation `P258e` (round 2 at `f1e78c0`;
see [questions.md](questions.md#live-reply-to-p258e)) on 2026-12-21 for
#268: the same Project conversation relayed the choices with safeguards,
recorded as design scope. As an answer line:

```text
P258e Q20: A, Q21: A, Q22: A, Q23: A
```

- Q: How are the gates-run writes on #185 after V4 observed and bounded?
  (Q20, FR-009, FR-012a, FR-016) → A: After the release job and every
  related gates run have finished, the authorizing maintainer makes one
  read-only post-run check of at most five reads; incomplete evidence or
  any unexpected effect blocks approval of the run report.
- Q: What happens when the unchanged opening step can't verify its gates
  run? (Q21, FR-008, FR-011) → A: Both stages stop with `opening
  unverified`; S1 and S2 don't run; the release, V3, V4 and the
  attribution still run.
- Q: Which reads establish that no other bot-writing run overlapped a
  gates run? (Q22, FR-009a, Cap accounting) → A: V1 lists every run that
  isn't completed, repository-wide and one list per status, so runs
  started before the window are included; V3, V4 and the post-run check
  list runs created since V1 started. The separate lists are never
  treated as an atomic snapshot, and uncertain coverage, including a run
  that changes status between reads, is blocking. Fixed phases 40,
  stages share 80, S2 at most 20.
- Q: Is the gates runs' label sync on the issue #185's ledger names
  permitted? (Q23, FR-009, FR-012a, FR-016) → A: Only its routine phase
  and `sdd:needs-input` sync, and it is checked by the post-run check,
  not merely reported as not observed.

@marvinbuss answered analyze presentation `P258f` (round 3 at `cc40830`;
see [questions.md](questions.md#live-reply-to-p258f)) on 2026-12-22 for
#268, relayed by the same Project conversation and recorded as design
scope. As an answer line:

```text
P258f Q24: A
```

- Q: When V1's overlap coverage is uncertain, does the run refuse before
  the lock or take it and treat every change that needs attribution as an
  `unexpected write`? (Q24, FR-004, FR-009a, FR-015, FR-017) → A: It
  refuses at V1, before any write, with `overlap coverage uncertain`.
  This narrows Q22: the `unexpected write` outcome applies only to
  uncertainty found after V1 (a V3 or V4 list of runs created since V1
  started that needs a second page); in the post-run check the same
  makes the check `incomplete` (FR-012a). Until the independent review
  accepts a method that rules out runs missing every V1 list, coverage
  counts as uncertain, every run refuses at V1, and the feasibility
  blocker stays open (FR-017).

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
3. **Given** a post-cut-off event outside the run's own two events,
   **When** detected, **Then** the outcome follows the foreign-event
   precedence of FR-011 (Q10): `unexpected write`, `competing actor` or a
   refusal before any write, never `observation changed`; that outcome is
   reported only for a difference in P.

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
- Another run of the trusted triage workflow takes the authorized
  `run_number` first (the workflow also starts on review and label events
  of other pull requests): the dispatched run's number differs and it
  refuses before any write; that authorization can never match again, and
  a new run needs a new authorization (Q11).
- Level 1 runs after a Level 2 run: `observation changed` until a new
  reviewed digest version exists.
- The opening step's completion wait uses most of the lock job: S1 starts
  with less than 3 minutes before its deadline and may stop on
  `stage time cap`; the run releases and reports, never retries.
- The snapshot stage uses its full 60 requests: the publication stage gets
  at most 20 (the run's 120 minus the fixed phases' 40 minus 60) and stops
  on `run request cap` if it needs more.
- The unchanged opening step can't verify its gates run within its 240 s
  wait (the run is still queued or running, was cancelled, or its
  completion can't be read): the unchanged snapshot step doesn't run, so
  S1 and S2 don't run and both stages are `stopped` (`opening unverified`,
  Q21). V3, the release and V4 still run and attribute every bot change;
  the lock step's gates run may write after V4, which only the post-run
  check classifies (FR-012a).
- A bot-writing run for another pull request was already queued or
  running before the window: V1's status lists include it, and it counts
  as overlapping every FR-009 gates run, so any gates-run change is an
  `unexpected write` (Q22).
- A run changes status between V1's separate status reads: if it appears
  in two lists or with conflicting statuses, or a V1 list needs a second
  page, the run refuses at V1 before any write (`overlap coverage
  uncertain`, Q24). A run that leaves every list without trace can't be
  detected from the lists, so until the independent review accepts a
  method that rules it out, every run refuses the same way; that is the
  open attribution blocker (FR-017).
- After V1, the V3 or V4 list of runs created since V1 started needs a
  second page: attribution can't be decided, so every change that needs
  attribution is an `unexpected write` (Q22, Q24); the run stops and
  releases. This is distinct from the V1 refusal, which takes no lock.
- After V4 the release's gates run, or the lock step's still-running
  gates run, comments or requests reviews on #185, or changes the linked
  issue other than by the routine label sync: the post-run check reports
  `unexpected write (after window)` or `unexpected write (linked issue)`,
  and the run report can't be approved (Q20, Q23).
- An SDD gates run for another pull request, a sweep or any other
  bot-writing run overlaps the FR-009 gates run's interval: a phase-label
  or status-block change in that interval can't be attributed (FR-009a)
  and is an `unexpected write`, even though the actor is the same bot.
- An FR-009 gates run requests reviews or posts a waiting or ready notice
  on #185: `unexpected write` (Q19); the run stops and releases.
- Rate-limit headroom is too low to pre-fund the step requests: refuse
  before any write (`rate limit reserve`).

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
  gates run for #185 in V1's lists of runs not completed (Q22), and V1's
  overlap coverage `certain` (FR-009a; otherwise refuse with `overlap
  coverage uncertain`, Q24); no post-cut-off event on #185
  other than those named in the authorization; rate-limit headroom that
  pre-funds the whole run as stated in [Cap accounting](#cap-accounting-q6);
  and all planned Level 1 runs completed or recorded by the maintainer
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
  `unexpected write`, `competing actor` and `opening unverified` (Q21). Only `agree` in both views with
  the own start bound and the release confirmed is that stage's Level 2
  evidence, keyed by stage, reader revision, live head, read interval, run
  and attempt. A result MUST describe present agreement under that lock,
  never a reconstruction of the incident.
- **FR-009 Bounded effects (Q4, Q19).** A run MAY cause only: one own lock
  start and the label's presence; one own release; one SDD gates dispatch
  on #185's head from the lock step and at most one SDD gates rerun or
  dispatch at release (the *FR-009 gates runs*), with their runs and
  checks; on #185, the FR-009 gates runs' sync of the phase labels and
  `sdd:needs-input` and their generated refresh of the description's
  `sdd-status` block (the *gates-run effects*, Q19); the same routine
  phase-label and `sdd:needs-input` sync on the issue that #185's ledger
  names (the *linked issue*), which the unchanged sync step makes in the
  same call sequence and the post-run check classifies (FR-012a, Q23);
  any other change to the linked issue is an unexpected effect; GitHub's own
  notifications to subscribers of these events; and run metadata, logs and
  rate-limit use. Verification mode MUST skip held-run approval, CI
  dispatch, the spec-conformance restart and the failure comment.
  Gates-run effects MUST be counted separately from P, H and R and from
  the request caps, and reported (FR-016). Any comment on #185 (including
  a waiting or ready notice), any review request, and any other change on
  #185 MUST stop the run with the reason the foreign-event precedence of
  FR-011 assigns (Q10); after V4, when nothing can stop the run any more,
  the post-run check reports it and it blocks the run report (FR-012a).
- **FR-009a Attribution of gates-run effects (Q19).** A change on #185 or
  the linked issue by the workflow bot counts as a gates-run effect only if the run's own reads
  establish all of: (a) it adds or removes a phase label or
  `sdd:needs-input`, or it is a description edit whose difference lies
  entirely between the `sdd-status` markers; (b) its time lies inside the
  recorded job interval of exactly one related gates run, identified by run
  ID (the lock step's dispatch receipt, the release step's run or the
  FR-012 rerun; the post-run check uses the run interval, FR-012a); (c) no
  run of any other workflow that can write to #185 or the linked issue
  with the bot identity
  (any default-branch workflow with `pull-requests` or `issues` write,
  other than the run's own jobs and the related gates runs) overlaps that
  interval; (d) at most one add or remove per label and per pull request
  or issue, and at most one status-block edit, per related gates run. The shared
  bot identity alone MUST never establish attribution. A change that fails
  any condition, or whose attribution can't be decided from the run's reads
  (missing job record, unreadable edit history, cap or deadline reached),
  is an `unexpected write`.
  **Overlap coverage (Q22).** The candidates for (c) are every run that
  wasn't completed when V1 read it, from five repository-wide lists, one
  per status (`requested`, `pending`, `waiting`, `queued`, `in_progress`,
  read in that order, so runs created before the window are included),
  and every run created since V1 started (V3, V4 and the post-run check).
  A bot-writing run from V1's lists counts as overlapping every FR-009
  gates run, because no later read bounds its interval. The separate lists
  MUST never be treated as an atomic snapshot. V1's coverage is
  `uncertain` when any of its lists needs a second page, or a bot-writing
  run appears in more than one list or with conflicting statuses. A run that changes
  status between two reads can also leave every list without trace; the
  lists can't rule that out, so completeness is part of the attribution
  blocker (FR-017), and until the independent review accepts a method
  that rules it out (R5), V1's coverage counts as `uncertain`. Uncertain
  V1 coverage refuses the run at V1, before any write (`overlap coverage
  uncertain`, FR-004, Q24); it is never carried into the window. After
  V1, a V3 or V4 list of runs created since V1 started that needs a
  second page leaves attribution undecided, so every change that needs
  attribution in that interval is an `unexpected write`; in the post-run
  check it makes the check `incomplete` (FR-012a). The two outcomes stay
  distinct: the refusal takes no lock and reports no stage result; the
  `unexpected write` stops a run that already holds the lock and releases.
  **After the window.** Changes after V4, which include the release's
  gates run and a lock-step gates run still running after V4, and every
  change to the linked issue are attributed only by the post-run check
  (FR-012a) under the same conditions; until then they are never reported
  as attributed.
- **FR-010 Containment.** Verification code MUST read only through a
  recording transport that refuses state-changing requests; only the
  unchanged lock and release steps write, and only the FR-009 effects. No
  agent, activation, threat detection or safe-output write MAY run in
  verification mode.
- **FR-011 Caps, reserves and stop conditions (Q6).** Each stage and the run
  MUST be bounded by the caps, reserves and deadlines in
  [Cap accounting](#cap-accounting-q6), checked before every send, so that
  the release and its confirmation always run. The run MUST stop, release and report (never retry)
  on: uncertainty about any binding; unexpected write; missing or partial
  records; repeated cursor; drift; competing actor; scope drift; unsupported
  isolation; cap or rate-limit exhaustion; a binding read error or GitHub
  incident; attempt above 1; `own lock unbound`; `release unconfirmed`;
  `opening unverified`. **Unverified opening (Q21).** When the unchanged
  opening step doesn't verify its gates run's completion, the unchanged
  snapshot step doesn't run: S1 and S2 MUST NOT run and both stages MUST
  report `stopped` (`opening unverified`) with no comparison result,
  while V3, the release, V4 and the FR-009a attribution still run and
  the post-run check (FR-012a) still applies.
  **Foreign-event precedence (Q10).** The run window runs from the start
  of V2 to the end of V4. An event on #185 after the cut-off that is not
  the own start or own release gets exactly one outcome, the first that
  applies: (1) before the window and not named in the authorization:
  refuse before any write (FR-004, FR-015); (2) by the workflow bot and
  not an own event or a gates-run effect attributed under FR-009a:
  `unexpected write`; (3) by any other actor
  inside the window: `competing actor`. Extra or mismatched
  `sdd:review-triage` events by the workflow bot stay under FR-005 and
  FR-007 (`own lock unbound`, `release unconfirmed`). A change of head in
  the window is an `unexpected write`. `observation changed` is reported
  only when P itself differs from the reviewed digests.
- **FR-012 Abort, cleanup and ownership (Q5).** The authorizing maintainer
  MUST own abort and recovery: they cancel the run on any stop; release runs
  even after cancellation or failure; if the release is unconfirmed they
  remove `sdd:review-triage` from #185 by hand (pre-authorized for exactly
  that one write) and confirm absence by read; they may rerun the SDD gates
  check once on the unchanged head (a *related gates run*, like the FR-009
  gates runs). Agents MUST never perform that manual
  write. Recovery MUST never include a retry, a new lock, publication, or a
  change to the reference, digests or set H.
- **FR-012a Post-run check (Q20, Q23).** After every run, whatever its
  outcome, the authorizing maintainer MUST make exactly one read-only
  post-run check, started only after the run's release job and every
  related gates run have finished, with at most five reads of one page
  each and no write: (1) the repository's runs created since V1 started,
  confirming that the run and every related gates run completed and
  giving their intervals (run start to last update, which contains every
  job interval) and every other bot-writing run created since V1 started;
  (2) #185's timeline
  since the window start (comments, review requests, label events, head
  and state changes); (3) #185's description edit history since the
  window start; (4) #185's record (head, labels, state, draft); (5) the
  linked issue's timeline since the window start. Each change by the
  workflow bot on #185 after V4, other than the own release, MUST be a
  gates-run effect attributed under FR-009a, using V1's lists and read (1)
  for overlap; any other is `unexpected write (after window)`. Each change
  by the workflow bot on the linked issue since the window start MUST be
  a phase-label or `sdd:needs-input` add or remove attributed to one
  related gates run under FR-009a; any other is `unexpected write (linked
  issue)`. Changes by other actors, including the FR-012 manual removal,
  aren't effects of the run; the check reports only their count. The check is `complete` only if all
  five reads succeed on one page each, every related gates run has
  finished, and read (2) shows no change in the window that V3 or V4
  didn't classify; otherwise it is `incomplete`. An `incomplete` check or
  any unexpected effect MUST block approval of the run report (FR-017).
  The check is never repeated or extended, and reads #185 and the linked
  issue only; how the maintainer learns that the runs finished is not
  evidence, and read (1) is the only confirmation that counts.
- **FR-013 Separate written authorization.** A run MUST need an unedited
  maintainer comment naming repository, PR `185`, head, reference version
  `185-replay-v1`, digest-file version, workflow file, run number, the exact
  FR-009 effects, the FR-012 manual write, and an explicit statement on the
  #185 hold. It MUST be single use, bound to that run number, and refused
  when missing, edited or ambiguous. **Location and binding (Q11).** The
  comment MUST be on a tracking issue of this repository named in the
  dispatch input, never on #185 or any pull request; the dispatch input
  also names the comment, and the run reads no other comment as
  authorization. The run number MUST be the trusted triage workflow's next
  `run_number` as the maintainer writes it before dispatch; the run
  refuses before any write unless it equals the run's own `run_number`
  with attempt 1. Run numbers are unique per workflow, so at most one run
  can ever match; a refused or finished run consumes the authorization,
  and every later run needs a new one (Q5).
- **FR-014 Independent review criteria.** The procedure MUST define review
  criteria covering at least: R1 identity (stable IDs, time, order,
  eligibility, both views); R2 disjoint sets; R3 binding negatives; R4
  per-stage equivalence of reader, token permissions, runner, lock state and
  scope, with an explicit verdict on the verification round's publication
  reader; R5 containment; R6 caps and abort with release; R7 privacy; R8
  authorization; R9 non-claims. The review MUST be performed by an agent
  independent of the author and from a different model family, together
  with the repository's spec-conformance reviewer (Q7); the report MUST
  record the author's and the reviewer's model families. It MUST produce a
  sanitized report bound to the exact design revision with pass or fail per
  criterion and open blockers with owners, and need the maintainer's
  approval of that exact report. Self-review, a same-family reviewer or a
  stale report MUST block. The review MUST start only after #257 is
  approved and merged, and MUST check the reused Level 1 parts against that
  merged revision on the default branch (Q9); any later change to a reused
  part, or to this design, makes the report stale.
- **FR-015 Unsupported cases.** The procedure MUST refuse, leaving the stage
  unverified, when: agentic workflows are off; the lock is already present
  or its last event is `labeled`; #185 is closed, draft, cross-repository or
  at an unauthorized head; a competing run for #185 isn't completed at V1;
  V1's overlap coverage is uncertain (`overlap coverage uncertain`, Q24);
  an unauthorized post-cut-off event exists; the own start cannot be bound
  uniquely in both views; a reader skips a source; the attempt is above 1;
  any replica, simulated or substituted evidence is offered; any incident
  other than #185 (#224/#253, #237) is in scope.
- **FR-016 Sanitized evidence.** Per stage the run log MUST carry only:
  stage and level, outcome and fixed reason, reader revision, live head,
  observation interval, reference and digest-file versions, per view pages,
  events, starts `n/19`, boundaries `n/7`, sources read or skipped; own
  start bound or unbound; release confirmed or unconfirmed; unexpected
  writes none or a category; gates-run effects in the window (labels added,
  labels removed, status-block edits, each a count); run and attempt. The
  run report MUST add, from the post-run check (FR-012a), its state
  (`complete` or `incomplete`), the counts of gates-run effects after the
  window and on the linked issue, unexpected writes after the window
  and on the linked issue, each none or a category, and the count of
  other actors' changes; the release's gates
  run and the linked issue's sync are checked there, never reported as
  merely `not observed`. It MUST never carry event or
  actor IDs, logins, comment text, reference contents, digests, raw errors or
  credentials, and MUST NOT produce artifacts, caches or outputs used
  elsewhere. #254's diagnostic results MUST stay in their own report.
- **FR-017 Blockers and approvals.** The procedure MUST list open blockers
  with owners and the separate future approvals, each independent and none
  implying another: design approval; review-report approval; the
  verification-round feature (own issue, gates and merge); #257 merge, its
  implementation and digest file; each Level 1 run; written authorization
  for exactly one Level 2 run; approval of that run's report, which
  requires a `complete` post-run check with no unexpected effect
  (FR-012a); and any decision to resume #185. The open blockers MUST include, each owned by
  the verification-round feature: execution of the offline fixture catalog
  (Q15); the feasibility of the rate-limit pre-funding rule (Q16),
  including the FR-009 gates runs' own requests; the availability of the
  authorized `run_number` while other triage runs start (Q11); and the
  feasibility of gates-run attribution (Q19): whether FR-009a can be
  decided within the caps and deadlines, how often other bot-writing runs
  are active before or during the window, whether any method can show
  that V1's separate status lists missed no run (Q22), whether the post-run
  check's five single-page reads suffice (Q20); until the independent
  review accepts such a method, V1's coverage counts as uncertain and
  every run refuses at V1 before any write (`overlap coverage uncertain`,
  FR-004, Q24), so no run can take place; and whether an FR-009 or
  related gates run on #185 would request reviews or post a notice,
  either of which stops the run or blocks the report. If attribution
  proves infeasible, every gates-run write stops the run; that blocker is
  never resolved by relaxing FR-009a.

### Cap accounting (Q6)

The run counts three kinds of requests separately. None of the numbers
below has been measured; they are design bounds that the independent review
checks (R6) and the verification-round feature tests offline.

| Kind | What it covers | Bounded by |
| --- | --- | --- |
| Verification request | Every request sent by verification code through the recording transport: rate limit, run and job records, authorization, preconditions, pre-read, stage readers, actor enrichment, head re-reads, hand-off check, release confirmation | The request, page and time caps below; counted per stage and per run |
| Step request | Requests sent by the unchanged lock and release steps: label add, SDD gates dispatch and its completion wait, label removal, the single SDD gates rerun or dispatch; and the FR-009 gates runs' own requests, which share the repository's token budget | The steps' own loop limits and their job timeouts; pre-funded in the rate-limit precondition; never counted in the 120 |
| Manual request | The authorizing maintainer's own writes and reads after a stop (FR-012) and the post-run check's reads after every run (FR-012a) | The fixed lists in the manual rows below; outside the run |

**Verification requests per run (at most 120).** Fixed phases have their
own allowance; the two stages share what remains, and each still keeps
#257's per-stage caps.

| Phase | Job and position | Requests (max) | Time |
| --- | --- | --- | --- |
| V0 Run binding: `GET /rate_limit` first, then the run record and this job's record | Lock job, first | 3 | V0–V2 together end by job start + 2 min, else refuse before any write |
| V1 Authorization and preconditions (FR-004, FR-013): authorization comment, its author's permission, PR record; five repository-wide lists of runs not completed, one per status (Q22), from which the competing triage, sweep and SDD gates runs for #185 and the FR-009a candidates are taken locally; one spare that never reads a second list page; the digest file is read from the checkout (0 requests) | Lock job, before any write | 9 | (as V0) |
| V2 Pre-read: both views' events after the cut-off, the last lock event, absence of any new start, the latest description edit (FR-009a baseline) | Lock job, before any write | 7 | (as V0) |
| S1 Locked snapshot stage: the unchanged reader, actor enrichment, head re-read; own-start binding uses only these reads | Lock job, after the opening step | 60, 20 pages per view | 3 min |
| V3 Hand-off check: rate limit, job record, PR head, both views' tail and a second tail page in each view (drift since S1); FR-009a attribution: description edit history, the lock step's gates run job record, runs created since V1 started (Q22). Runs also when the opening was unverified (Q21) | Publication-reader job, first | 10 | 1 min |
| S2 Publication stage: the unchanged reader, actor enrichment, head re-read; own start re-bound from these reads | Publication-reader job | 60, 20 pages per view | 3 min |
| V4 Release confirmation (FR-007): rate limit, job record, PR head and labels, both views' tail and a second tail page in each view, one spare; FR-009a attribution: the same three reads as V3, covering the time since V3 | Release job, right after the label removal | 11 | Ends by job start + 4 min |

The fixed phases (V0–V4) reserve 40 requests (3 + 9 + 7 + 10 + 11), so
S1 and S2 together send at most 80, and S2 at most 20 after a full S1. Before every send the transport requires: sent so far + 1 +
the unspent allowance of every later fixed phase ≤ 120. A stage therefore
can never consume the release confirmation's allowance. A stage that
reaches a cap stops (`stage request cap`, `page cap`, `stage time cap` or
`run request cap`); the run releases and reports, never retries.

**Deadlines.** Each job reads its own start from its job record (V0, V3,
V4). Every request's timeout ends at the earliest of its stage deadline,
its phase deadline and the job deadline minus the 2-minute exit reserve
(#257's rule, applied per job).

| Job | Timeout | Order and deadlines |
| --- | --- | --- |
| Lock | 10 min (unchanged) | V0–V2 by minute 2; unchanged opening step (completion wait at most 240 s); S1 ends at the earlier of its start + 3 min and minute 8. With the longest opening wait S1 may get under 2 minutes and stop on `stage time cap`. |
| Publication reader (verification mode only) | 8 min | V3 by minute 1; S2 ends at the earlier of its start + 3 min and minute 6; 2-minute exit reserve |
| Release | 12 min (unchanged) | Label removal first; V4 by minute 4; then at most one SDD gates rerun or dispatch, whose wait ends by minute 10; 2-minute exit reserve. Runs after cancellation or failure (`always()`). |

**Rate limit.** #257's mechanics apply to verification requests:
`GET /rate_limit` is the first request; before each send, the last observed
remaining minus one request's cost MUST be at least 50 % of the limit, for
REST and GraphQL separately, else `stopped` (`rate limit reserve`). Step
requests can't check headroom themselves, so V0 pre-funds them: the run is
refused unless REST remaining − (120 + 250 + G) ≥ 50 % of the REST limit,
and GraphQL remaining − 120 ≥ 50 % of the GraphQL limit. The 250 step
requests are an unmeasured upper estimate from the unchanged step code
(the opening step's completion wait polls for at most 240 s; the release's
SDD gates wait lists runs every 10 s for at most 6 minutes); G is the two
FR-009 gates runs' own REST use, not yet estimated (Q19). The
verification-round feature measures both and the review checks them; until
G is measured the rule can't be applied and the run refuses. For example,
at a limit of 1,000 requests per hour and G = 0 the run needs at least 870
remaining. Like #257,
the run can't bound other workflows' use between observations.

**Rate-limit feasibility (Q16, open blocker).** The rule stays as stated,
and a run that can't meet it refuses safely. Whether it can be met in
practice is unknown: neither the repository's hourly use by its other
automation, the 250 step requests nor G has been measured. The
verification-round feature owns this blocker. It measures both and
reports whether the rule leaves a usable window. A refusal for
`rate limit reserve` is a refusal, never permission to lower the reserve.
Lowering it would reopen Q6.

**Manual cleanup (FR-012, outside the run).** Only on a stop with the
release unconfirmed: cancel the run (1 write), remove `sdd:review-triage`
from #185 (1 write), confirm with at most 4 reads (labels, both views'
tail, PR head), and at most one SDD gates rerun on the unchanged head
(1 write). Nothing else, no agent, no retry.

**Post-run check (FR-012a, outside the run).** After every run, once the
release job and every related gates run have finished: at most 5 reads,
one page each, no write. With a cleanup, the maintainer's requests are at
most 3 writes and 9 reads in total; without one, 5 reads. None counts in
the 120 or in the step requests; the post-run reads use the maintainer's
own rate limit.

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
- **Gates-run effect**: a phase-label, `sdd:needs-input` or status-block
  change on #185, or a phase-label or `sdd:needs-input` change on the
  linked issue, made by a related gates run and attributed under FR-009a
  (in the window by V3 and V4, otherwise by the post-run check); counted
  on its own, never part of P, H or R.
- **Post-run check**: the maintainer's single read-only check after the
  run (FR-012a), `complete` or `incomplete`, whose result gates approval
  of the run report.
- **Run authorization**: a single-use, unedited maintainer comment on a
  tracking issue (never #185) that names one run by the workflow's
  `run_number` and its permitted effects.
- **Review report**: a sanitized, revision-bound pass or fail per criterion
  with blockers and owners.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For each of the two locked stages, an independent reader of the
  procedure names the same qualifying reader and the same prerequisites,
  with no reference to a replica, simulated lock or substituted result.
- **SC-002**: The offline binding fixture catalog lists zero, multiple,
  foreign, tied and cross-view-mismatched own-start cases, each expecting
  `own lock unbound` and no agreement, and the single valid case expecting
  19/19, 7/7 and a separate bound own start; when the verification-round
  feature runs the catalog, 100 % of cases give the expected result.
- **SC-003**: The effects list in the procedure and in a sample run
  authorization match item for item; every other change category maps to a
  stop condition.
- **SC-004**: An independent review report covers 100 % of the FR-014
  criteria with a verdict each, is bound to the reviewed revision, and names
  an owner for every open blocker.
- **SC-005**: A scan of all procedure examples and of the fixture catalog's
  expected outputs finds no event or actor IDs, logins, comment text,
  reference contents, digests or credentials.
- **SC-006**: No statement in the procedure or its review treats the design,
  the review, offline tests or a passing run as recovery, as permission to
  resume #185, or as proof for another stage or incident.

## Assumptions

- #257's Level 1 contract (digests, transport, derivation, outcomes,
  authorization) is reused as is. Until #257 is approved and merged, the
  reused parts are cited from its open head (`1bd0d58` on 2026-12-21) and
  may change; the independent review waits for the merged revision (Q9).
- The verification-round production change is a separate SDD feature opened
  by the maintainer. This feature delivers the procedure, its contract, its
  offline fixture catalog and its review only; the verification-round
  feature implements and runs the fixtures.
- The workflow bot account and the trusted triage workflow keep their current
  identity and step structure; any change reopens this design.
- Today's facts of #185 (open, not draft, head `c12efc1`, no lock label) are
  observations from public reads on 2026-12-21 and are rechecked by the
  run's preconditions, never assumed.
- Clarify question Q8 of the pre-feature draft (whether to move the design
  into this directory with a pull request) is withdrawn: the maintainer
  explicitly requested this draft pull request.
