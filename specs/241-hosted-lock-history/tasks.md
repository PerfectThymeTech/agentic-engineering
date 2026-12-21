# Tasks: Missing hosted triage lock events

**Proposed only.** [#241](spec.md) authorizes no execution. These tasks
describe a future investigation under the [plan](plan.md), not a runtime
fix. Require explicit authorization before implementation and separately
before any hosted observation. No retries, dispatch, publication or merge.
Keep #185's patch and rechecks on hold.

## Phase 1: Setup — failing reproducer

- [X] T001 **Stopped by Q7.** Before creating any fixture, require fresh
  design approval and check [offline reference acceptance](contracts/incident-reference.md#offline-reference-acceptance).
  Verify explicit maintainer approval of the independent agent's exact
  passing report on the reconstruction, sources and automated comparison.
  Match [data-model.md](data-model.md) `Report.id`, `Reference.version`,
  `Reference.digest`, `Reference.head` and `Reference.observations` to the
  sign-off and supplied sanitized input. Do not repeat the private review.
  Stop on uncertainty or change; require renewed verification and approval.
  Only then add the failing offline incident replay regression in
  `tooling/tests/test_gates.py` (FR-001/002/007). Keep the two seven-page
  observations separate. Preserve the first omission
  39735483882 and start 39825376520 before reply 4975170524 as stable aliases.
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness CI)
  fails the new comparison because the current replay stops at the first
  disagreement instead of exposing all seven boundary pairs. T002 restores
  green without changing the runtime stop.

## Phase 2: Foundation — offline comparison

- [X] T002 Extend the test harness only in `tooling/tests/test_gates.py`.
  Before comparing replies, validate [data-model.md](data-model.md)
  `Reference.head`, `Reference.starts` and `Reference.boundaries` against
  the approved sanitized input for the #185 incident head, all 19 ordered
  starts and seven reply-to-start pairs. Never load private evidence.
  Add negative cases for a mismatched version or digest, stale or absent
  approval, self-review, conflated observations, changed eligibility, a wrong head,
  a missing start, a missing boundary and a duplicate replacing an entry
  at equal totals. Each must reject the reference before replay, not
  mistake an invalid reference for an omission in the reader under test.
  Compare each reply independently using the original reader rules and
  [data-model.md](data-model.md) `Start.event`, `Start.actor`, `Start.action`,
  `Start.label`, `Start.time`, `Start.order`, `Boundary.eligibility`,
  `Boundary.reply` and `Boundary.start`.
  Reject unverified reconstruction, uncertain traces and substitutions.
  Check: repeat T001's Harness CI command; five pairs differ, two match,
  the first affected reply selects the cited decisive start on the complete
  side and the complete control matches all seven. All tests pass.

## Phase 3: US1 — locate the difference (P1, first deliverable)

- [X] T003 [US1] In `tooling/tests/test_gates.py`, vary page breaks and
  reader visibility independently for the T002 replay. Compare pending
  instructions by thread, including escalation-specific boundaries and
  tied times (FR-001/002). Check: repeat T001's command; repagination alone
  leaves results unchanged, omitted starts reproduce the mismatch, and
  partial or repeated pages never pass.
- [ ] T004 [US1] Compare the effective revisions, observed token visibility,
  REST next links and GraphQL cursors per [data-model.md](data-model.md)
  `Observation.revision`, `Observation.head` and `Observation.coverage`.
  Manually check available evidence against `specs/241-hosted-lock-history/research.md`;
  document the first demonstrated difference or explicit unknowns there.
  Distinguish a permitted correction from an unexplained omission. Refer
  any specific fix for separate review; no speculative change (FR-001/006).

## Phase 4: US2 — preserve stop conditions (P1)

- [ ] T005 [US2] Add parity cases in `tooling/tests/test_gates.py` for
  all five stages in [the contract](contracts/incident-reference.md),
  including grouped preparation and live publication guards (FR-002/003).
  Check: repeat T001's command; a changed head, disputed ordering, missing
  start or contradictory history at any stage stops before action with
  cleanup intact. Agreement preserves decisions, independent blockers,
  diagnostic redaction and routine read counts.
- [ ] T006 [US2] Test incident-only verification in `tooling/tests/test_gates.py`
  against the T002 reference (FR-007). Check: repeat T001's command;
  suppress one non-decisive event or substitute an actor in one reader
  and require failure despite seven matching boundaries. Require 19/19
  exact starts and 7/7 boundaries independently for all five controls.

## Phase 5: US3 — separate assessment criteria (P2)

- [ ] T007 [US3] Evaluate hypothetical input pairs offline against
  `specs/241-hosted-lock-history/contracts/incident-reference.md` (FR-004–006).
  Manually check that a reproducible hosted omission and documented inability
  to restore the feed are both required, not a confirmed cause. Only a
  proper ordered omission with two complete reads and an independent
  full-sequence match qualifies for separate review. Check reordered,
  wrong-scope, ambiguous, partial, changing and over-budget counterexamples:
  each must stop. Document safe results and finite page/request/time
  feasibility or its absence in `specs/241-hosted-lock-history/research.md`.
  No live scan or policy change.

## Phase 6: Cross-cutting verification

- [ ] T008 Follow `specs/241-hosted-lock-history/quickstart.md`. Recheck
  T001's evidence binding. Neither report approval nor offline results
  establish hosted recovery or authorize a hosted read. Require
  green Harness CI and separate authorization for read-only
  [hosted identity proof](contracts/incident-reference.md#hosted-identity-proof).
  Manually verify a fresh match result from each of the five actual readers:
  both original views must independently match 19/19 starts by event ID,
  trusted actor ID and UTC time in memory, plus 7/7 boundaries (FR-007).
  Record only safe per-stage results in ledger history, never identities.
  If authorization or proof is missing, only counts are available or any
  comparison fails, leave this task open and recovery unverified.
  Never resume #185 on the strength of this check.

## Dependencies and delivery

T001 → T002 → US1 → US2 → US3 → T008. Deliver the diagnosis first;
US2 tests refusal independently and US3 tests assessment eligibility,
not an alternative reader. No parallel pushes: US1 and US2 share the
replay harness and US3 depends on the diagnosis. Each task is one commit;
only T001 is expected to be red.
