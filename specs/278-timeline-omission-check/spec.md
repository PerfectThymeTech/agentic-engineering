# Feature Specification: Ordered omission check for the hosted timeline

**Feature Branch**: `copilot/feature-check-hosted-timeline`

**Issue**: #278

**Created**: 2026-12-23

**Status**: Draft

**Input**: [Issue #278](https://github.com/PerfectThymeTech/agentic-engineering/issues/278).
Determine one fact for [#241 FR-004](https://github.com/PerfectThymeTech/agentic-engineering/blob/b909f9e2f8d1f3ecc604c6dcd490a4ef98cc51cc/specs/241-hosted-lock-history/spec.md):
on pull request #185, are the review starts in the PR timeline an exact,
strictly shorter, ordered subsequence of the review starts in the GraphQL
label history?

## Background

[Hosted SDD gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/51188555169)
stopped on #185 because the two sources disagreed: 12 starts in the PR
timeline, 19 in the GraphQL label history. Counts alone can't tell missing
events from reordered or substituted ones. #254 / #257 compares counts and
digests, so it can't establish an ordered omission either, and the same
disagreement blocks it.

The [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
stays in force. Writing, approving or merging this feature doesn't authorize
a hosted read, change the hold or change how review history is trusted. Those
are separate human decisions.

**Terms**

- **Review start**: an event that adds the triage lock label
  (`sdd:review-triage`) to the pull request.
- **Timeline** and **label history**: the PR REST timeline and the GraphQL
  label history of #185, the only two sources in scope.
- **Ordered omission**: every timeline start matches a label-history start,
  the matches appear in the same order, and the timeline has fewer starts.
- **Trusted actor**: GitHub Actions' bot, recognized by its immutable account
  identity. The triage workflow adds the lock with its own job token.
- **Listed maintainer**: a person the repository names as a maintainer, the
  same list the SDD workflows already use.

## Clarifications

### Session 2026-12-23

Answers by @marvinbuss to presentation P278a ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7988947337)) on specification
`b760098`. None of them approves implementation, amends the #185 hold or
authorizes a hosted read.

- Q1: Which accounts may have added the triage lock for a review start to
  count, and what happens if another account added one? → A: Only GitHub
  Actions' bot, matched by its immutable ID. A start by any other account stops
  the check. (FR-004)
- Q2: Where is the written authorization for the hosted run recorded, and who
  may give it? → A: A new comment on #185 by a listed maintainer who has write
  access or higher. (FR-012)
- Q3: How is it confirmed that the #185 hold was amended for the named run? →
  A: The maintainer confirms it. The authorization must link the amendment
  comment, and the check requires that link. (FR-012)
- Q4: Is this feature complete when the reviewed, offline-proven check is
  merged, with the hosted run still outstanding? → A: Yes. The hosted run is a
  later maintainer action, recorded as outstanding in the ledger and
  documentation. (FR-017)
- Q5: Who does the independent review of identity binding, isolation, budgets
  and sanitized output? → A: The repository's usual review agents and the
  maintainer who merges, using a checklist for the four topics. (FR-018)

### Design revision 2 (review decisions, 2026-12-23)

Decisions by @marvinbuss in review threads on PR #282 at `9ddab06` and
`3d2b417`, handed to this design revision by
[comment 7994684225](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994684225).
They reopen clarify and every later gate. None of them approves
implementation, changes a workflow, authorizes a hosted read or dispatch,
or amends the #185 hold.

- E5032479844 and E5032646269 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5032804408)):
  head stability is *sampled*, not continuous. Two complete, matching
  observations per source; every sampled head equals the authorized head;
  any observed change or incomplete evidence stops the check; the
  documentation states that a change and return between samples can go
  undetected. Source restrictions and budgets stay. (FR-007)
- E5032693342 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5033021102)):
  a repeated nonempty REST page stops with `repeated_page` even when its
  events have no usable IDs. Valid unrelated records aren't rejected only
  because they lack IDs. (FR-008)
- E5032693346 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5033021100)):
  reserve checks before each request and after each response, for both
  APIs. A request that would spend the known 50% reserve isn't sent, and any
  response below the reserve stops the check, the last one included. (FR-009)
- E5032810579 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5033021150)):
  a trusted entry point covers both the workflow definition and the script,
  bound to reviewed default-branch code before the job token is used. A
  checkout pin alone isn't enough. If that can't be established within the
  read-only permissions and constraints, the feature is blocked. (FR-010;
  Q13 below: it can't, so the hosted run is blocked)

Answers by @marvinbuss to presentation P278d
([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693))
on revision `e6a4d41`. Neither approves implementation, changes a workflow,
authorizes a hosted read or dispatch, or amends the #185 hold.

- Q12: Where should the check take REST samples of #185's head, given that a
  change and return between two samples can't be detected in any option? →
  A: Around every read: before the first read and after each of the four
  reads, five REST samples (21 of 40 history requests at the earlier sizes).
  (FR-007)
- Q13: Since GitHub can't stop code from another ref from running with a
  read-only job token, should a result count only when GitHub's run record
  proves it ran the reviewed default-branch code, or should the feature be
  blocked? → B: Block the feature: no further workflow change or dispatch;
  the ledger records the blocker. The offline work of design revision 2
  continues under a fresh approval. (FR-010, FR-016, FR-017)

### Design revision 3 (review decisions, 2026-12-23)

Decisions by @marvinbuss in review threads on PR #282 at `2eb42ce`, handed
to this design revision by
[comment 8004208546](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8004208546)
(scope: [triage round 11](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8004066536)).
They reopen clarify and every later gate. None of them approves
implementation, changes a workflow, authorizes a hosted read or dispatch,
lifts the FR-010 block or amends the #185 hold.

- E5036215223 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776633)):
  non-increasing times stop the check with `ambiguous_order`, including
  `C A` with the original times of A and C. Only complete, validated
  sequences are classified; ordering validation isn't weakened. (US1
  acceptance 5, FR-002)
- E5036215242 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776686)):
  the Q13 attribution above names option B, as in the
  [reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693).
  Only the option letter changed; the decision and the FR-010 block are
  unchanged.
- E5036215233 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776685)):
  available REST and GraphQL rate information on an error response is
  checked before the response becomes a generic source failure. A failure
  without usable rate information still stops with `source_unavailable`.
  (FR-009, US2 acceptance 7)
- E5036215255 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776643)):
  each nonempty page is checked for repeated content before the next REST
  link or GraphQL cursor is followed. A repeat stops immediately with
  `repeated_page`, and no later page is requested, including for pages
  without event IDs. (FR-008, US2 acceptance 6)

The last two are one offline repair, implemented only after a fresh
implementation approval.

### Design revision 4 (implement question, 2026-12-23)

Answer by @marvinbuss to presentation P278i
([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8006715801))
at `8dea5c5`, raised while validating design revision 3 (T024). It reopens
clarify and every later gate. It doesn't approve implementation, change a
workflow, authorize a hosted read or dispatch, use a hosted result, lift the
FR-010 block or amend the #185 hold.

- Q19: Which reported allowance must a failed response have checked against
  the reserve before it stops with `source_unavailable`? → B: Any usable
  reported allowance. Every allowance a response reports, in its headers or
  in its body, is checked against the reserve, whatever the response's
  status, for both APIs and the baseline read, including a GraphQL response
  with errors and a response whose body is unreadable or too large. Any
  report below 50% stops with `rate_reserve` and no further request. A
  failure without any usable reported allowance still stops with
  `source_unavailable`. (FR-009, US2 acceptance 7, SC-003)

### Design revision 6 (analyze question, 2026-12-23)

Answer by @marvinbuss to presentation P278l
([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009298972))
at `461f887`, raised by analyze pass 8 (finding I1) after design revision 5
(P278k Q21: A, [reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009013042)).
It reopens clarify and every later gate. It doesn't approve implementation,
change a workflow, authorize a hosted read or dispatch, use a hosted result,
lift the FR-010 block or amend the #185 hold.

- Q22: How should a failed GraphQL response stop when it reports a usable
  cost above the declared charge but no usable allowance? → A: With
  `rate_reserve`. A GraphQL response that reports a usable (whole-number)
  cost above the request's declared charge stops with `rate_reserve` and no
  further request, whatever its status, with or without errors, and even
  when it reports no usable allowance. A failure that reports neither a
  usable allowance nor a usable cost above the charge stops with
  `source_unavailable`. A missing or unusable cost keeps its specified
  behavior. (FR-009, US2 acceptance 7, edge cases, SC-003)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Prove the comparison offline (Priority: P1)

A maintainer runs the comparison on prepared example histories and sees that
it separates an ordered omission from agreement, reordering and substitution,
and that it stops when the evidence is incomplete.

**Why this priority**: A hosted result is worth nothing unless the comparison
is known to be right. This story needs no hosted read and no authorization.

**Independent Test**: Run the prepared examples without network access or
credentials and compare each outcome with the expected one.

**Acceptance Scenarios**:

1. **Given** timeline `A C` and label history `A B C`, **When** they are
   compared, **Then** the result is an ordered omission: 2 of 3 starts, with
   an internal omission.
2. **Given** `A B` and `A B C`, **When** they are compared, **Then** the
   result is an ordered omission at the end.
3. **Given** `A C` and `A B C D`, **When** they are compared, **Then** the
   result is an ordered omission, both internal and at the end.
4. **Given** `A B C` in both sources, **When** they are compared, **Then** the
   result is agreement.
5. **Given** `A D` against `A B C`, or `C A` in which C has another time that
   comes before A's, **When** they are compared, **Then** the result is not
   an ordered omission. **Given** `C A` with the original times of A and C,
   **When** it is compared, **Then** its times go backwards, so the check
   stops with `ambiguous_order` and gives no classification.
6. **Given** an event that has the same identity in both sources but a
   different actor, **When** they are compared, **Then** the result is never
   an ordered omission or agreement.
7. **Given** starts whose order can't be established, a read that didn't
   reach proven completion, or inputs that differ between passes, **When** the
   comparison runs, **Then** it stops with the matching fixed reason and gives
   no classification.

---

### User Story 2 - Get one authorized hosted answer (Priority: P2)

After the check is reviewed and merged, and a maintainer has amended the hold
and authorized one named run, that maintainer starts the check by hand. It
reads both sources twice and reports a classification or a fixed stop reason.

**Why this priority**: This is the fact the maintainer needs, but it depends on
User Story 1 and on separate human decisions. The hosted run is blocked
(FR-010, Q13), so this story is proven offline only until a separate human
decision lifts the block.

**Independent Test**: Offline, simulate a full run with recorded-style
responses, including valid and invalid authorizations and exhausted limits.
The hosted run itself is not part of the test.

**Acceptance Scenarios**:

1. **Given** a valid authorization and two identical, complete passes at one
   head, **When** the run finishes, **Then** it reports only the
   classification, the two counts and, for an ordered omission, its position.
2. **Given** an authorization that is missing, edited, written by someone who
   isn't a listed maintainer with write access, bound to another run or
   missing the hold-amendment link, **When** the run starts, **Then** it stops
   before any history is read.
3. **Given** any head sample during the run differs from the authorized head,
   or a sample is missing or unreadable, **When** it is observed, **Then** the
   run stops without a classification.
4. **Given** a page, request, time or reserve limit is reached before both
   passes are complete, **When** the next request would be made, **Then** the
   run stops and the limit isn't raised. A request whose charge would take an
   API below its 50% reserve is never sent.
5. **Given** a second attempt of the same run, **When** it starts, **Then** it
   stops before any history is read.
6. **Given** a read in which a nonempty page repeats an earlier page of the
   same read, even if its events have no usable IDs and both passes see the
   same repetition, **When** that page is received, **Then** the run stops
   with `repeated_page` and no classification, and no later page is
   requested.
7. **Given** any response that reports a usable allowance below the reserve,
   in its headers or its body, whatever its status, the last response, the
   baseline read, an error response, a GraphQL response with errors and a
   response whose body is unreadable or too large included, or any GraphQL
   response that reports a usable cost above the request's declared charge,
   whatever its status, with or without errors and even without a usable
   allowance, **When** it is received, **Then** the run stops with
   `rate_reserve`, without a classification and without another request.
8. **Given** that no trusted entry point can be established within FR-011,
   **When** a maintainer reads the documentation or the ledger, **Then** both
   say that the hosted run is blocked, that the workflow must not be
   dispatched, and that no run's result counts. (FR-010, Q13)

---

### User Story 3 - Know what the answer does not decide (Priority: P3)

A maintainer who reads the result can see what still needs human judgment
before anyone considers changing the history policy.

**Why this priority**: The main risk after a correct answer is reading too much
into it.

**Independent Test**: Give a reviewer the documentation and one example of each
outcome. They can say what each outcome leaves undecided.

**Acceptance Scenarios**:

1. **Given** any outcome, **When** the run ends, **Then** no gate, label, lock,
   pull request, hold or policy has changed.
2. **Given** an ordered omission, **When** a maintainer reads the
   documentation, **Then** it says that reproducibility and ruling out the
   corrections allowed by #241 still need human review.

### Edge Cases

- The omission is at the beginning: a later start is retained, so it counts as
  internal.
- A source has no review starts: this is missing evidence, so the check stops.
- Two starts share the same second: if their order can't be established from
  the evidence, the check stops.
- An event appears twice, or a page repeats: the check stops. A nonempty page
  that repeats an earlier page of the same read stops the check even when
  none of its events has a usable ID.
- The head changes and changes back between two samples: the check can't see
  it. Head stability is sampled, not continuous (FR-007), and the
  documentation says so.
- Another job uses the same API allowance during the run: the next response
  shows it, and the check stops if the allowance is below the reserve.
- A request fails, but its response reports an allowance below the reserve:
  the check stops with `rate_reserve`, not `source_unavailable`. This holds
  wherever the response reports it (headers or body), whatever the status,
  and even when the body is unreadable or too large.
- One response reports two allowances for the same API, and only one is
  below the reserve: the check stops with `rate_reserve`.
- A GraphQL request fails, and its response reports a usable cost above the
  declared charge but no usable allowance: the check stops with
  `rate_reserve`, not `source_unavailable`. A failure that reports neither a
  usable allowance nor a usable cost above the charge stops with
  `source_unavailable`.
- An event has no identity, actor, action, label or time: the check stops.
- The actor's login matches but the immutable identity doesn't: they are
  different actors, so the check stops.
- Someone added the lock label by hand on #185: the start isn't by the trusted
  actor, so the check stops.
- A source reports more pages than it returns, or can't show that its last page
  was reached: the read is incomplete, so the check stops.
- The timeline has a start that the label history lacks: not an ordered
  omission.
- Both sources agree when the run happens: the result is agreement. It doesn't
  explain or cancel the earlier disagreement.
- Unrelated label or timeline events: they don't take part in the comparison,
  but they count towards page and request limits.

## Requirements *(mandatory)*

### Functional Requirements

**Comparison**

- **FR-001**: The check MUST compare review starts one for one by repository,
  pull request, immutable event identity, immutable actor identity, action,
  label, UTC time and order. It MUST NOT infer identity from a login, a count
  or a time alone.
- **FR-002**: The check MUST report exactly one classification for complete,
  unambiguous evidence. Only complete sequences that pass validation are
  classified; a sequence whose times don't strictly increase, such as `C A`
  with the original times, stops with `ambiguous_order` instead:
  - *ordered omission*: as defined under Terms;
  - *agreement*: both sources have the same starts in the same order;
  - *not an ordered omission*: anything else, including reordering,
    substitution, an extra timeline start or a mismatch in any compared
    property.
- **FR-003**: For an ordered omission, the check MUST state whether starts are
  missing internally, at the end or both. An omission is at the end when no
  retained start follows it. Otherwise it is internal.
- **FR-004**: Every review start in either source MUST be by the trusted actor,
  matched by immutable identity. A start by any other account, or one whose
  actor can't be identified, MUST stop the check. Such starts are never left
  out to reach a classification.
- **FR-005**: The comparison MUST be demonstrated offline, without network
  access or credentials, before any hosted run. The examples MUST cover the
  scenarios of User Story 1, including a missing suffix, ambiguous order,
  differing actors, incomplete paging and changing inputs.

**Hosted run**

- **FR-006**: The check MUST read only the timeline and the label history of
  #185. It MUST NOT use a third source, combine histories, vote or fall back
  from one source to the other.
- **FR-007**: The check MUST read each source twice, each time to proven
  completion, and both passes MUST give identical observations for each
  source. Head stability is **sampled**, not continuous: the check MUST
  sample #185's head over REST before the first read and after each of the
  four reads (head₀ to head₄, Q12), and every sample MUST equal the head
  named in the authorization. Any sample that differs, is
  missing or can't be read MUST stop the check. GraphQL pages that report the
  head count as samples too. The documentation MUST state that a head change
  and return between two samples can go undetected, and that a REST timeline
  page carries no revision of its own.
- **FR-008**: The check MUST stop on missing or ambiguous evidence, an
  unavailable source, an incomplete or repeated page, changed inputs, a
  mismatched authorization or an exhausted limit. A repeated page is detected
  by the page content itself, not only by event IDs: a nonempty page whose
  content equals an earlier page of the same read stops the check, whether or
  not its events have usable IDs. Each nonempty page MUST be checked as soon
  as it is received, before the next REST link or GraphQL cursor is
  followed, so a repeat stops the read immediately and no later page is
  requested. Unrelated events without IDs are not
  rejected for that reason alone. A stop MUST NOT include a classification or
  partial counts, and nothing retries automatically.
- **FR-009**: The check MUST enforce all of these limits. The first one reached
  stops the run, and no limit may be raised during a run:

  | Limit | Value |
  | --- | --- |
  | Pages per read | 10 |
  | History requests, including head checks | 40 |
  | Requests in total | 60 |
  | Time for reading history | 3 minutes |
  | Time for the whole job | 5 minutes |
  | Remaining allowance kept for each API | 50% |
  | Attempts | First only |

  The reserve is checked twice for each request to either API. Before
  sending, the request is refused unless the last known remaining allowance
  minus the request's charge still keeps 50% of the limit; an unknown
  allowance or charge counts as not keeping it. After the response, any
  reported allowance below 50% of the limit stops the check, the last
  response included. Every usable allowance a response reports is
  checked: in its headers or its body, whatever its status, for both APIs
  and for the baseline read, including a GraphQL response with errors and a
  response whose body is unreadable or too large. An allowance is usable
  when both its remaining amount and its limit are whole numbers and the
  remaining amount is between zero and the limit, which is at least one.
  Allowances are checked before a failed response is treated as a source
  failure, and any one below 50% stops the check with `rate_reserve` and no
  further request. When one response reports more than one allowance for an
  API, every one is checked, and the most cautious becomes the last known
  allowance. A GraphQL response that reports a usable cost above the
  request's declared charge also stops with `rate_reserve` and no further
  request, whatever its status, with or without errors, and even when it
  reports no usable allowance; a cost is usable when it is a whole number.
  A failure without any usable reported allowance and without a usable
  cost above the charge stops with `source_unavailable`.

- **FR-010**: The check MUST start only by hand and run only reviewed code from
  the default branch. It MUST NOT run code or accept instructions from a pull
  request. The trusted entry point MUST cover both the workflow definition and
  the script, bound to reviewed default-branch code before the job token is
  used; a checkout pin alone isn't enough. This can't be established within
  FR-011 ([research R9](research.md#r9-trusted-entry-point)), so the hosted
  run is **blocked** (Q13): the workflow MUST NOT be changed further or
  dispatched, no run's result counts, and the ledger MUST record the
  blocker. Lifting the block needs a separate human decision outside this
  feature's constraints.
- **FR-011**: The check MUST use only the job's own token, with at most read
  access to actions, contents, issues and pull requests. It MUST NOT need a
  personal token, a new credential or new infrastructure.
- **FR-012**: Before reading any history, the check MUST verify a written
  authorization that is all of the following, and stop otherwise:
  - a comment on #185, created before the run and never edited;
  - written by a listed maintainer who has write access or higher;
  - naming the repository, the pull request, its head, the workflow, the
    reviewed revision and the run number, all matching the run;
  - linking the comment on #185 that amends the hold for this run.

  The check requires the link but doesn't judge the amendment's wording. The
  maintainer who writes the authorization confirms the amendment. Because it
  names one run number and only the first attempt may run, an authorization
  can be used once.

**Output and effect**

- **FR-013**: The output MUST contain only a classification, the two counts and
  the omission position, or one stop reason from a fixed list. It MUST NOT
  contain raw history, event or actor identifiers, logins or tokens, including
  in error messages.
- **FR-014**: No outcome may change a gate, update a pull request, take a triage
  lock, establish equivalence for the five stages of #241, authorize another
  read or release a hold.
- **FR-015**: The check MUST stay separate from #257 and from the live gate
  path. Existing readers and their selection and trust rules MUST behave as
  before.
- **FR-016**: The documentation MUST say how to authorize and start the single
  run, what each outcome means and what remains for human review. That includes
  whether the omission is reproducible and whether the corrections allowed by
  #241 have been ruled out. It MUST state first that the hosted run is
  blocked (FR-010): the workflow must not be dispatched, and no run's result
  counts until a separate human decision lifts the block.

**Delivery**

- **FR-017**: The feature is complete when the reviewed check, proven offline,
  is merged. The hosted run is a later maintainer action, and it is blocked
  by FR-010. The ledger and the documentation MUST record it as outstanding
  and blocked, together with the blocker, the hold amendment and the
  authorization it needs.
- **FR-018**: Before merge, the repository's usual review agents and the
  maintainer who merges MUST review identity binding, isolation, budgets and
  sanitized output, using a checklist with one section per topic. The author
  of the check doesn't review it.

### Key Entities

- **Review start**: one lock-label addition, with repository, pull request,
  event identity, actor identity, action, label, UTC time and position.
- **Observation**: the ordered review starts from one complete read of one
  source at one head.
- **Authorization**: a listed maintainer's unedited comment on #185 that names
  one run and links the hold amendment.
- **Outcome**: a classification with counts and position, or a stop reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the offline examples give the expected outcome, and at
  least one example covers each classification and each stop reason.
- **SC-002**: No example with incomplete, ambiguous or changing evidence gives
  a classification, including a repeated page without event IDs and a head
  sample that differs from the authorized head. After a repeated page the
  fake transport records no later page request, for both APIs.
- **SC-003**: Every simulated run stays within all limits in FR-009. Every run
  without a valid authorization makes zero history requests. At each API's
  reserve boundary the fake transport records that the refused request was
  never sent, including after an error response that reports an allowance
  below the reserve. Every response path that can report a usable allowance
  (headers or body, any status, the baseline read, an unreadable or too
  large body) has an example below the reserve that stops with
  `rate_reserve`. A GraphQL response that reports a usable cost above the
  declared charge stops with `rate_reserve` after that one request, with
  errors, with a non-200 status and without a usable allowance included;
  a failure that reports neither a usable allowance nor a usable cost above
  the charge stops with `source_unavailable`.
- **SC-004**: Across all simulated outcomes and failures, the output contains
  zero identifiers, logins, tokens or raw history entries.
- **SC-005**: Comparing the repository and #185 before and after a simulated run
  shows zero changes, and the existing history checks still pass unchanged.
- **SC-006**: A reviewer can state, from the documentation alone, what each
  outcome proves and what it leaves to human review.
- **SC-007**: Every simulated authorization that breaks one rule of FR-012 (wrong
  place, author, access, edit, binding or missing amendment link) stops the run
  before any history request.

## Out of Scope

- The hosted run itself, the hold amendment and the run authorization.
- A third source, combined histories, voting or fallback.
- Changes to history selection, trust policy, gates or triage.
- Verification of the locked stages (#258) and execution of #250 or #257.
- Finding GitHub's cause, or assuming a fixed cutoff.
- Replacing the separate requirements of #241 or #258.
- Establishing a trusted entry point outside FR-011, such as a new
  credential, a settings change or new infrastructure, or lifting the FR-010
  block.

## Assumptions

- The issue says "Backlog only". A maintainer has since assigned it, which
  allows this specification work. Implementation still needs the approval in
  the gate ledger, and the hosted run needs the hold amendment and its own
  authorization.
- The earlier run needed 7 timeline pages and 1 label-history page. Two passes
  at that size need 16 history pages plus 5 REST head samples, 21 of the 40
  history requests, which fits the limits. Because 4 reads of 10 pages would use all 40 history requests, the
  request limit can stop a run before the page limit does.
- Two matching passes show that the evidence was stable at the sampled
  points during one run. They don't show that it was stable between samples,
  and they don't show that the omission is reproducible.
- The result appears only in the run's own output. No file is published.
- A run that reports a classification ends as successful, whichever
  classification it is. A run that stops ends as failed. Neither status feeds a
  gate.
- Single use covers every outcome: a run that stops has used its authorization,
  and another run needs a new one. A new run always has a new run number, so an
  old authorization can't match it.
- Reading the authorization and the maintainer's access counts towards the
  total request limit, not the history request limit.
- Decisions made for #257 are context here, not answers for this feature.
