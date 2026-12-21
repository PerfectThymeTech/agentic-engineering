# Tasks: Validation tiers

> **Task history and current work.** Q21's
> [advisory-only rescope](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884)
> invalidates the former execution plan and approval. Preserve these stable
> IDs and checked history. T001–T021 are completed historical work; T022–T025
> are preserved below as superseded, not completed or active. Advisory work
> starts at T026. No implementation starts without clean analysis and fresh
> human approval.

Use the [spec](spec.md), [plan](plan.md), [contract](contracts/validation.md)
and [quickstart](quickstart.md). Paths are from the repository root. Write
each regression first, demonstrate the failure, then ship the passing change
and task tick together. Record observations only in ledger history,
[research](research.md) or the PR. All checks below are from the quickstart;
for workflow edits also run its Harness pin check and pinned actionlint.

T001–T021 record the earlier implementation. The [review decisions](spec.md#clarifications)
and Phase 9 replace their assumptions about immediate activation, first-install
pins, three-job completion, retries and suite markers. Do not repeat or
retick earlier tasks. Resume only after renewed approval.

## Phase 1: Setup — reproducible targets

- [X] T001 Build temporary Git and Actions fixtures in `tooling/tests/test_validation.py` for an isolated latency edit, a two-parent candidate, a different base and a distinct queue commit. Assert the fixture preserves the same input tree across draft and ready runs and exposes mismatched parents.
  Check: `python3 -m unittest tooling.tests.test_validation` verifies the fixture identities without network access.

## Phase 2: Foundation — full work by default

- [X] T002 Test the fixed suite runner first in `tooling/tests/test_validation.py`, then implement it in `tooling/ci/validation.py` per [data-model.md](data-model.md) `Selection.suite IDs` and `Selection.deferred IDs`. Keep a full entry independent of mapping availability. Exercise both shipped suites and inject a failing test, skipped suite, empty discovery, load error and interrupted completion.
  Check: `python3 -m unittest tooling.tests.test_validation` rejects each incomplete run and proves full includes the mapped tests (FR-005).
- [X] T003 Test workflow execution in `tooling/tests/test_validation.py`, then replace only the placeholder in `.github/workflows/ci.yml` with full work through `tooling/ci/validation.py`. Preserve required job and step names, use non-persisted credentials and isolate trusted control from test execution. Include checkout assertions, fixed revision and suite completion markers per contract. Update the project customization instructions in `docs/setup.md` with the shared entry point.
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_readiness tooling.tests.test_supply_chain` confirms full execution, unchanged start signals and dependency semantics.

## Phase 3: US1 — targeted draft feedback (P1)

Independently replay the same isolated edit with and without another file.
Exercise the runner directly; production remains full-only until US2.

- [X] T004 [US1] Add selection tests in `tooling/tests/test_validation.py`, then implement the trusted base selector and sole latency mapping in `tooling/ci/validation.py` per [data-model.md](data-model.md) `Target.repository ID`, `Target.PR number`, `Target.event/action`, `Target.draft flag`, `Target.head SHA`, `Target.base SHA`, `Target.checkout kind`, `Target.tested commit`, `Target.tree SHA`, `Target.policy revision`, `Target.input digest`, `Selection.tier` and `Selection.reason code`. Verify immutable parents and both complete diffs before narrowing. Test renames, deletion, mode changes, symlinks, missing mapping, empty/truncated inputs, policy, shared and unknown paths and hostile text (FR-001/002).
  Check: `python3 -m unittest tooling.tests.test_validation` selects only the isolated draft; every uncertain case runs full without executing supplied text (SC-002).
- [X] T005 [US1] Test and connect selector to runner in `tooling/tests/test_validation.py` and `tooling/ci/validation.py`. Exercise actual mapped and full work on the paired fixture, including failures in mapped and deferred tests. Report deferred work even on draft success (FR-001/005).
  Check: `python3 -m unittest tooling.tests.test_validation` proves a nonempty strict subset, mapped failures in both tiers and deferred failures in full only (SC-001).

## Phase 4: US2 — fresh final validation (P1)

Replay readiness twice without a push, then a new head, rerun and queue
group. Require actual full execution independently of status rendering.

- [X] T006 [US2] Test target matching first in `tooling/tests/test_validation_evidence.py`, then implement read-only run and job verification in `tooling/ci/validation_evidence.py` per [data-model.md](data-model.md) `Target.readiness event ID`, `Target.merge-group ref`, `Attempt.workflow ID`, `Attempt.path`, `Attempt.run ID`, `Attempt.attempt number`, `Attempt.target`, `Attempt.reserved run ID`, `Check.name`, `Check.job ID`, `Check.attempt`, `Check.actual suite IDs`, `Check.verified steps`, `Check.applicability`, `Check.verified start flag` and `Check.freshness`. Verify workflow source, event, immutable checkout, complete pages, actual work and current attempt; distinguish started from passed (FR-005/006).
  Check: `python3 -m unittest tooling.tests.test_validation_evidence` rejects title-only, stale, partial, mixed-attempt, changed-input, wrong-tree and no-op proof.
- [X] T007 [US2] Exercise automatic and manual handoffs in `tooling/tests/test_readiness.py` before adding read-only routing in `tooling/ci/readiness_github.py`. Check live identity, tracking, reservations and dispatch eligibility before claiming ownership. Distinguish a confirmed untracked, unreserved PR changing `ci.yml` from unavailable evidence. Cover holds, disputes and automation off. Preserve tracked receipt and job verification and separate ready gates (Q5, FR-003/004).
  Check: `python3 -m unittest tooling.tests.test_readiness` confirms no dispatch for a changed workflow, at most one request per eligible transition, no start on setup alone and manual reconciliation without substitution for uncertain history or lost receipts.
- [X] T008 [US2] Test the event matrix and workflow parity in `tooling/tests/test_validation.py` and `tooling/tests/test_supply_chain.py`, then wire `.github/workflows/ci-ready.yml`, `.github/workflows/ci.yml` and `tooling/ci/validation.py` per contract. Use T007 to route ordinary, fork and proven untracked, dispatch-ineligible readiness to native full jobs once; leave tracked work to the sweep without skipped required contexts. Separate concurrency, recheck live identity and enforce same-attempt prerequisites in the always-evaluated project job. Test project-only and failed-job retries, including dependents, before **Re-run all jobs**. Cover open/reopen, re-ready, later pushes, dispatch and main; preserve independent gates, review and recovery (Q5/Q6, FR-003–006).
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_readiness tooling.tests.test_supply_chain` verifies exact contexts, parity and single ownership. Every project retry runs both suites; partial attempts remain diagnostic even on success. Only a current complete rerun clears the outstanding work.
- [X] T009 [US2] Test single and multi-entry queue builds first in `tooling/tests/test_validation.py` and `tooling/tests/test_validation_evidence.py`. In `tooling/ci/validation.py`, `tooling/ci/validation_evidence.py` and `.github/workflows/ci.yml`, verify the named entry's fresh full ready result per build, then run full applicable validation on the actual group SHA and base. Preserve `ALLGREEN` and the dependency exemption; do not infer earlier entries from the ref (Q7, FR-003–006).
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence` rejects ambiguous refs, missing or stale named-entry proof and wrong trees. For builds A and A+B, verify A and B respectively, test both group SHAs and require both builds to pass (SC-003).
- [X] T010 [US2] Add conversion-race regressions in `tooling/tests/test_validation.py` before enabling the US1 path in `.github/workflows/ci.yml` and `tooling/ci/validation.py`. Verify live draft eligibility before selection and again before success. Exercise a delayed draft after readiness, fallback with missing scope, full draft followed by readiness and a rerun of a draft attempt.
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_readiness` proves draft work cannot cancel, replace or satisfy full work and only Project checks can narrow (SC-001–003).

## Phase 5: US3 — visible evidence (P2)

Render workspace success beside remote cancellation and missing data.
Verify the summary without expanding the individual checks.

- [X] T011 [US3] Test observations in `tooling/tests/test_validation_evidence.py`, then normalize remote and bounded advisory ledger input in `tooling/ci/validation_evidence.py` per [data-model.md](data-model.md) `Check.environment`, `Check.outcome`, `Check.evidence link` and `Check.remaining work`. Include all five environments, six outcomes, stale and exempt work, missing fields and malicious or oversized records. Never infer remote success from a workspace (FR-006–008).
  Check: `python3 -m unittest tooling.tests.test_validation_evidence` distinguishes failure from missing coverage and rejects unsafe values, arbitrary links and cross-attempt borrowing.
- [X] T012 [US3] Extend `tooling/tests/test_pr_state.py` StatusBlockTest before integrating `tooling/ci/validation_evidence.py` into `tooling/ci/status_block.py` at existing refresh points. Recheck identity, preserve human text and gate actions, show the compact linked summary and expandable per-check contract, and degrade explicitly on offline, missing or partial reads (FR-007/008).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` verifies coverage, revision, safe links and outstanding work in both views without private markers or logs (SC-004).

## Phase 6: Comparison and rollout

- [X] T013 Test paired job accounting in `tooling/tests/test_validation_evidence.py` before implementing in `tooling/ci/validation_evidence.py` per [data-model.md](data-model.md) `Check.start/end times` and `Check.runner allocation`. Replay the same isolated change per quickstart and record job lists, suites, runner seconds and delta in `specs/179-validation-tiers/research.md`. Separate simulated from observed measurements, cancellations and missing data (FR-009).
  Check: `python3 -m unittest tooling.tests.test_validation_evidence` sums allocated parallel time including routing, excludes queue wait and refuses incomplete or mismatched comparisons (SC-001).
- [X] T014 Document routing, consumer ownership, evidence limits, full reruns, receipt reconciliation and full-only rollback in `docs/setup.md` and `docs/process.md`. Replay `specs/179-validation-tiers/quickstart.md` and record results and hosted limitations in ledger history.
  Check: `python3 -m unittest discover -s tooling/tests -v` and quickstart final checks pass in the Harness environment; manually compare all event rows and status examples with the contract.

## Dependencies and delivery

T001 → T002 → T003 → US1 → US2 → US3 → comparison and rollout. Follow
task order within phases. The first demonstrable subset is US1 in isolation;
the smallest deployable increment includes US2. Do not release without US3
and the comparison. No parallel pushes: tasks share fixtures, workflows or
verification code. Independent checks can run together: mapped and full
suite replays for US1, ordinary and tracked routing fixtures for US2,
and offline and remote status examples for US3.

## Phase 7: Convergence

- [X] T015 Reproduce a same-head reopen in `tooling/tests/test_validation_evidence.py` and `tooling/tests/test_validation.py` first. In `tooling/ci/validation.py` and `tooling/ci/validation_evidence.py`, apply the latest lifecycle boundary to the named entry's ready proof, not just the queue run. Keep status and enforcement consistent without substituting another run for a reserved start (FR-003/006, SC-003; partial).
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence` rejects pre-reopen proof even with unchanged head, tree and ready event, and accepts fresh complete work after reopening.
- [X] T016 Test a `ci-ready.yml` retry with all three required jobs but no current routing job before updating `tooling/ci/validation.py` and `tooling/ci/validation_evidence.py`. Require successful same-attempt `Determine validation owner` and `Check readiness ownership` for native readiness completion, including status and queue proof, without requiring routing in `ci.yml` (FR-003/005, Q6; partial).
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence tooling.tests.test_pr_state.StatusBlockTest` verifies both suites run on a project retry but missing, skipped or inherited routing leaves **Re-run all jobs** outstanding. A complete native rerun and ordinary three-job CI pass.
- [X] T017 Extend `tooling/tests/test_readiness.py` DispatchTest first, then bind the reserved CI start in `tooling/ci/readiness_github.py` to the verified checkout and current validation target in `tooling/ci/validation_evidence.py`. Preserve receipt, job, attempt and independent SDD gates checks; never redispatch for missing proof (FR-004/006, Q4; partial).
  Check: `python3 -m unittest tooling.tests.test_readiness tooling.tests.test_validation_evidence` rejects missing or incorrect target markers and changed base/tree at the same head. A correctly bound executing attempt counts as started before completion, not as passed, with only one request.

## Phase 8: Convergence

- [X] T018 Reproduce the first-install queue reader failure in `tooling/tests/test_validation.py` using the isolated workflow interpreter and a base without `validation.py`. Make the lifecycle check available to `require_ready` in `tooling/ci/validation.py` and `tooling/ci/validation_evidence.py` using only trusted controls, not imports from the tested working tree (FR-003/005, T003/T009; partial).
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence` reaches ready-proof verification without an import error under `python3 -I -B`, rejects stale or untrusted proof and accepts complete trusted proof. Preserve first-install digest checks and reviewed workflow-source checks.
- [X] T019 Test a tracked same-head reopen in `tooling/tests/test_validation_evidence.py` first. In `tooling/ci/validation_evidence.py`, distinguish the original reserved start from the later reopen obligation in both PR status and queue proof. A confirmed older dispatch must not hide the new candidate run. Never substitute a different run for the original start, resend a request or bypass unresolved tracking (FR-003/004/006, T015; partial).
  Check: `python3 -m unittest tooling.tests.test_validation_evidence tooling.tests.test_readiness tooling.tests.test_pr_state.StatusBlockTest` selects fresh complete full work after reopening, rejects missing, partial or stale reopen results and retains receipt-only start verification for the tracked transition.

## Phase 9: User Story 2 — Historical validation-evidence revisions (completed)

The checked tasks in this phase are preserved as implementation history from
the superseded design. Do not repeat their execution, installation or
activation work; the current advisory-only scope is defined by the tasks below.

- [X] T020 [US2] E4974914217 (FR-004): In `tooling/tests/test_supply_chain.py` and `tooling/tests/test_readiness.py`, test the routing truth table before changing `.github/workflows/ci-ready.yml`. Apply the contract's positive native predicate to every required name and execution guard. Preserve non-required fallbacks, visible uncertainty, tracked reservations and native evaluation after prerequisite failure.
  Check: `python3 -m unittest tooling.tests.test_supply_chain tooling.tests.test_readiness` verifies quickstart 8, including failed-with-native and success-without-owner; no skipped required names or competing work.
- [X] T021 [US2] Q10/Q12/Q14/Q16/Q18, E4976519737, E4975040217 and E4980382309 (FR-004–006): First reproduce claimed completion without assertions in `tooling/tests/test_validation.py`. Test exact evidence and workflow consumers in `tooling/tests/test_validation_evidence.py`, `tooling/tests/test_supply_chain.py`, `tooling/tests/test_readiness.py` and `tooling/tests/test_pr_state.py`.
  In `tooling/ci/validation_drivers.py` inventory every case, variant and assertion from `tooling/tests/test_actions_latency.py` and `tooling/tests/test_sdlc_duration.py`. Bind [data-model.md](data-model.md) `Suite proof.proof scope` per [Q12, Q14 and Q16](contracts/validation.md#assertion-ownership). Keep both suites intact in mandatory Harness. Only the `LiveHandoffTest.collect` reader privacy check, `CoverageTest.invoke` mocked `open` non-call, the rate-limit test's two retained `reader.gaps` memberships and the supplement test's original `live["events"][0]` non-mutation assertion are Harness-only across variants.
  Apply the [counterpart map](research.md#project-counterpart-map) and [Q18 contract](contracts/validation.md#complete-observation-inventory) in `tooling/ci/validation_drivers.py`. Bind [data-model.md](data-model.md) `Counterpart.expectation ID`, `Counterpart.observation route`, `Counterpart.operation`, `Counterpart.observation point` and `Counterpart.predicate` for every non-exempt variant and occurrence. Expand helpers and check inventory and observations in both directions. Never use line numbers as runtime selectors.
  Keep exact in-memory checks in Harness. Independently check linked values, live output destinations, captures, declarations and actual fixture operations, including returned origins, coverage, invalid supplements, cached and uncached returns, emitted gaps, disclosures, request options, order, multiplicity and non-calls. In `tooling/ci/validation.py` confine checkout code to the isolated subject. Never infer hidden state or accept subject verdicts. Flag every missing counterpart with its safe identity and observation point, block success and stop for a consolidated decision. Require full same-attempt Harness separately.
  In `.github/workflows/ci.yml` and `.github/workflows/ci-ready.yml` separate preparation, both driver steps and fresh read-only `Project checks`. Never use candidate-controlled bootstrap code or issue a metadata-only pass. Require independently trusted sources before installation; test with protected-base fixtures, not a rollout. Preserve T020, full execution retries, mixed outcomes and tracked receipt-only starts.
  Update pre-ready, start and completion readers together in `tooling/ci/readiness_github.py` and `tooling/ci/validation_evidence.py` per [data-model.md](data-model.md) `Project evidence.prepared binding`, `Project evidence.preparation, execution and confirmation job IDs`, `Project evidence.verified execution job ID` and `Suite proof.trusted driver revision`, `Suite proof.inventory digest`, `Suite proof.suite ID`, `Suite proof.prepared binding`, `Suite proof.run ID`, `Suite proof.attempt number`, `Suite proof.execution job ID`, `Suite proof.step identity`, `Suite proof.assertion digest`, `Suite proof.verdict`.
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence tooling.tests.test_supply_chain tooling.tests.test_readiness tooling.tests.test_pr_state.StatusBlockTest` verifies quickstart 3–5, 8–9, 11–15 and 17–18. Reject forged completion, green jobs without proof, unavailable or swapped observations, incomplete inventories, expanded exceptions, altered scope and swapped job IDs within one attempt. Each of the five internal failures blocks through Harness; incorrect observable counterparts independently block through Project. Waiting confirmation neither proves nor delays a start.
## Superseded tasks — preserved for history, not active

The following tasks belonged to the former independent-execution design.
Their unchecked state did not mean they were completed; the Q21 rescope
superseded them. They are retained as plain historical entries so the gate
ledger does not send implementation back to excluded work.

- T022 [US2] Q17, E4974826919, E4976373619 and E4980382403 (FR-001/003–007): Reproduce missing/different ready workflow blobs and a real-shaped ref suffix unequal to the PR head through execution and status in `tooling/tests/test_validation.py`, `tooling/tests/test_validation_evidence.py` and `tooling/tests/test_pr_state.py`. In `tooling/tests/test_supply_chain.py` replace byte equality with independent checks of each producer against the contract's mandatory behavior matrix. Cover one compatible producer change at a time, a weakened guard or missing driver, and identical but insufficient workflows.
  In `tooling/ci/validation.py`, `tooling/ci/validation_evidence.py` and `tooling/ci/status_block.py` share the [queue resolver](contracts/validation.md#queue-identity-q17-e4980382403) and distinguish PR and group revisions. Bind [data-model.md](data-model.md) `Queue entry.entry ID`, `Queue entry.repository ID`, `Queue entry.PR number`, `Queue entry.source repository ID`, `Queue entry.PR head SHA`, `Queue entry.base ref`, `Queue entry.base SHA`, `Queue entry.live group ref`, `Queue entry.group SHA` and `Queue entry.tested tree SHA`. Discover the live ref, never derive it from the PR head. Revalidate both identities before success and status publication.
  Implement [data-model.md](data-model.md) `Target.rollout stage` in `tooling/ci/validation.py`, `tooling/ci/validation_evidence.py`, `.github/workflows/ci.yml` and `.github/workflows/ci-ready.yml`. Preserve T021's trusted controls and full-only installation; separate the extra proof gate from group validation. Never substitute behavioral parity for exact active proof-source verification. Document the independent source prerequisite, compatible upgrades and rollback in `docs/setup.md`.
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence tooling.tests.test_supply_chain tooling.tests.test_pr_state.StatusBlockTest` verifies quickstart 1, 5, 7 and 16. Full installation work runs with trusted controls even before ready producers exist. Missing controls, weaker behavior or active proof from changed sources block; compatible changes pass via an unchanged eligible producer. Both readers accept a distinct opaque suffix and reject ambiguous or stale entry, PR, ref, base, commit, tree and attempt evidence.
- T023 [US2] E4975131729 (FR-003/004/006): Add equal-time same-head tests in `tooling/tests/test_validation.py`, `tooling/tests/test_validation_evidence.py` and `tooling/tests/test_readiness.py`. Update production and verification of the binding in `tooling/ci/validation.py`, `tooling/ci/validation_evidence.py` and `tooling/ci/readiness_github.py` per [data-model.md](data-model.md) `Target.latest lifecycle key`, `Lifecycle.latest transition kind`, `Lifecycle.unique timeline ID`, `Lifecycle.immutable PR ID` and `Lifecycle.original ready event ID`. Cover preparation, confirmation, `require_ready`, `for_pr` and the tracked receipt separately.
  Check: `python3 -m unittest tooling.tests.test_validation tooling.tests.test_validation_evidence tooling.tests.test_readiness` verifies quickstart 10. Both readers reject the sole old run, accept the newly bound equal-time run and reject another transition during verification.
- T024 [US3] E4974827019 (FR-007/008): Test both mixed outcomes and missing or contradictory proofs first in `tooling/tests/test_validation_evidence.py` and `tooling/tests/test_pr_state.py`. In `tooling/ci/validation_evidence.py` and `tooling/ci/status_block.py` project T021's independently verified driver verdicts per [data-model.md](data-model.md) `Project evidence.fixed suite ID`, `Project evidence.execution job ID`, `Project evidence.unique step` and `Project evidence.observed outcome`. Preserve aggregate failure, deferred work and safe links in both views.
  Check: `python3 -m unittest tooling.tests.test_validation_evidence tooling.tests.test_pr_state.StatusBlockTest` verifies quickstart 6, 9 and 12–18. Show the five Q12, Q14 and Q16 sites as Harness-only, not Project coverage or a skip. For Q18 report an unobservable counterpart as unavailable by safe identity and missing point without exposing captured data. Preserve known failures, sibling coverage and remaining work.
- T025 [US1] Repeat the paired comparison (FR-009, SC-001) with the revised job topology in `tooling/tests/test_validation_evidence.py`, adjusting `tooling/ci/validation_evidence.py` if necessary. Record allocations and limits in `specs/179-validation-tiers/research.md`. Update `docs/process.md` and `docs/setup.md` with the staged upgrade, retry, mixed-result and receipt examples. Explain separate review before activation and full-only rollback.
  Check: `python3 -m unittest tooling.tests.test_validation_evidence` includes all allocated runners exactly once; replay the offline quickstart and its final checks. Compare both workflow paths against the contract and record observed results in ledger history. No live rollout.

---

## Phase 10: Foundation — separate the superseded execution work

**Purpose**: Restore the experimental execution and readiness changes to the
merged `main` baseline before adding advisory behavior.

- [X] T026 Restore branch-only execution changes to `origin/main` in `.github/workflows/ci.yml`, `.github/workflows/ci-ready.yml`, `docs/process.md`, `docs/setup.md`, `tooling/ci/readiness_github.py`, `tooling/ci/status_block.py`, `tooling/ci/validation.py`, `tooling/ci/validation_drivers.py`, `tooling/ci/validation_evidence.py`, `tooling/ci/validation_subject.py`, `tooling/tests/test_pr_state.py`, `tooling/tests/test_readiness.py`, `tooling/tests/test_supply_chain.py`, `tooling/tests/test_validation.py` and `tooling/tests/test_validation_evidence.py`. Remove only branch-added execution files and workflow; preserve merged #246/#248 changes and all feature artifacts. Check: `python3 -m unittest tooling.tests.test_pr_state tooling.tests.test_readiness tooling.tests.test_supply_chain` passes (existing CI Harness suite in `.github/workflows/ci.yml`); the restored execution/workflow/readiness files match `origin/main`.

- [X] T032 Restore and test the read-only PR-status evidence summary and expandable check details after T026, independently of advisory execution controls. Add fixtures for the required coverage summary and expandable details in `tooling/tests/test_pr_state.py`, then restore `tooling/ci/status_block.py` rendering. Cite `A-FR-002`/`A-FR-003` and preserve tested revision, coverage, evidence and remaining work; no advice or execution control may create a pass or readiness claim. Check: `python3 -m unittest tooling.tests.test_pr_state` passes and the existing evidence summary and expandable details remain visible.

---

## Phase 11: User Story 1 — get a draft classification suggestion (Priority: P1)

**Goal**: Give a draft a non-authoritative focused or full-coverage suggestion
from the complete changed-path input and the single reviewed mapping.

**Independent Test**: `python3 -m unittest tooling.tests.test_pr_state` covers
the mapped path, mixed/unknown/shared/policy changes, incomplete inputs, and
draft versus ready status; advice never selects or suppresses work.

- [X] T027 [US1] Add classifier regression tests first in `tooling/tests/test_pr_state.py`, then implement the pure advisory classifier in `tooling/ci/status_block.py` for the sole `tooling/repo/actions_latency.py` mapping. Cite applicable `Draft classification.Repository`, `.Pull request`, `.Draft state`, `.Base and head`, `.Changed paths`, `.Mapping revision`, `.Advice`, `.Reason`, `.Change status`, and `.Old/new file modes` fields and require trusted change status plus old/new modes for one regular-file content modification with unchanged permissions. Unknown, mixed, shared, policy-changing, deletion, symlink, mode-change, empty, incomplete or ambiguous input must not receive focused advice, and a ready PR is not a draft suggestion. Check: `python3 -m unittest tooling.tests.test_pr_state` (quickstart classifier tests) passes every classification case, including deletion, symlink, mode-change and unknown-metadata fixtures, without launching or skipping checks.

---

## Phase 12: User Story 2 — distinguish advice from validation (Priority: P1)

**Goal**: Show the suggestion separately from actual checks, evidence,
remaining work and readiness.

**Independent Test**: `python3 -m unittest tooling.tests.test_pr_state` proves
that rendered advice cannot change a check result, create evidence or imply
readiness.

- [X] T033 [US2] Add status-presentation regressions first in `tooling/tests/test_pr_state.py`, then update `tooling/ci/status_block.py` to preserve the check head separately from verified tested revision, environment, tree/base, workflow run and attempt. Mark unknown provenance `unavailable`, render `waiting`, `requested` and `pending` as a pending outcome distinct from unavailable, and label the persisted summary as a UTC snapshot at observation time. Cite `A-FR-003` and keep all advice non-authoritative. Check: `python3 -m unittest tooling.tests.test_pr_state` passes the targeted status, pending-state and snapshot regressions.

- [X] T028 [US2] Add status-rendering and no-authority regressions first in `tooling/tests/test_pr_state.py`, then render only the classifier result as advisory text in the existing PR status in `tooling/ci/status_block.py`. Keep T032's restored coverage summary and expandable check details intact; never create a check, pass, readiness claim or execution directive. Check: `python3 -m unittest tooling.tests.test_pr_state` (quickstart status tests) passes while the read-only evidence display remains unchanged.

---

## Phase 13: User Story 3 — see actual draft eligibility and timings (Priority: P2)

**Goal**: Report the fixed retrospective cohort, verified eligible counts and
available timing observations without inferring savings.

**Independent Test**: Every candidate is accounted for once; counts reconcile
to the cohort size, timing fields are derived from actual run/job timestamps,
and missing observations remain unavailable.

- [ ] T029 [P] [US3] Audit every candidate PR in the fixed 2026-11-20 through 2026-12-20 cohort and record its historical draft state, complete diff eligibility, available runs/attempts, outcomes and timing availability in `specs/179-validation-tiers/research.md`. Cite applicable `Retrospective sample.Sample window`, `.Candidate PRs`, `.Eligibility`, `.Included/excluded reason`, `.Observation completeness`, and `.Outcome` fields, plus `Attempt timing observation.PR and target`, `.Run and attempt`, `.Queue delay`, `.Elapsed execution time`, `.Job runner time`, `.Outcome`, and `.Comparable pair`. Record the collection timestamp and why each candidate is included or excluded. Use original-run creation time for attempt-1 queue delay only; leave retry queue delay unavailable without a verified attempt-specific origin. Calculate elapsed execution and summed actual runner time separately; preserve cancellations and missing values and make no speedup claim without comparable measured runs. Check: manually reconcile all 20 IDs in the research cohort exactly once, verify eligibility totals sum to 20, and recompute each reported duration from its source run/job timestamps; unresolved fields are explicitly unavailable.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Explain the advisory boundary and verify the feature without
changing required CI behavior.

- [X] T030 [P] Update `docs/setup.md` and `docs/process.md` to describe the fixed advisory label, its non-authoritative status, and the unchanged required validation, review, readiness and merge-queue obligations; do not document activation or independent execution. Check: `git diff --check` passes and a manual read confirms no wording suggests advice can skip work, authorize readiness or claim measured savings.
- [X] T031 Run final verification for `tooling/ci/status_block.py`, `tooling/tests/test_pr_state.py`, `.github/workflows/ci.yml` and the full advisory artifact set. Check: `python3 -m unittest discover -s tooling/tests -v` (CI Harness job in `.github/workflows/ci.yml`), `python3 tooling/ci/check_action_pins.py` and `git diff --check` pass; the existing required Harness and Project checks both pass on the final head; required workflow/readiness behavior matches `origin/main`, and no experimental execution or activation path remains.

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 10 (Foundation)**: T026 must complete before advisory implementation.
- **Phase 11 (US1)**: T027 depends on T026.
- **Phase 12 (US2)**: T032 follows T026 and restores baseline evidence presentation; T033 depends on T032 and extends that evidence display (P179i Q29–Q31); T028 depends on T027, T032 and T033 because it renders advisory text without replacing the evidence display.
- **Phase 13 (US3)**: T029 depends on T026 and can proceed independently of T027–T028.
- **Phase 14 (Polish)**: T030 depends on T026 and can proceed independently of T027–T029; T031 depends on all prior active tasks.

### Parallel Opportunities

- After T026, T029 (the retrospective audit) and T027 (classification) can proceed independently.
- T030 (documentation) can proceed independently after T026; T033 and T028 share `tooling/ci/status_block.py` and `tooling/tests/test_pr_state.py`, so T033 runs before T028; T031 is the final integrated verification.

## Implementation Strategy

1. Restore the branch to the reviewed advisory boundary (T026).
2. Deliver classification and non-authoritative status as independently tested increments (T027, T033, T028).
3. Audit the fixed real-draft cohort and document the observed limitations (T029–T030).
4. Run all existing Harness tests and checks; keep implementation blocked until analysis is clean and a human records fresh approval.
