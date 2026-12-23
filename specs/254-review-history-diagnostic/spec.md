# Feature Specification: Diagnose hosted review history without changing PR state

**Feature Branch**: `copilot/feature-diagnose-hosted-review-history`

**Issue**: #254

**Created**: 2026-12-21

**Status**: Draft

**Input**: [Feature #254](https://github.com/PerfectThymeTech/agentic-engineering/issues/254).
The offline investigation of #241 in #247 cannot establish whether hosted
readers agree today. The [maintainer decision on #247](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7907034597)
splits hosted verification into two levels and assigns the read-only
diagnostic workflow to this issue. It does not authorize a hosted run.
The review-history rules come from [#215's reader contract](../215-fix-review-history/contracts/review-history.md)
and [decision model](../215-fix-review-history/data-model.md); this feature
observes them and changes neither.

#247 merged as `d081219` on 2026-12-21, so its two-level contract is
human-approved: [#241 FR-007 and SC-002](../241-hosted-lock-history/spec.md#functional-requirements),
the [incident evidence model](../241-hosted-lock-history/data-model.md) and
the [incident verification contract](../241-hosted-lock-history/contracts/incident-reference.md).
This specification is reconciled with it (FR-014). Where they differ,
#247's contract governs the incident; this feature only adds the
diagnostic's own controls.

The #185 hold stands. A passing diagnostic does not unblock #185, #237 or
#224. #185's incident reference stays separate from #237's evidence and from
the #224 post-claim interval tracked in #253.

## Clarifications

### Session 2026-12-21

Round 1 (presentation `P254a`, spec revision `790766f`), answered by
@marvinbuss in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153):

- Q1: How should this feature proceed while #247's revised two-level contract isn't yet recorded and approved? → A: Option A. Clarify and plan continue now. The analyze gate and implementation approval wait until #247's revised contract is human-approved; then this spec is reconciled with it. Covers FR-014.
- Q2: How should the diagnostic run the triage pre-check stage, whose reader is inline JavaScript? → A: Option A. Extract the script byte-for-byte from the pinned default-branch workflow, check its digest and run it with a read-only client; if extraction or the digest check fails, report `equivalence not established`. Covers FR-002.
- Q3: Which token scopes may the diagnostic hold, given that gates and sweep run with pull-request write access? → A: Option A. `GITHUB_TOKEN` with read scopes only. A stage's effective access counts as matching only when the diagnostic demonstrates the same read visibility; otherwise `equivalence not established`. Covers FR-002, FR-009, FR-013.
- Q4: Where should the private identity reference live during a hosted run? → A: "Compare independently reviewed aggregate digests" (short answer). The private reference itself never enters a hosted run; the run compares aggregate digests of what each view returns with independently reviewed aggregate digests of the reference. Covers FR-004, FR-007.
- Q5: How should the diagnostic enforce the separate written approval that every hosted run needs? → A: Option B. A dispatch input links the written approval; before any read, the job verifies that a maintainer wrote it for this PR, head and reference version, and that the actor is a maintainer. Covers FR-008, FR-012.
- Q6: Which caps and reserves should bound one hosted run? → A: Option A. Per view 20 pages; per stage 60 requests and 3 minutes; per run 200 requests and 10 minutes; stop when REST or GraphQL headroom falls below 50% of the hourly limit; 2 minutes reserved for clean exit. Covers FR-006, SC-005.
- Q7: Where should the outcomes appear, and what should the run's conclusion mean? → A: Option A. Run log only. The run succeeds when every stage reported an outcome, including disagreement, and fails only when the diagnostic itself couldn't run safely. Covers FR-007, FR-009.

Round 2 (presentation `P254b`, spec revision `ef78d1f`), answered by
@marvinbuss in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7910254088):

- Q8: Which independently reviewed aggregate digests should each view be compared with, so the hosted run can still tell the FR-005 outcomes apart without seeing identities? → A: Option A. Per view, reviewed digests over canonical records up to a reviewed cut-off time: one for the ordered start sequence and one for the boundary set (thread, instruction, reply, start), plus the reviewed start and boundary counts. Events after the cut-off count as drift. The same reply adds: use only these independently reviewed digests, counts and cut-off, never the private source. Covers FR-004, FR-005, SC-001.
- Q9: Where should the reviewed aggregate digests live so a hosted run reads them only from a trusted source? → A: Option A. A versioned file on the default branch, added through its own independently reviewed PR and bound to the repository, PR, incident and reference version; the job reads it only from its trusted checkout. Covers FR-004, FR-008, FR-012.
- Q10: Which written approvals should the diagnostic accept, and how should it keep each approval to one run? → A: Option A. An issue or PR comment in this repository whose author is a maintainer under the existing rule (listed in `SDD_MAINTAINERS`, else `CODEOWNERS`, and holding admin, maintain or write access), naming the repository, PR, head SHA and reference version. The run name carries the approval's comment ID, and the job refuses if an earlier diagnostic run used it. The same reply adds: prove single use under concurrent attempts, reruns and delayed run visibility, and test these cases; if prior use or exclusive authorization can't be established, stop before the diagnostic, because an absent result doesn't prove no prior use. Reconcile with #247 before analysis. No hosted execution, new secret, permission change, lock, implementation approval or merge. Covers FR-008, FR-010, FR-012, FR-013, FR-014, SC-008.

Round 3 (presentation `P254c`, spec revision `190c9a0`), answered by
@marvinbuss in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7913973897):

- Q11: How should a run establish that its approval is used once and by it alone, given that a run listing can't prove no prior or concurrent use? → A: Option A. The approval also names the diagnostic workflow file and the run number its run will get. The job proceeds only when its own workflow and `GITHUB_RUN_NUMBER` match the approval and `GITHUB_RUN_ATTEMPT` is 1. If another dispatch takes that number first, the maintainer's run stops and needs a new approval. Q10's listing check stays as an extra refusal, never as proof. Covers FR-008, FR-010, FR-012, SC-008.

Reconciliation with #247's merged contract (`d081219`), as Q1 and FR-014
require, on @marvinbuss's [request](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7917837114).
These follow from that approved contract; they aren't new answers:

- Level 2: [#241 Q10 and Q11](../241-hosted-lock-history/spec.md#session-2026-12-21) assign the controlled integration procedure to #258. Only a real lock on #185, taken by trusted triage under separate future written authorization naming that run, can qualify. This feature neither writes nor runs that procedure. Its Level 2 lines name #258 as owner. Covers FR-001, US3, SC-004.
- Reference: each stage compares against "the same verified incident reference" (#241 contract, Hosted identity proof). The reviewed digests may only be computed from a reference version accepted under #241's offline reference acceptance, and they name its approved report and incident head. Covers FR-004, Assumptions.
- Cross-view identity: the [#241 evidence model](../241-hosted-lock-history/data-model.md) requires equivalent stable IDs across views, and an unprovable mapping isn't a match. Each view's reviewed digests use that view's own IDs from the reference's proven mapping. Covers FR-004.
- Scope: check repository, PR, head and interval first (the head compared is the approval's; see Q13 below). An observation is keyed by reader, effective revision, live head and read interval. Covers FR-002.
- Meaning of `agree`: a stage is verified only if both views pass every comparison. An `agree` from an authorized run after the independent review is that stage's read-only diagnostic evidence under #241 FR-007. Three diagnostic matches aren't five verified readers, and a match is evidence, not permission to resume. Covers FR-005, FR-012.

Analyze pass 1 answers (presentation `P254d`), from @marvinbuss's
[reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7919997964):

- Q: How should boundary eligibility enter the canonical Boundary record? → A: Option A. Each canonical boundary record carries its eligibility (`eligible`, per #215's rule), as #241's Boundary does, so the boundary digest changes when any boundary's eligibility changes. Covers FR-004.
- Q: Which head must a stage's live head equal, and is scope checked first? → A: Option B. Scope is checked first. The live head must equal the head the approval names; the reference's incident head is recorded as metadata and isn't compared with it (refined by Q17: compared only to classify an eligibility-only difference). #185's head moved from `e4da6d6` to `c12efc1` when main was merged into it, so requiring the incident head would block every run until a new reference is accepted. At a live head other than the incident head, a view whose boundaries differ from the reviewed ones only in eligibility reports `equivalence not established` (`eligibility at later head`), never `agree`. Covers FR-002, FR-004, FR-005.
- Q: What should each view's reviewed digests encode? → A: Option A. The complete verified incident set (19 starts and 7 boundaries for #185) in that view's own stable IDs, never the view as it was observed at incident time with its omissions. Covers FR-004.

Analyze pass 2 answers (presentation `P254e`), from @marvinbuss's
[reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7921094228):

- Q: How should the GraphQL view establish each start's actor ID, which the unchanged readers never request? → A: Option A. After the stage's reader finishes, the diagnostic makes one separately reviewed, bounded, read-only GraphQL `nodes(ids:)` query for the actor of each labeled event the reader returned, keyed by event ID. It counts against the caps, never alters the reader's request or response, and fails closed (`graphql inconsistent`, `invalid record`) if any actor can't be established. (Refined by Q24 below: one query document sent as one request per batch of at most 100 event IDs; a 403 or 404 on it is `access differs`.) Covers FR-004.
- Q: How should the eligibility-at-later-head rule be stated consistently? → A: Option A. `incident_head` is neither an authorization nor a scope gate; it is compared with the live head only to classify an eligibility-only difference. The rule applies only when the same view is complete and fault-free, its start digest, boundary identity digest and counts match, and its boundary digest differs. Drift and a head change take precedence; a start mismatch in the same view prevents it; it takes precedence over a mismatch in the other view. Covers FR-002, FR-005.
- Q: Which outcome does a scope mismatch produce: run refusal or a stage's `equivalence not established`? → A: Option A. At authorization, a repository, PR or head unequal to the approval refuses the run (`approval mismatch`). A stage's `scope mismatch` applies only when, after authorization, the live head no longer equals the approval's head before that stage binds. Both happen with zero history requests. Covers FR-002, FR-008, SC-001.
- Q: How should the pre-check stage's SC-001 tests be specified? → A: Option A. The pre-check control asserts 19/19 starts and 7/7 boundaries in both views, and a pre-check case where REST isn't read yields `source skipped`. Covers SC-001.
- Q: How should a reference for a different incident be rejected? → A: Option B. The independently reviewed digest PR verifies the incident (provenance); the run checks repository, PR and reference version. Covers FR-004, Edge cases.
- Q: Which visibility faults are access-equivalence failures and which stop the run? → A: Option A. On an endpoint the stage's reader used, a 403 or 404, a hidden or `ghost` actor or a `null` node means `equivalence not established` (`access differs`). `stopped` (`visibility uncertain`) applies only when the diagnostic can't read completeness or its own binding reads (authorization, rate limit) fail. (Refined by Q24 below: faults are classified by request purpose, and an unreadable authorization value refuses the run.) Covers FR-002, FR-006, Edge cases.

Analyze pass 3 answers (presentation `P254f`, spec revision `b3ac773`),
from @marvinbuss in a live agent session (the GitHub Copilot app Project
conversation that coordinates this PR's follow-up work), recorded
verbatim in [questions.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/d4e44a3711486eee69c6ec51f78de999d0e5a168/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254f).
Q22, Q27, Q30, Q34 and Q37 change only the design, and Q31, Q32, Q35, Q36
and Q38 only the tasks; they are applied there.

- Q23: How should single use hold when an approval is edited between two runs? → A: Option A. Refuse any approval that was ever edited (its `updated_at` differs from its `created_at`), with reason `approval edited`, even if the edit came before the run was created. Test an edit between runs that names a later run number, and a lagging listing. Covers FR-008, SC-008.
- Q24: How should faults be classified by request purpose, and how is the actor query batched? → A: Option A. Three purposes. Reader read (a request the stage's reader itself makes): 403/404, a hidden or `ghost` actor or a `null` node is `access differs`. Actor enrichment (one reviewed query document, sent as one request per batch of at most 100 event IDs, outside the reader-equivalence evidence): 403/404 is `access differs`; a missing node or actor is `graphql inconsistent` (`invalid record`). Diagnostic reads: a value unreadable at authorization refuses the run with that check's fixed reason; one unreadable during a stage (the head re-read, rate-limit headers) stops the stage (`visibility uncertain`). Test 101 IDs, cap accounting and unchanged reader traffic. Covers FR-002, FR-004, FR-006.
- Q25: How should FR-005 name the qualifying outcome and the Q13 clarification be reconciled with Q17? → A: Option A. Only `agree`, from an authorized run after the independent review, is that stage's read-only diagnostic evidence under #241 FR-007. The Q13 clarification is marked as refined by Q17, and the reviewed digest set entity no longer calls the incident head metadata. Covers FR-005, Key entities.
- Q26: How should the caps be guaranteed when a request in flight can cross them? → A: Option A. Each request and the pre-check's Node child get a timeout equal to the remaining stage or run budget minus the exit reserve; the run budget starts at the run's `created_at`. (The run budget is the job's 12 minutes, so after the 2-minute exit reserve every request ends by the 10-minute run deadline; a stage's timeout also ends by its own 3-minute deadline.) Before each send, the last observed headroom minus one request's cost must be at least 50%. The rate-limit guarantee is stated as "never sends when its last observation would fall below the reserve". Test a slow request and a response crossing the reserve. (Refined by Q64 below: the earlier of the stage and run deadlines, with the exit reserve deducted once.) Covers FR-006, SC-005.
- Q28: How should the diagnostic obtain each reader's start and boundary records, which neither reader returns? → A: Option A, with the short qualifier "pre-check cross-check uses needs_triage and its report counts". Derive records from the transport-recorded pages with one reviewed derivation of #215's and #241's rules, then cross-check them against the reader's own decision: for gates and sweep, the reply-time set the reader computes; for the pre-check, `needs_triage` and the counts in its `Review history:` report (refined by Q39 below: the per-view counts and whether REST was read; `needs_triage` isn't compared). Any disagreement is `equivalence not established` (`reader decision differs`). A start is eligible when the reader's start rule accepts the event. Covers FR-003, FR-004.
- Q29: What evidence demonstrates a stage's identity and equal read visibility? → A: Option A, with the short qualifier "A but header check REST only; GraphQL needs error-free success". Identity: `GET /installation/repositories` succeeds and lists this repository (only installation tokens can make it). Visibility: every REST reader request succeeds and its `x-accepted-github-permissions` header names only read permissions; every GraphQL reader request succeeds without `errors`. Missing evidence is `equivalence not established` (`identity unknown` or `access differs`), never `agree`. Covers FR-002.
- Q33: Should FR-003 require exhausting only the sources the reader requests? → A: Option A. Exhaust only the sources the unchanged reader requests; never fetch a skipped source to complete the comparison. Covers FR-003.

Analyze pass 4 answers (presentation `P254g`, spec revision `4d69f68`),
from @marvinbuss in a live agent session (the GitHub Copilot app Project
conversation), recorded verbatim in [questions.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/101615e59ba364faef541bda15831008e88eea8f/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254g).
Q41, Q42, Q44 and Q45 change only the design; they are applied there.

- Q39: How should the pre-check cross-check use `needs_triage`, which no derived record produces? → A: Option B, replacing Q28's pre-check qualifier. Compare the per-view `pages`, `events` and `locks` counts of the pre-check's `Review history:` report and whether it read REST (`not required` means no derived boundaries); keep `needs_triage` in memory, uncompared. Covers FR-004.
- Q40: What must the cross-check expect when the reader fails closed or returns before reading history? → A: Option A. A fixed table maps each reader category to the view outcome the derivation must also show: `missing round start` or `round starts disagree` → the view whose derived starts differ from the reviewed ones; an early return before any history read → `source skipped` (`not read`) in both views; a repeated cursor, even on the last page → `partial page` in that view (refines Q34). `reader decision differs` applies only when they don't match. Test removing the latest start before a boundary reply, and the early return. Covers FR-004, SC-001.
- Q43: How should the headroom rule and the run deadline apply before anything has been observed? → A: Option A. `GET /rate_limit` (counted in the request caps, not against the rate limit) is the run's first request and gives REST and GraphQL headroom; the run record is read next, before the other authorization reads, so the run deadline is known. Covers FR-006, SC-005.

Analyze pass 5 answers (presentation `P254h`, spec revision `8acbf27`),
from @marvinbuss in a live agent session (the GitHub Copilot app Project
conversation, relayed by its coordinator), recorded in [questions.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/59e06f4aa5cc8cb22f9a5394810861f4089e16a8/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254h).
Q46, Q47, Q48 and Q50 change only the design; they are applied there.

- Q49: Should the cross-check compare the view outcome class or the exact fault, and what do catch-all categories expect? → A: Option A. It compares the view and outcome class, never the reason; the printed reason comes from the derivation. `review data unavailable or invalid`, `permission unavailable` and the pre-check's untyped errors with no recorded transport fault expect a fault in the source's view. Covers FR-004, SC-001.
- Q51: Should the pre-check's `not required` match no derived eligible boundaries rather than no derived boundaries? → A: Option A. `not required` ⇔ no derived eligible boundaries; a case where every boundary is ineligible is tested. Covers FR-004.

Analyze pass 14 answers (presentation `P254m`, design revision `2759580`),
from @marvinbuss on [PR #257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7953237054).
Q63 and Q65 change only the design and tasks; they are applied there.

- Q64: Should FR-006 state the request deadline as the earlier of the stage and run deadlines? → A: Option A. Each request, and the pre-check's Node child, ends at the earlier of its stage deadline (stage start plus 3 minutes) and the run deadline (`created_at` plus 10 minutes). The 2-minute exit reserve is the gap to the job's 12-minute limit, deducted once inside the job, never from a stage. Covers FR-006, SC-005.

Analyze pass 15 answers (presentation `P254n`, design revision `6da9441`),
from @marvinbuss on [PR #257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7953849400).
Q66–Q69 change only the design and tasks; they are applied there.

- Q70: How should FR-006 state the request deadline given the two bootstrap reads? → A: Option B. Each request, and the pre-check's Node child, ends at its earliest applicable deadline, with one cross-reference to research.md R8's bootstrap rule from FR-006, SC-005 and contracts/transport.md: until `GET /rate_limit` and the run record are read, only the job's 12-minute timeout bounds them and nothing else is sent; authorization requests then end at the run deadline, and stage requests and the Node child at the earlier of the stage and run deadlines. Covers FR-006, SC-005.

Review E5034153418, maintainer decision (@marvinbuss,
[PR #257 discussion_r5034728711](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034728711),
2026-12-23, on the evidence in
[discussion_r5034580164](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#discussion_r5034580164)):
design direction, not implementation approval.

- E5034153418: What should a stage report when its records can't show which view's record the reader was dereferencing when it threw? → A: A conservative non-agreement that explicitly says the source is unknown: `equivalence not established` (`fault source unknown`), using the existing outcome. Precise attribution stays wherever the records prove it. No new reader, no copy of `groupSource`, no host signal and no transport change. Covers FR-004, FR-005.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tell an incomplete read from a changed observation (Priority: P1)

A maintainer runs the diagnostic once, with separate written approval, and
learns for each eligible stage whether its trusted reader sees the same
history as the reviewed reference today. If not, the outcome names which
kind of problem it is: an incomplete REST timeline, an inconsistent GraphQL
view, a reader that skipped a source, or an observation that changed.

**Why this priority**: Without this distinction a maintainer can't tell
whether a disagreement is a visibility gap, a reader defect or new activity.
Counts alone (12 versus 19 starts on #185) don't locate the cause.

**Independent Test**: Offline, replay the 19-start, 7-boundary control and
each fault class through every eligible stage's own reader logic. Each case
yields one fixed outcome per stage and no other output.

**Acceptance Scenarios**:

1. **Given** both fully paginated views match the reference on all 19
   starts and all 7 boundaries, **when** a stage is diagnosed, **then** it
   reports present agreement for that stage only, with the observation time
   and reader revision, and states that this is not historical reconstruction.
2. **Given** the REST timeline omits a start that GraphQL returns,
   **when** a stage is diagnosed, **then** it reports an incomplete REST
   timeline, not agreement and not a GraphQL fault.
3. **Given** GraphQL returns a start the reference doesn't hold, or holds it
   with a different event ID, actor ID, action, label, UTC time or order,
   **when** a stage is diagnosed, **then** it reports an inconsistent GraphQL view.
4. **Given** a stage's reader skips the independent view because it found
   no decisive boundary, **when** that stage is diagnosed, **then** it
   reports the skipped source and never counts it as agreement.
5. **Given** the head, history or reference changes during or between the
   reads of one stage, **when** that stage finishes, **then** it reports a
   changed observation and no comparison result.
6. **Given** equal totals with one substituted event at the same UTC time,
   **when** compared, **then** the stage reports a mismatch, not agreement.

---

### User Story 2 - Verify isolation before any hosted run (Priority: P1)

An independent reviewer confirms, from the code, the compiled workflow and
offline tests alone, that the diagnostic can't change PR state, locks or
other automation and can't grant any authority.

**Why this priority**: Normal gate, sweep and triage runs can write state or
start downstream work. A diagnostic that could do the same would risk the
incident it's meant to explain.

**Independent Test**: Run the negative transport tests and inspect the
compiled workflow, without a hosted run.

**Acceptance Scenarios**:

1. **Given** any request that would create, change or delete state, **when**
   the diagnostic's transport receives it, **then** it refuses before
   sending and the stage stops with a fixed reason.
2. **Given** the compiled workflow, **when** a reviewer inspects it, **then**
   it shows a manual maintainer trigger on the default branch only, no
   event triggers, no write effects, no artifacts, no caches, no outputs
   another job or workflow consumes, no dispatches and no shared lock or
   cancellation group with normal checks.
3. **Given** the diagnostic finishes with any outcome, **when** normal
   checks run on the same PR afterwards, **then** their inputs, required
   checks and results are unaffected by it.

---

### User Story 3 - Keep unprovable stages visibly unverified (Priority: P1)

A maintainer sees which stages this diagnostic can't establish and why,
instead of a partial result presented as proof.

**Why this priority**: Three diagnostic matches aren't five verified
readers. An unlocked replica isn't equivalent to the locked snapshot.

**Independent Test**: Run the offline control and confirm the locked
snapshot and publication are always reported unverified, and that a stage
whose equivalence can't be demonstrated reports why.

**Acceptance Scenarios**:

1. **Given** any run, **when** outcomes are reported, **then** the locked
   snapshot and publication stages are `unverified` and name the separate
   controlled integration verification that #258 owns.
2. **Given** a stage whose reader revision, identity, effective access or
   scope can't be demonstrated equal to its hosted job, **when** diagnosed,
   **then** it reports `equivalence not established` with a fixed reason
   and no comparison result.

---

### User Story 4 - Follow a safe operator procedure (Priority: P2)

A maintainer who has separate written approval for one hosted run follows a
documented procedure: preconditions, trigger, caps, how to stop, how to read
outcomes and what a pass does not mean.

**Why this priority**: The procedure only matters once the design is
reviewed and a run is authorized, which this feature does not do.

**Independent Test**: A reviewer walks through the documented procedure
against the compiled workflow and finds every precondition enforced or
explicitly checked by the operator.

**Acceptance Scenarios**:

1. **Given** no recorded written approval, missing inputs or an unreviewed
   reference, **when** a maintainer follows the procedure, **then** it says
   to stop before triggering a run.
2. **Given** a passing diagnostic, **when** the maintainer reads the
   documentation, **then** it states that the result does not unblock #185,
   #237 or #224 and grants no repair, review, readiness, publication,
   activation or merge authority.

### Edge Cases

- A partial or repeated page, a missing or non-advancing cursor while
  another page exists, or a missing next link stops that view as
  incomplete; a later page can't repair it. A last page needs no cursor,
  but a cursor that repeats an earlier one is a partial page even on the
  last page, as both readers treat it.
- A reader that fails closed or returns before reading history (a
  closed, draft or fork PR for the pre-check) is cross-checked against
  the outcome a fixed table assigns to its category, not reported as
  `reader decision differs`: a REST omission before a boundary reply
  stays `rest incomplete`. Readers that name the same fault differently
  agree as long as the view and outcome class match.
- The pre-check throws an untyped error with no recorded transport
  fault, and its records leave a possible throw site in each view: for
  example, its last read is a REST source whose login isn't a string,
  which it may have rejected on an earlier condition before throwing on
  thread data it had already read. Telling the two apart would need the
  script's own acceptance conditions run again, a throw site reported by
  the host or another read, so the stage reports `equivalence not
  established` (`fault source unknown`), not a guessed `rest incomplete`
  or `graphql inconsistent`. When the records leave a possible throw site
  in only one view, that view's outcome stays.
- Duplicate events, or two events at the same UTC second whose order the
  view can't establish, are ambiguous, not agreement.
- New label events after the reference's boundary are drift. They're
  reported as a changed observation for present agreement and never
  re-interpreted as part of the incident.
- #185's head has moved past the incident head. The run still reads at
  the head the approval names; a view that differs from the reviewed
  digests only in boundary eligibility at that later head yields
  `equivalence not established`, not `agree`.
- The head moves after authorization but before a stage binds: that
  stage reports `equivalence not established` (`scope mismatch`) without
  reading history. An approval whose head differs from the live head at
  authorization refuses the whole run.
- A reference bound to a different repository, PR or version is rejected
  before any read. The incident is verified by the independent review of
  the digest file's PR, not by the run. #185's reference is never applied
  to #237, #224 or #253.
- Rate-limit headroom below the reserve or an expired time cap stops with
  a fixed reason; a slow request ends at its stage or run deadline
  instead of overrunning it. So does a completeness or binding read the
  diagnostic itself can't make during a stage (the head re-read,
  rate-limit headers): `stopped` (`visibility uncertain`). A value the
  diagnostic can't read at authorization refuses the run. A 403 or 404,
  a hidden or `ghost` actor or a `null` node on a request the stage's
  reader made means that stage's access differs: `equivalence not
  established` (`access differs`). On the diagnostic's actor query, a
  403 or 404 is `access differs` and a missing node or actor is
  `graphql inconsistent` (`invalid record`).
- A request to run on a PR branch, a fork, or code other than the trusted
  default branch is refused.
- A missing approval link, an approval not written by a maintainer, or
  one bound to a different PR, head or reference version stops the run
  before any history read. So does an actor who isn't a maintainer.
- Two runs started with the same approval at nearly the same time, a rerun
  of an earlier attempt, or an earlier run that a listing doesn't show yet:
  at most one run proceeds past authorization. Any run that can't establish
  that the approval is unused and that it alone holds it stops before any
  history read. An empty or incomplete run listing is never proof of no
  prior use.
- A run whose number differs from the one its approval names, a rerun
  (attempt above 1), a run created before its approval, or an approval
  that was ever edited (including an edit between two runs that renames
  a later run number) stops before any history read and needs a new
  approval.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Define two levels. **Level 1**, this diagnostic, covers only
  the gates, sweep and triage pre-check stages. **Level 2**, controlled
  integration verification, covers the locked snapshot and publication. It
  is a separate, independently reviewed procedure owned by #258. Only a
  real lock on #185, taken by trusted triage under separate future written
  authorization naming that run, can qualify. This feature neither writes
  nor runs that procedure. Report both Level 2 stages as `unverified` in
  every outcome, naming #258 as owner. Never report a simulated lock, another
  stage's reader or a skipped source as proof for any stage.
- **FR-002**: For each Level 1 stage, run that stage's own trusted reader
  logic from one pinned default-branch revision; don't reimplement it.
  Demonstrate, for each stage independently, the reader revision, stage
  equivalence (inputs, source order, pagination, validation and boundary
  rules), the identity the reads authenticate as, the observed effective
  access and the scope (repository, PR, live head and read interval),
  checking scope first. The repository and PR must equal both the
  approval's and the reviewed digests'; the live head must equal the head
  the approval names. A mismatch at authorization refuses the run
  (FR-008); a stage reports `scope mismatch` only when the live head
  moved after authorization, before that stage binds, and reads no
  history. The reviewed digests' incident head is neither an
  authorization nor a scope gate: it is compared with the live head only
  to classify an eligibility-only difference (FR-005). Never infer equivalence
  from job names or permission declarations. If any item can't be
  demonstrated, report `equivalence not established` with a fixed reason
  and stop that stage. For the triage pre-check, whose reader is inline
  JavaScript in `sdd-review-triage.md`, extract the script byte-for-byte
  from the pinned default-branch workflow, check its digest and run it with
  a read-only client; if extraction or the digest check fails, report
  `equivalence not established`. Read with `GITHUB_TOKEN` holding read
  scopes only. Demonstrate identity by a read only an installation token
  can make: `GET /installation/repositories` succeeds and lists this
  repository. Count a stage's effective access as matching only when the
  diagnostic demonstrates the same read visibility that stage has: every
  REST reader request succeeds and its `x-accepted-github-permissions`
  header names only read permissions, and every GraphQL reader request
  succeeds without `errors`. Missing evidence is `equivalence not
  established` (`identity unknown` or `access differs`), never `agree`.
  Classify each fault by the request's purpose. On a reader read (a
  request the stage's reader itself makes), a 403 or 404, a hidden or
  `ghost` actor or a `null` node is an access difference (`access
  differs`). On the diagnostic's actor enrichment (FR-004), a 403 or 404
  is `access differs` and a missing node or actor is `graphql
  inconsistent` (`invalid record`); enrichment is not reader-equivalence
  evidence and leaves the reader's own traffic unchanged. On the
  diagnostic's own reads, a value it can't read at authorization refuses
  the run with that check's fixed reason (FR-008); one it can't read
  during a stage (the head re-read, rate-limit headers) stops that stage
  (`stopped`, `visibility uncertain`).
- **FR-003**: Exhaust each source the stage's unchanged reader requests
  (the REST timeline, the GraphQL label timeline), following next links
  and cursors to explicit exhaustion, within the caps of FR-006. Never
  fetch a source the reader skipped to complete the comparison. Report
  separately whether the stage's own reader read or skipped each source.
- **FR-004**: Compare each view independently to a separately reviewed,
  versioned, private identity reference bound to one repository, PR and
  incident. The private reference itself never enters a hosted run.
  Instead, aggregate digests computed offline from it, and independently
  reviewed, are the comparison target: the run computes the same aggregate
  digests from each fully paginated view and compares them. The digests
  cover stable event IDs, actor IDs, action, label, UTC time, order,
  eligibility and the exact thread, instruction, reply and start of every
  decision boundary, so a match verifies all of them. For each view, the
  reviewed digests are: one over the ordered start sequence, one over the
  boundary set (thread, instruction, reply, start and eligibility) and one
  over the same boundary set without eligibility, all over canonical
  records up to a reviewed cut-off time, plus the reviewed start and
  boundary counts. Each view's digests and counts encode the complete
  verified incident set (for #185, 19 starts and 7 boundaries) in that
  view's own IDs, never the view as observed at incident time with its
  omissions. Events after the cut-off count as drift. Derive each view's
  start and boundary records from the pages the transport recorded, with
  one reviewed derivation of #215's and #241's rules; a start is eligible
  when the reader's start rule accepts the event. Cross-check the
  derivation against the reader's own decision: for gates and sweep, the
  reply-time set the reader computes; for the pre-check, the per-view
  `pages`, `events` and `locks` counts in its `Review history:` report
  and whether it read REST (`not required` means no derived *eligible*
  boundaries, Q51); the pre-check's `needs_triage` isn't compared. When the reader fails
  closed or returns before reading history, the cross-check instead
  expects the view outcome a fixed table assigns to the reader's
  category (research.md R5): `missing round start` or `round starts
  disagree` → a view whose derived starts differ from the reviewed ones;
  an early return before any history read → `source skipped` (`not
  read`) in both views; a repeated cursor, even on the last page →
  `partial page` in that view; GraphQL `errors` and a missing or hidden
  author → `access differs` (FR-002, Q48); a generic category such as
  `review data unavailable or invalid` with no recorded transport fault
  → a fault in the view whose source was being read (Q49), or, when the
  records leave a possible throw site in both views, the unknown-source
  result of FR-005 (E5034153418); every other
  category → its listed fault in that view. The cross-check compares
  the view and its outcome class (`rest incomplete` or `graphql
  inconsistent`, `observation changed`, `source skipped`, `access
  differs`), never the exact reason; the printed reason comes from the
  derivation (Q49). Access failures (FR-002) take precedence over
  ordinary source faults and over `source skipped`. Any disagreement makes the
  stage `equivalence not established` (`reader decision differs`); it
  applies only when the reader's decision and the derivation don't
  match. The unchanged
  GraphQL readers don't request actors, so after a stage's reader
  finishes, the diagnostic sends one separately reviewed, bounded,
  read-only GraphQL `nodes(ids:)` query document, as one request per
  batch of at most 100 event IDs, for the actor of each labeled event
  that reader returned, keyed by event ID. It counts against the caps and
  never alters the reader's request or response; a missing node or actor
  makes the GraphQL view `graphql inconsistent` (`invalid record`), and a
  403 or 404 is `access differs` (FR-002). Use only
  these reviewed digests, counts and cut-off as the comparison target,
  never the private source. They live in a versioned file on the default
  branch, added through its own independently reviewed PR and bound to
  the repository, PR, incident and reference version; the job reads it
  only from its trusted checkout. The reviewed digests may only be
  computed from a reference version accepted under #241's offline
  reference acceptance: an approved passing sanitized report. The file
  names that report and the incident head. Each view's records use that
  view's own stable IDs from the reference's proven cross-view mapping.
  An unaccepted reference or an unprovable mapping is a missing
  prerequisite, not a match. Reject reviewed digests whose repository, PR
  or reference version doesn't match before any read; the incident is
  verified by the digest file PR's independent review, not by the run. Never use the sanitized fixture
  digest as proof of live identities.
- **FR-005**: Classify each stage's result into exactly one fixed outcome:
  `agree`, `rest incomplete`, `graphql inconsistent`, `source skipped`,
  `observation changed`, `equivalence not established`, `stopped` (with a
  fixed reason) or, for Level 2 only, `unverified`. Label every Level 1
  result as present agreement at its observation time, never as
  historical reconstruction. `agree` requires both views to pass every
  comparison. At a live head other than the reviewed incident head, a
  view that is complete and fault-free, whose start digest, boundary
  identity digest and counts match the reviewed ones and whose boundary
  digest doesn't, reports `equivalence not established` (reason
  `eligibility at later head`), never `agree`: eligibility computed at
  the incident head can't be assumed at a later one. A head change or
  drift takes precedence; a start mismatch in the same view prevents
  this outcome; it takes precedence over a mismatch in the other view.
  A view's fault outcome needs proof of the view: when a reader fails
  closed with an error that names no view and no recorded transport
  fault, and the stage's records leave a possible throw site in both
  views, so only the reader's own acceptance conditions, a throw site
  reported by the host or another read could tell which view's record it
  was dereferencing, the stage reports `equivalence not established`
  (reason `fault source unknown`), never `agree` and never a guessed
  `rest incomplete` or `graphql inconsistent`. It takes the place of
  those two outcomes in the precedence; every outcome that ranks above
  them still wins, and precise attribution stays wherever the records
  leave a possible throw site in only one view (E5034153418).
  Only `agree`, from an authorized run after the independent review, is
  that stage's read-only diagnostic evidence under #241 FR-007. Every
  other outcome leaves the stage unverified.
- **FR-006**: Bound every run by finite caps: 20 pages per view; 60
  requests and 3 minutes per stage; 200 requests and 10 minutes per run.
  Stop when REST or GraphQL rate-limit headroom falls below 50% of the
  hourly limit, keeping that reserve for normal automation, and reserve
  2 minutes of the run for clean exit. Each request, and the pre-check's
  Node child, ends at its earliest applicable deadline, so no request
  outlives a cap: an authorization request at the run deadline (the
  run's `created_at` plus 10 minutes), and a stage request or the Node
  child at the earlier of its stage deadline (the stage's start plus 3
  minutes) and the run deadline. The two bootstrap reads below come
  before `created_at` is known, so only the job's timeout bounds them
  (research.md R8, *Bootstrap rule*); the 2-minute exit reserve
  is the gap between the run deadline and the job's 12-minute limit,
  deducted once, never from a stage's 3 minutes. Before each send, require the
  last observed headroom minus one request's cost to be at least 50%:
  the diagnostic never sends when its last observation would fall below
  the reserve (it can't bound other workflows' API use). The run's first
  request is `GET /rate_limit` (counted in the request caps, not against
  the rate limit), which gives the REST and GraphQL headroom; the second
  is the run record (`GET /actions/runs/{GITHUB_RUN_ID}`), so the run
  deadline is known before any other read. Stop on
  exhaustion, missing inputs or uncertain visibility: a completeness or
  binding read during a stage (the head re-read, rate-limit headers) the
  diagnostic itself can't make. An unreadable authorization value
  refuses the run instead (FR-008).
- **FR-007**: Emit only the fixed per-stage outcomes with validated
  revisions, counts, reference version and UTC times, and only to the run
  log. Never emit raw history, reference contents, observed or reference
  digests, event or actor identities, comment text, raw errors or
  credentials. The run concludes successfully when every stage reported an
  outcome, including disagreement, and fails only when the diagnostic
  itself couldn't run safely; its conclusion is never a verdict on the PR.
- **FR-008**: Run only from trusted default-branch code, only when a
  maintainer starts it manually. Require a dispatch input linking the
  written approval for the run. Before any history read, verify that the
  actor is a maintainer and that a maintainer wrote the linked approval
  for this PR, live head and reference version; otherwise stop
  (`approval mismatch`) before any history read. Accept as the
  approval only an issue or PR comment in this repository whose author is
  a maintainer under the existing rule (listed in `SDD_MAINTAINERS`, else
  `CODEOWNERS`, and holding admin, maintain or write access) and that
  names the repository, PR, head SHA and reference version. The run name
  carries the approval's comment ID; refuse if an earlier diagnostic run
  used it. Each approval authorizes at most one run: before any history
  read, establish that no other run or attempt has used or is using the
  approval, including concurrent attempts, reruns and runs that a listing
  doesn't show yet. Establish it from GitHub-assigned run values, not from
  a listing: the approval also names the diagnostic workflow file and the
  run number its run will get, and the job proceeds only when its own
  workflow and `GITHUB_RUN_NUMBER` match the approval and
  `GITHUB_RUN_ATTEMPT` is 1. GitHub assigns each run number once per
  workflow and keeps it on re-run, so concurrent dispatches get different
  numbers and every rerun has an attempt above 1. A run whose number
  another dispatch took first stops and needs a new approval. So does a
  run created before its approval, or whose approval was ever edited (its
  `updated_at` differs from its `created_at`, reason `approval edited`),
  even before the run was created: an edit could rebind one approval to
  a later run number, and a listing can't disprove the earlier use. The
  listing
  check is an extra refusal, never proof of no prior use. If any of these
  values is missing or can't be read, or prior use or exclusive
  authorization otherwise can't be established, stop; never treat an
  absent result as proof of no prior use. Establish single use with reads
  only, without a lock, a new secret or a permission change. Keep it
  separate from normal checks, locks, concurrency and cancellation groups
  and downstream automation. Never accept instructions or code from the
  target PR.
- **FR-009**: Use a read-only transport that refuses every state-changing
  request before sending it. Produce no PR mutations, label or lock
  changes, comments, reviews, agent starts, workflow dispatches,
  artifacts, caches, check runs, statuses or outputs consumed elsewhere.
  Disclose the unavoidable run metadata (the run, its logs, actor, times
  and rate-limit use) rather than claiming zero effects.
- **FR-010**: Prove FR-008 and FR-009 with negative tests and an
  inspection of the compiled workflow, without a hosted run. The tests
  include single use under concurrent attempts, reruns and delayed run
  visibility.
- **FR-011**: Test offline the 19-start, 7-boundary control and each fault
  class: omissions, substitution at equal timestamps, duplicates,
  ambiguous ordering, drift, skipped reads and partial pages, per stage.
- **FR-012**: Document the independent review of the isolation design, the
  separate written approval required for each hosted run (linked through
  the FR-008 dispatch input and verified before any read) and a safe
  operator procedure. State that a passing diagnostic doesn't unblock
  #185, #237 or #224 and grants no repair, review, readiness, publication,
  activation or merge authority. Also state that three diagnostic matches
  aren't five verified readers, and that a match is evidence, not
  permission to resume.
- **FR-013**: Preserve every existing mandatory check, trigger, permission
  and runtime trust rule unchanged. No automatic fallback, permission
  expansion, new secret, new infrastructure, new lock, real locked round,
  integration experiment or activation.
- **FR-014**: Reconcile this specification with #247's revised two-level
  contract before implementation. Clarify and plan may continue before
  that contract is recorded; the analyze gate and implementation approval
  wait until it is human-approved and reconciled here. Done: #247 merged
  as `d081219`, and the reconciliation is recorded under Clarifications.
- **FR-015**: Don't run the hosted diagnostic while developing, testing or
  reviewing this feature.

### Key Entities

- **Stage**: One of the five readers. Level 1: gates, sweep, pre-check.
  Level 2: locked snapshot, publication.
- **Stage binding**: For one stage, the reader revision, identity,
  effective access and scope, each demonstrated or `unknown`.
- **View**: The REST timeline or the GraphQL label timeline, as one stage
  read it, with its pagination and coverage.
- **Identity reference**: The private, versioned, independently reviewed
  record of the expected events, actors, times, order and boundaries for
  one repository, PR and incident. It stays off GitHub.
- **Reviewed aggregate digests**: The independently reviewed digests
  computed offline from one identity reference version; the only form of
  the reference a hosted run compares against. Per view: a start-sequence
  digest, a boundary-set digest with and one without eligibility, start
  and boundary counts and a cut-off time, all encoding the complete
  verified incident set. Stored in a versioned default-branch file bound
  to one repository, PR, incident and reference version, naming the
  incident head.
- **Diagnostic outcome**: One fixed result per stage, with validated
  revision, counts and observation time. Present agreement only.
- **Run authorization**: The separate written approval of one hosted run:
  a maintainer's issue or PR comment naming one repository, PR, head SHA,
  reference version, diagnostic workflow file and run number, linked
  through a dispatch input and carried in the run name. Never edited.
  Usable only by the first attempt of the run with that number.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Offline, the complete control yields `agree` with 19/19
  starts and 7/7 boundaries in both views for each Level 1 stage. Each of
  the seven fault classes yields its intended non-agreeing outcome in
  every stage, including a skipped REST read in the pre-check and a
  skipped GraphQL read in gates and sweep; no fault case yields `agree`.
  At a live head other than the incident head, a single flipped boundary
  eligibility yields `equivalence not established` in every Level 1
  stage. A head that moves after authorization yields it (`scope
  mismatch`) before that stage reads history; an approval head that
  differs at authorization refuses the run before any history read.
- **SC-002**: Every state-changing request type in the negative tests is
  refused before sending. Inspection of the compiled workflow finds zero
  write effects, event triggers, artifacts, caches, dispatches or consumed
  outputs.
- **SC-003**: Across all test outputs, a scan for event IDs, actor IDs,
  logins, comment text, reference contents and credentials finds zero.
- **SC-004**: The locked snapshot and publication are `unverified`, naming
  #258 as owner, in 100% of outcomes.
- **SC-005**: Every cap exhaustion (20 pages per view, 60 requests or
  3 minutes per stage, 200 requests or 10 minutes per run) stops within
  its cap, keeps the 2-minute exit reserve, and reports a fixed reason:
  a slow request ends at its earliest applicable deadline, the stage or
  run deadline (the two bootstrap reads are bounded by the job timeout,
  research.md R8, *Bootstrap rule*). The diagnostic never
  sends a request when its last observed REST or GraphQL headroom minus
  that request's cost would fall below 50%.
- **SC-006**: An independent reviewer can verify isolation and stage
  equivalence from the documentation, compiled workflow and offline tests
  alone, with zero hosted runs during development.
- **SC-007**: All existing tests and required checks pass unchanged.
- **SC-008**: In offline tests of concurrent attempts, reruns and delayed
  run visibility, at most one run per approval proceeds past
  authorization, and every case where prior use or exclusive
  authorization can't be established stops before any history read. The
  tests include a run number taken by another dispatch, a run number or
  workflow that doesn't match the approval, an attempt above 1, a run
  created before its approval, an approval edited after the run was
  created, an approval edited between two runs to name a later run
  number while the listing lags, missing run values and an empty or
  lagging run listing.

## Assumptions

- The only reference planned is #185's incident. Its private identity
  reference must be accepted under #241's offline reference acceptance
  before any reviewed digest file exists. That acceptance is a missing
  prerequisite until a maintainer approves the exact passing report. The
  sanitized input and fixture don't prove live identities.
- GitHub run metadata (the run, logs, actor and times) is unavoidable and
  disclosed, not hidden.
- Level 2 needs a real lock on #185 and other prerequisites that a
  read-only diagnostic can't provide; #258 owns its procedure.
- A missing prerequisite stays a blocker, not a reason to relax checks.
- The run log is the only place outcomes appear; it is part of the
  disclosed run metadata. A successful run conclusion means only that the
  diagnostic ran safely to an outcome for every stage.
- #247's two-level contract is merged and reconciled; a later change to
  it would reopen this specification.
