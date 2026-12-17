# Tasks: Report SDLC duration and waiting time by stage

**Inputs:** [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/report.md), [quickstart](quickstart.md).

Start only after approval. Each code task starts with failing tests in
`tooling/tests/test_sdlc_duration.py` and includes the passing change in
the same push. Use synthetic, paginated responses, not live credentials.
Paths are relative to the repository root. Record observations in ledger
history or the PR.

## Phase 1: Setup

- [X] T001 Test then implement the read-only `gh` transport in `tooling/repo/sdlc_github.py` with a recording fake in `tooling/tests/test_sdlc_duration.py` (FR-010, SC-004).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) passes for fixed-host GETs and static queries, paging, timeouts and sanitized failures with no mutations.

## Phase 2: Foundational prerequisites

- [X] T002 Test then implement normalization, deduplication, duration and overlap in `tooling/repo/sdlc_duration.py` per [data-model.md](data-model.md#facts-and-coverage) `Event.key`, `Event.instant`, `Event.reference`, `Interval.result` and `Interval.overlap` (FR-002, FR-008, FR-009).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) passes for offsets, fractional and equal instants, date-only, reversed, duplicate and conflicting facts, touching and nested intervals.
- [X] T003 Test then validate command arguments in `tooling/repo/sdlc_duration.py` and resolve [data-model.md](data-model.md#facts-and-coverage) `Change.identity` and `Change.head` in `tooling/repo/sdlc_github.py` (FR-001, FR-010).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) rejects invalid input before reads and prevents mixing mismatched repositories, closing issues, feature directories or changing heads.

## Phase 3: User Story 1 — Trace one change (P1, MVP)

**Independent check:** Replay a merged PR without CI jobs or agent sessions;
reproduce every stage from its references (SC-001).

- [X] T004 [US1] Test then wire issue, merge and published revision evidence in `tooling/repo/sdlc_github.py` to the CLI and Markdown stage table in `tooling/repo/sdlc_duration.py` (FR-001–FR-004, FR-008).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) shows 3 hours first, 12 minutes to publication and 50 minutes through final convergence despite pauses, with gaps for unavailable pushes or reopened work.
- [X] T005 [US1] Test then match historical question sets, notices, partial answers and explicit approval in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per [data-model.md](data-model.md#requests-and-responses) `Interval.occurrence` (FR-003).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) keeps 4- and 7-minute waits separate from analysis and approval, ignores duplicate notices and leaves unanswered decisions incomplete.
- [X] T006 [US1] Test then pair review requests, submissions and trusted triage outcomes in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per [data-model.md](data-model.md#pairing-rules) `Interval.occurrence` (FR-005).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) preserves two cycles, rejects imitation bot replies and flags ambiguous or unpaired events.
- [X] T007 [US1] Test then replay historical rules, checks, reviews, invalidations and queue events for final readiness in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` (FR-005, FR-009).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) yields 25 minutes including queue time, handles direct merge, requeue and new heads, and refuses to infer readiness from current state or incomplete history.

## Phase 4: User Story 2 — Compare concurrent work (P1)

**Independent check:** Replay a retry, concurrent jobs and a linked session
without human decisions. Delivery does not increase (SC-002).

- [X] T008 [US2] Test then collect linked Actions runs and all job attempts in `tooling/repo/sdlc_github.py` and render separate queue and execution rows in `tooling/repo/sdlc_duration.py` per [data-model.md](data-model.md#pairing-rules) `Interval.occurrence` (FR-006, FR-008).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) preserves the 8-minute queue, 2-minute execution, retry and overlap, excluding unrelated jobs and fabricated times for held triggers.
- [X] T009 [US2] Test then validate pull artifacts and session metadata in `tooling/repo/sdlc_github.py` and add session rows below CI on the common time scale in `tooling/repo/sdlc_duration.py` per [data-model.md](data-model.md#pairing-rules) `Interval.occurrence` (FR-007, FR-008).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) shows a 7-minute overlapping session, unchanged 3-hour delivery and no duration from a branch match, commit, inaccessible task or missing completion.

## Phase 5: User Story 3 — Explain gaps safely (P2)

**Independent check:** Run the command against missing, conflicting and
hostile responses; inspect both streams and captured reads (SC-003, SC-004).

- [X] T010 [US3] Test then complete per-source failure isolation, coverage labels and safe exit behavior in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` against `contracts/report.md` (FR-009, FR-010).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` (plan) distinguishes observed zero from all three gaps, retains independent facts for unmerged, truncated, denied or rate-limited cases and verifies exits 0/1/2, no writes and no private content on either stream.

## Phase 6: Documentation and cross-cutting validation

- [X] T011 Document the command, access, boundaries, evidence limits and worked example in `docs/process.md` and compare with `specs/192-report-sdlc-duration/quickstart.md` (FR-011).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` and `git diff --check` (plan) pass. Manually compare the example to the quickstart timings and gap reasons; no sums of concurrent rows or claims of effort or savings.

## Dependencies and implementation strategy

T001 → T002 → T003 → US1 (T004–T007) → US2 (T008–T009) → US3
(T010) → T011. Deliver the stage table first, then add concurrency and
verify partial coverage end to end. Run tasks in order: shared modules and
the test file preclude independent parallel pushes. Read-only fixture checks
can run together: partial replies and requeues (US1), retries and sessions
(US2), denied access and hostile input (US3).

## Phase 7: Convergence

- [X] T012 Test then track partial decisions across updates to the same open question set in `tooling/repo/sdlc_duration.py` per FR-003 and US1/AC3 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` shows one 4-minute wait when Q1 is recorded while Q2 remains open, ending at Q2's reply. Without Q2 it stays incomplete. Keep genuinely reopened or conflicting requests distinct.
- [X] T013 Test then retain independently verified publication and request evidence across gaps in branch history in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per FR-004 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` preserves the 12-minute specification, completed first wait and 09:40 implementation start when a later middle push is missing. Flag unavailable coverage without assuming transitions across the break.
- [X] T014 Test then require sufficient revision history for inferred review attribution and preserve competing request references in `tooling/repo/sdlc_duration.py` per FR-005 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` does not time a review against the previous head when the final push is missing and the request has no explicit revision. Two plausible requests retain both IDs with an ambiguous gap. Keep independently linked triage measurable.
- [X] T015 Test then handle contradictory session state and timestamps in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per FR-007 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` marks an in-progress session with a completion timestamp ambiguous instead of reporting 7 minutes. Keep its known start, other valid sessions and delivery; a missing finish remains incomplete.

## Phase 8: Convergence

- [X] T016 Test then check reply chronology against the published decision record in `tooling/repo/sdlc_duration.py` per FR-003 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` marks a 10:05 reply already cited in a 09:40 snapshot ambiguous, not a 53-minute wait from 09:12. Keep valid partial replies and later rounds independent; never use processing time as the answer.
- [X] T017 Test then isolate conflicting push evidence in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per FR-004 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` retains 12 minutes to specification, the 4-minute first wait and the 09:40 implementation start when the final push ID has conflicting timestamps. Keep the finish ambiguous and do not infer a review head across the conflict.
- [X] T018 Test then isolate conflicting jobs within an attempt in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per FR-006 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` keeps job 101's 8-minute queue and 2-minute execution when two copies of job 103 disagree about its start. Flag ambiguity without timing the disputed job or losing the retry.
- [X] T019 Test then isolate conflicting session ownership within a linked task in `tooling/repo/sdlc_github.py` and `tooling/repo/sdlc_duration.py` per FR-007 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` keeps the directly linked 7-minute session when a second distinct session in a complete two-session list names another repository. Flag ambiguous attribution without exposing the other session or relaxing task identity and completeness checks.

## Phase 9: Convergence

- [X] T020 Test then isolate superseded earlier-revision reviews from final-head readiness in `tooling/repo/sdlc_duration.py` per FR-005 and FR-009 (partial).
  Check: `python3 -m unittest tooling.tests.test_sdlc_duration -v` reports readiness from the final sustained qualifying state when an earlier revision has superseded or dismissed review records, never counts an earlier-head approval by itself, and preserves ambiguity for disputed final-head reviews.
