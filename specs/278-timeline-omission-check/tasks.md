---
description: "Tasks for the ordered omission check"
---

# Tasks: Ordered omission check for the hosted timeline

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Required (constitution III, FR-005, SC-001–SC-007). Each task writes
its tests first, in the same commit as the code.

**Check** (all tasks unless stated otherwise): the CI step *Unit tests* in
`.github/workflows/ci.yml` (Harness checks), limited to the new file:
`python3 -m unittest discover -s tooling/tests -p 'test_timeline_omission.py' -v`
passes, including the tests the task adds. No task makes a network request or
a hosted read of #185.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Foundational (blocks every story)

- [X] T001 Create `tooling/ci/timeline_omission.py` with the target constants
  (repository, PR 185, lock label `sdd:review-triage`, workflow path), the
  fixed vocabulary and the stop reasons from `contracts/output.md`, an
  `Outcome` type (data-model.md Outcome), a `render(outcome)` that returns
  exactly one line, and a `main()` that turns any exception into
  `stopped=internal_error` without a traceback. Add
  `tooling/tests/test_timeline_omission.py` with tests for every line format,
  every stop reason and the exception path, and check that a hostile value
  placed in an exception message never appears in the output (SC-004).

## Phase 2: User Story 1 - Prove the comparison offline (Priority: P1) 🎯 MVP

**Goal**: A pure comparison that separates ordered omission, agreement and
everything else, and stops on incomplete or ambiguous evidence.
**Independent test**: the US1 tests in `tooling/tests/test_timeline_omission.py`
run without network access or credentials.

- [X] T002 [US1] In `tooling/ci/timeline_omission.py`, add the normalizers
  from REST timeline events and GraphQL `LabeledEvent` nodes to
  `ReviewStart`. They follow data-model.md ReviewStart.repository,
  ReviewStart.pull request, ReviewStart.event identity,
  ReviewStart.actor account ID, ReviewStart.actor type, ReviewStart.action,
  ReviewStart.label and ReviewStart.UTC time. Other events are skipped, and a
  start with a missing or malformed field stops with `invalid_event`. Add the
  trusted-actor constants (research R4) and tests that pin them. Write tests
  first in `tooling/tests/test_timeline_omission.py`, covering each field
  missing, of the wrong type or holding hostile text.
- [X] T003 [US1] In `tooling/ci/timeline_omission.py`, add observation
  validation (data-model.md Observation) for `no_starts`, `repeated_page` (a
  repeated event identity), `untrusted_actor` (another account ID, a type
  other than Bot, a matching login with another ID, or a missing actor) and
  `ambiguous_order`
  (a same-second tie or times going backwards, research R3). Write tests
  first in `tooling/tests/test_timeline_omission.py`.
- [X] T004 [US1] In `tooling/ci/timeline_omission.py`, add
  `classify(timeline, history)` (FR-002, FR-003, plan *Design*) and
  `same_passes(first, second)` (`passes_differ`). Write tests first in
  `tooling/tests/test_timeline_omission.py` for every row of User Story 1 and
  of the quickstart table: `A C`, `A B` and `A C` against `A B C D`; agreement;
  `C A` and `A D`; an extra timeline start; a property that differs for the
  same event ID; the same event with another actor (stops); an omission at the
  beginning counted as internal; and passes that differ by one field or by
  order.
- [X] T005 [US1] In `tooling/ci/timeline_omission.py`, add pure
  completion checks over page sequences (research R2): REST `Link`
  `rel="last"` against pages read, a final page with `rel="next"`, an empty
  page before the end and more than 10 pages (`page_limit`); GraphQL
  `hasNextPage`, `totalCount` mismatch or change, a repeated cursor and a
  repeated node. Each maps to `incomplete_read`, `repeated_page` or
  `page_limit`. Write tests first in `tooling/tests/test_timeline_omission.py`.

## Phase 3: User Story 2 - Get one authorized hosted answer (Priority: P2)

**Goal**: A bounded, read-only reader that verifies the authorization, reads
both sources twice at one head and reports through the vocabulary.
**Independent test**: simulated runs through a fake transport in
`tooling/tests/test_timeline_omission.py`. No hosted run.

- [X] T006 [US2] In `tooling/ci/timeline_omission.py`, add `Budget`
  (data-model.md Budget, research R5). Before every request it enforces pages
  per read (10), history requests (40), total requests (60), the 3-minute
  history deadline, the 5-minute job deadline and a 50% reserve for each API.
  It refuses with `page_limit`, `request_limit`, `time_limit` or `rate_reserve`
  and never raises a limit. Write tests first, with an injected clock and
  recorded rate headers, that reach each limit exactly once with no request
  beyond it (SC-003).
- [X] T007 [US2] In `tooling/ci/timeline_omission.py`, add a `Transport`
  interface, a `urllib` implementation (research R1), and the REST timeline,
  GraphQL label-history and head-check readers. The GraphQL query includes
  `totalCount`, `pageInfo`, `headRefOid`, `rateLimit` and
  `actor { __typename ... on Bot { databaseId } }`. Every request goes
  through `Budget`, and HTTP or JSON failures map to `source_unavailable`.
  Write tests first with a fake transport. They cover recorded-style pages,
  failures, a head that changes on a GraphQL page (`head_changed`), and a
  check that only GET and the GraphQL query endpoint are used, with no
  mutation (SC-005).
- [X] T008 [US2] In `tooling/ci/timeline_omission.py`, add authorization
  parsing and verification following `contracts/authorization.md` (data-model.md
  Authorization) and research R6–R7. It reuses `notify.maintainers()` and binds
  the author by account ID. Check 8 is the one authorization head read, which
  counts toward the total limit only. Write tests first for a valid
  authorization, for each broken rule (SC-007), including a declared head that
  differs from the live head, and for hostile comment text. Every failure
  stops before any history request.
- [X] T009 [US2] In `tooling/ci/timeline_omission.py`, add `run(env, transport,
  clock)` and the CLI. The run checks the default branch and attempt 1, then
  the target repository, then the authorization, then head₀, pass 1, head₁,
  pass 2 and head₂. head₀ must equal the authorized head (`head_changed`).
  Then come `same_passes` and `classify`. Exit 0 when classified, 1 when
  stopped. Write tests first for each User Story 2 scenario (1–5), including
  the earlier sizes (7 REST pages and 1 GraphQL page) within the limits, and
  for the `not_default_branch` and `wrong_repository` stops.
- [X] T010 [US2] Add `.github/workflows/timeline-omission-check.yml` per
  `contracts/workflow.md`. Pin checkout to the SHA and `# v7.0.1` comment
  already used in `.github/workflows/sdd-conflicts.yml`. In
  `tooling/tests/test_timeline_omission.py`, add text tests that require
  exactly the `workflow_dispatch` trigger, exactly the four read permissions,
  the default-branch and first-attempt condition, `timeout-minutes: 5`,
  `persist-credentials: false`, and an input passed only through `env`.
  Check: the test command above. Also `python3 tooling/ci/check_action_pins.py`
  (Harness checks, *Check that actions are pinned to commit SHAs*) passes, and
  CI's *Lint workflows* (actionlint) passes on the pull request.

## Phase 4: User Story 3 - Know what the answer does not decide (Priority: P3)

**Goal**: Documentation that says how to authorize and start the single run,
what each outcome means, and what remains for human review.
**Independent test**: a reviewer reads `docs/timeline-omission-check.md` and
can say what each outcome leaves undecided (SC-006).

- [X] T011 [US3] Write `docs/timeline-omission-check.md` (FR-016, FR-017):
  - the hold amendment and the authorization block from
    `contracts/authorization.md`, including how to predict the run number;
  - how to dispatch the run;
  - every output line and stop reason from `contracts/output.md`;
  - that no outcome changes a gate, lock, pull request, hold or policy
    (FR-014);
  - that reproducibility and ruling out the corrections allowed by #241 remain
    for human review;
  - that the hosted run is outstanding.

  Add a test in `tooling/tests/test_timeline_omission.py` that every stop
  reason in the module appears in the page.
- [X] T012 [US3] Record the outstanding hosted run in the ledger with
  `gates.py log --feature-dir specs/278-timeline-omission-check "hosted run outstanding: needs a #185 hold amendment and a single-use authorization (FR-017)"`.
  Check: `gates.py status --feature-dir specs/278-timeline-omission-check`
  shows the entry in History.

## Phase 5: Polish

- [X] T013 Confirm that no existing reader changed (FR-015) and run the
  whole suite. Check: `git diff --stat origin/main -- tooling/ci/triage_sweep.py .github/workflows/sdd-gates.yml .github/workflows/sdd-review-triage.md`
  is empty, and `python3 -m unittest discover -s tooling/tests -v` (Harness
  checks, *Unit tests*) passes. Record the result in the pull request.
- [X] T014 Before the pull request is marked ready for review, link
  `specs/278-timeline-omission-check/contracts/review-checklist.md` from the
  pull request description for the FR-018 review. Check: the pull request
  description contains the link, and it opens the checklist.

## Phase 6: User Story 2 - Design revision 2 for the hosted reader (Priority: P2)

**Goal**: Apply three of the four maintainer decisions from review (spec
*Design revision 2*) to the reader: sampled head stability, repeated page
content, and reserve checks before and after every request.
**Independent test**: the new tests in `tooling/tests/test_timeline_omission.py`
run offline with the fake transport. No hosted run, dispatch or live read.

- [X] T015 [US2] In `tooling/ci/timeline_omission.py`, detect repeated page
  content within each read (FR-008, plan *Repeated pages*): hash each nonempty
  page's canonical content and stop with `repeated_page` on a digest seen
  earlier in the same read; start a new set for each read. Write tests first
  in `tooling/tests/test_timeline_omission.py`: a repeated nonempty REST page
  whose events have no IDs stops with `repeated_page` and no classification
  even when both passes see the same repetition; distinct pages with valid
  unrelated ID-less events still classify; a repeated GraphQL page stops.
- [X] T016 [US2] In `tooling/ci/timeline_omission.py`, check the reserve
  before and after every request for both APIs (FR-009, plan *Budget*,
  research R5): one `GET /rate_limit` for the baselines, refusal unless
  `remaining − charge ≥ ⌈limit × 50%⌉`, refusal with an unknown allowance, a
  stop on any response below 50% (the last included) and on a GraphQL cost
  above the declared charge. Write tests first in
  `tooling/tests/test_timeline_omission.py`: for REST and for GraphQL, a
  request at the boundary is refused and the fake transport records that it
  was never sent; a last response below the reserve stops; the baseline read
  counts toward the total limit only, and a run without a valid
  authorization still makes zero history requests (SC-003).
- [X] T017 [US2] In `tooling/ci/timeline_omission.py`, sample #185's head
  over REST before the first read and after each of the four reads (head₀ to
  head₄, plan *Reads*, Q12) and compare every sample, GraphQL `headRefOid`
  included, with the head named in the authorization (FR-007). Write tests
  first in `tooling/tests/test_timeline_omission.py`: a differing sample at
  each of head₀ to head₄ stops with `head_changed`; a failed sample stops with
  `source_unavailable`; a test pins the order head₀, REST pages, head₁,
  GraphQL pages, head₂, REST pages, head₃, GraphQL pages, head₄; and the
  earlier sizes (7 REST pages, 1 GraphQL page) use 21 history requests,
  within the limits.
## Phase 7: User Story 3 - Design revision 2 for the documentation (Priority: P3)

**Goal**: Record the FR-010 blocker that replaces the trusted entry point
(Q13): the hosted run is blocked, the workflow isn't changed or dispatched,
and no run's result counts until a separate human decision lifts the block.
Document the revised reader guarantees.
**Independent test**: a reviewer reads `docs/timeline-omission-check.md` and
finds the blocker before any authorization step. No hosted run, dispatch or
live read.

- [X] T018 [US3] Record the FR-010 blocker (Q13, `contracts/workflow.md`
  *Trusted entry point*) in `docs/timeline-omission-check.md`: before the
  steps to authorize and start the run, state that the hosted run is blocked,
  that the workflow must not be dispatched, and that no run's result counts
  until a separate human decision lifts the block (FR-016, FR-017). Write the
  test first in `tooling/tests/test_timeline_omission.py`: the page states
  the blocker before the authorization steps. Don't change the workflow.
  Check: the test command above; `git diff e6a4d41 -- .github/workflows/timeline-omission-check.yml`
  is empty; and the History in `specs/278-timeline-omission-check/gates.md`
  has the `blocked: hosted run` entry.
- [X] T019 [US3] Update `docs/timeline-omission-check.md` (FR-016): head
  stability is sampled at head₀ to head₄ and a change and return between
  samples can go undetected (FR-007); repeated page content (FR-008); and the
  reserve checks before and after each request (FR-009). Keep T018's blocker
  statement and the test that every stop reason appears in the page.
## Phase 8: Polish

- [X] T020 Rerun T013's checks on the revised code, and keep the FR-018
  checklist link in the pull request description, pointing at the revised
  `contracts/review-checklist.md`. Check: T013's commands pass, and the link
  opens the revised checklist.

## Phase 9: User Story 1 - Design revision 3 for the ordering acceptance (Priority: P1)

**Goal**: Align the validated-path test with US1 acceptance 5 and FR-002 as
revised by design revision 3 (decision on E5036215223): only complete,
validated sequences are classified, and `C A` with the original times stops
with `ambiguous_order`. Ordering validation isn't weakened.
**Independent test**: the US1 tests in `tooling/tests/test_timeline_omission.py`
reach the classification only through `compare`. No hosted run, dispatch or
live read.

- [X] T021 [US1] In `tooling/tests/test_timeline_omission.py`, revise
  `test_reordering_is_not_an_omission` so its assertions go through
  `compare` only: `C A` with the original times stops with `ambiguous_order`;
  `A D` against `A B C`, and `C A` in which C's time comes before A's, give
  *not an ordered omission*. Remove the direct `classify` call on the
  unvalidated `C A` input. Keep every ordering check in
  `tooling/ci/timeline_omission.py` unchanged, and confirm that
  `docs/timeline-omission-check.md` still says `C A` stops with
  `ambiguous_order`. Check: `python3 -m unittest tooling.tests.test_timeline_omission`
  passes.

## Phase 10: User Story 2 - Design revision 3 offline repair of the reader (Priority: P2)

**Goal**: One offline repair of the reader for the decisions on E5036215255
(FR-008) and E5036215233 (FR-009): a repeated page stops before the next page
is requested, and rate information on error responses is checked before a
generic source failure. The workflow isn't changed or dispatched (FR-010).
**Independent test**: simulated runs through the fake transport in
`tooling/tests/test_timeline_omission.py`. No hosted run, dispatch or live
read.

- [X] T022 [US2] In `tooling/ci/timeline_omission.py`, check each nonempty
  page for repeated content against the earlier pages of the same read as
  soon as it is received, before `read_timeline` follows the next REST
  `rel="next"` link and before `read_history` requests the next GraphQL
  cursor (FR-008, plan *Repeated pages*). Keep the existing link, cursor and
  event ID checks. Write tests first in
  `tooling/tests/test_timeline_omission.py`: for REST and for GraphQL, a
  repeated page that links a further page stops with `repeated_page`, and the
  fake transport records that no later page was requested, including for
  pages without event IDs; valid pages with unrelated ID-less events still
  pass. Update the existing test that expected requests after a repeat, and
  the repeated-page sentence in `docs/timeline-omission-check.md`.
- [X] T023 [US2] In `tooling/ci/timeline_omission.py`, keep the headers of an
  HTTP error in the transport, and check the REST rate headers of a non-200
  response and the GraphQL `rateLimit` returned with `errors` against the
  reserve before reporting a source failure (FR-009, plan *Budget*). Below
  50% stops with `rate_reserve` and no further request; a failure without
  usable rate information stops with `source_unavailable`. Write tests first
  in `tooling/tests/test_timeline_omission.py`: for REST and for GraphQL, an
  error response below the reserve stops with `rate_reserve` and the fake
  transport records no later request; an error response without usable rate
  information stops with `source_unavailable`; no hostile value is printed.
  Update the `rate_reserve` and `source_unavailable` rows in
  `docs/timeline-omission-check.md`.

## Phase 11: User Story 2 - Design revision 4 for every reported allowance (Priority: P2)

**Goal**: One offline repair of the transport and the reader for P278i Q19:
B (FR-009, US2 acceptance 7, SC-003, plan *Budget*): every usable allowance
a response reports, in its headers or its body, is checked against the
reserve before a failed response becomes `source_unavailable`, whatever its
status, for both APIs and the baseline read. The workflow isn't changed or
dispatched (FR-010).
**Independent test**: simulated runs through the fake transport and the
fake opener in `tooling/tests/test_timeline_omission.py`. No hosted run,
dispatch or live read.

- [X] T025 [US2] In `tooling/ci/timeline_omission.py`, make
  `UrllibTransport` return the status, headers and a body of at most
  `MAX_BODY + 1` bytes for every response, an HTTP error and a body that is
  too large included, and make `Reader` collect every usable allowance a
  response reports (`X-RateLimit-*` headers for the request's API, a
  GraphQL `data.rateLimit` with or without `errors`, the baseline's
  `resources`), check each one against the reserve and keep the most
  cautious per API, before it maps a non-200 status, a body over
  `MAX_BODY`, invalid JSON or GraphQL `errors` to `source_unavailable`
  (plan *Budget*). Keep the required sources of a successful response and
  the GraphQL cost check. Write tests first in
  `tooling/tests/test_timeline_omission.py`; before the repair they fail
  with `source_unavailable` where `rate_reserve` is expected: a REST 200
  whose body is too large with low headers, a baseline 200 with an invalid
  body and low headers, a baseline 200 with a valid body above and headers
  below the reserve, a GraphQL 200 with `errors` and no usable `rateLimit`
  or an unreadable body and low headers, a GraphQL 200 with or without
  `errors` whose `rateLimit` is above and headers below the reserve, and a
  GraphQL non-200 whose readable body reports a low `rateLimit`; each stops with
  `rate_reserve` after 1 request and the fake transport records no later
  request. Positive controls: usable reports above the reserve continue
  as before; a failure without any usable reported allowance (missing,
  partial or malformed headers and body) stops with `source_unavailable`;
  when one response's two reports differ, the most cautious refuses the
  next request without sending it; no hostile value is printed. Update the
  transport tests for error bodies and bodies that are too large, and the
  *Reserve checks* paragraph and the `rate_reserve` and
  `source_unavailable` rows in `docs/timeline-omission-check.md`. Check:
  `python3 -m unittest tooling.tests.test_timeline_omission` passes.

## Phase 12: User Story 2 - Design revisions 5 and 6 for every reported cost (Priority: P2)

**Goal**: One offline repair of the reader for P278k Q21: A and P278l
Q22: A (FR-009, US2 acceptance 7, SC-003, plan *Budget*,
contracts/output.md `rate_reserve` row): a usable integer GraphQL cost
above the declared charge stops with `rate_reserve` before GraphQL
`errors`, a non-200 status or a missing required allowance is mapped to
`source_unavailable`, even when the response reports no usable allowance.
The workflow isn't changed or dispatched (FR-010).
**Independent test**: simulated runs through the fake transport in
`tooling/tests/test_timeline_omission.py`. No hosted run, dispatch or live
read.

- [ ] T026 [US2] In `tooling/ci/timeline_omission.py`, make `Reader` read a
  GraphQL `data.rateLimit.cost` from any body within `MAX_BODY` that parses
  as JSON, whatever the status and with or without `errors`, after it
  checks the reported allowances and before it maps a non-200 status,
  GraphQL `errors` or a missing required allowance to
  `source_unavailable`, and stop with `rate_reserve`
  when the cost is an integer (not a boolean) above the declared charge
  (plan *Budget*, *Every reported cost*). Keep the allowance checks of
  T025 and the cost check of a successful response. Write tests first in
  `tooling/tests/test_timeline_omission.py`; before the repair they fail
  with `source_unavailable` where `rate_reserve` is expected: a GraphQL
  200 with `errors` and a non-200 GraphQL response with a readable body,
  each reporting cost 2 and an allowance above the reserve; and the
  one-request cost-2 control without an allowance: a GraphQL 200 with
  `errors`, a non-200 GraphQL response with a readable body and a GraphQL
  200 without `errors`, each reporting cost 2 and no usable allowance in
  its headers or body; each stops with `rate_reserve` after 1 request and
  the fake transport records no later request. Positive controls: a
  GraphQL response, failed or successful, with neither a usable allowance
  nor a usable cost above the charge (cost missing or 1) stops with
  `source_unavailable`; a failed GraphQL response whose cost
  is missing, a string, a boolean, a fraction, negative, 0 or 1, or whose
  body is too large or isn't JSON, with an adequate allowance, stops with
  `source_unavailable`; a successful response with an adequate allowance
  and cost 2 or without a cost still stops with `rate_reserve`, and with cost 0 or 1 continues;
  a failed response with cost 2 and an allowance below the reserve stops
  with `rate_reserve`; no hostile value is printed. Update the *Reserve
  checks* paragraph and the `rate_reserve` and `source_unavailable` rows
  in `docs/timeline-omission-check.md`. Check:
  `python3 -m unittest tooling.tests.test_timeline_omission` passes.

## Phase 13: Polish

- [ ] T024 Rerun T013's checks on the code from Phases 9 to 12, confirm
  that `git diff e6a4d41 -- .github/workflows/` is empty, and keep the
  FR-018 checklist link in the pull request description, pointing at the
  revised `contracts/review-checklist.md`. Check: T013's commands pass, the
  workflow diff is empty, and the link opens the revised checklist.

## Dependencies

T001 → T002 → T003 → T004. T005 needs only T001. T006 needs T001. T007 needs
T005 and T006. T008 needs T007. T009 needs T004 and T008. T010 needs T009.
T011 needs T009. T012 and T013 come last, then T014. In Phases 6–8, T015, T016
and T017 follow T014 in any order, T018 follows T014, T019 needs T015–T018,
and T020 comes last. In Phases 9–13, T021, T022 and T023 (design revision 3)
follow T020 in any order, T025 (design revision 4) needs T023, T026
(design revision 5) needs T025, and T024 comes last. All tasks share
`tooling/ci/timeline_omission.py` and its test file, so none are `[P]`.

## Implementation Strategy

MVP is Phase 1 and Phase 2 (offline comparison, FR-005). Phase 3 adds the
hosted path and Phase 4 documents it. Phases 6–8 apply design revision 2:
Phase 6 revises the reader, Phase 7 records the blocker and documents the
revision, and Phase 8 reruns the checks. The hosted run is blocked (FR-010,
Q13): the workflow isn't dispatched, and no run's result counts until a
separate human decision lifts the block. Phases 9 and 10 apply design revision
3: Phase 9 aligns the ordering test, and Phase 10 is its offline reader
repair. Phase 11 applies design revision 4 (Q19: B), one offline repair
that checks every reported allowance. Phase 12 applies design revision 5
(Q21: A), one offline repair that checks every reported GraphQL cost, and
Phase 13 reruns the checks. None
of them changes the workflow or lifts the block. One implement session takes one phase.
