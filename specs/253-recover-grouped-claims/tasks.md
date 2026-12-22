# Tasks: Recover failed grouped review claims

**Input**: Design documents from `specs/253-recover-grouped-claims/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Required. This is a bug. T001 is the mandatory failing reproducer;
every later task writes its tests first in the same commit.

**Check (all tasks)**: the CI *Harness checks* job runs
`python3 -m unittest discover -s tooling/tests -v` (`.github/workflows/ci.yml`).
Each task names the focused subset to run before pushing. Tests patch every
GitHub read and write; no task dispatches a workflow or touches a live PR.

**Existing tests (all tasks)**: In the same commit, each task updates every
existing test, shared helper and fixture its change reaches (direct callers,
helpers such as `published()` and `claimed()`, `main()` tests and replay
fixtures) so its named check passes. Supply the new inputs or expected
outcome without weakening what the test asserts.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story from spec.md (US1, US2, US3)

## Path Conventions

Repository automation: `tooling/ci/` (code), `tooling/tests/` (tests),
`docs/` (operator guide).

## Phase 1: Reproduce

**Purpose**: Pin the demonstrated defect offline before changing behavior (FR-007).

- [X] T001 Add a failing reproducer to tooling/tests/test_triage_decisions.py: a 30-entry claim where the REST timeline lacks the post-claim acquisition that the independent history shows (incident shape, quickstart scenario 2), and one where REST lacks a second post-claim acquisition (scenario 4, accepted by today's start count). Assert that `validate_group(..., lock_events=...)` raises a refusal whose text starts with `Grouped decision preparation: lock_disagrees` in both cases.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py`. Expected failure: both new tests error with `TypeError` because `validate_group` has no `lock_events` input; all other tests pass. T004 restores green with the same command.

## Phase 2: Foundational

**Purpose**: Shared status and lock-sequence primitives for all stories.

- [X] T002 Add `GroupRefusal(ValueError)` and the one-line status format in tooling/ci/triage_sweep.py ([data-model.md](data-model.md) `GroupRefusal.stage`, `GroupRefusal.code`, `GroupRefusal.actor`, `GroupRefusal.action`; [grouped-status contract](contracts/grouped-status.md)). Make `main()` print a `GroupRefusal` as one `::error::` line and exit 1. Tests first in tooling/tests/test_triage_decisions.py: the line format, rejecting unknown codes and stages, and no login, comment body or code (`Claim.code`) in any line.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes except T001's tests.
- [X] T003 Add the claim lock-sequence reader and comparison in tooling/ci/triage_sweep.py per the [lock-sequence contract](contracts/lock-sequence.md): a GraphQL query for labeled and unlabeled events through `_pr_nodes` with head binding, cursor guards and a 10-page cap; REST normalization from the verified timeline; and stage-specific classification ([data-model.md](data-model.md) `LockEvent.kind`, `LockEvent.id`, `LockEvent.at`, `LockEvent.source`, `Claim.claimed_at`). Tests first in tooling/tests/test_triage_decisions.py: equal and different sequences, a boundary event at `claimed_at`, repeated or missing IDs, same-second events, reordered times, page cap and each stage's outcomes.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes except T001's tests.

**Checkpoint**: Primitives ready; no behavior has changed yet.

## Phase 3: User Story 1 - Trust only the current round (Priority: P1) 🎯 MVP

**Goal**: Preparation, publication and selection act only on proven lock evidence for this claim.

**Independent Test**: Quickstart scenarios 1–5 and 7 pass offline.

- [X] T004 [US1] Make `validate_group` in tooling/ci/triage_sweep.py require the T003 preparation/publication outcome in place of the REST start count, raising `GroupRefusal` with `lock_*` codes. Have `validate_live_decisions` load the independent lock events and pass them through (`lock_events`), and bind `Claim.locator` ([data-model.md](data-model.md)) as today. Update existing `validate_group` tests in tooling/tests/test_triage_decisions.py to supply both histories, and update the existing grouped `sweep.main()` tests run with `--prepare-group` or `--verify-decisions` to supply the independent lock events. Add scenarios 1 (one-entry and 30-entry controls), 3 and 5.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes, including T001.
- [X] T005 [US1] In the no-claim branch of `grouped_decision` in tooling/ci/triage_sweep.py, apply the T003 selection outcome before claiming. On `lock_disagrees`, `lock_held` or `lock_incomplete`, leave the index and response untouched and add one status line to the sweep's per-PR row and log, without failing the job. Supply the loader from `_main`. Tests first in tooling/tests/test_triage_decisions.py (scenario 7). Update the existing sweep `main()` tests there that select a grouped response, the direct `grouped_decision` callers and the `claimed()` helper, and give the `decision_actions` replay fixture in tooling/tests/test_sweep_replay.py agreeing lock histories.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` and `python3 -m unittest discover -s tooling/tests -p test_sweep_replay.py` pass.

**Checkpoint**: The incident shape and a hidden second acquisition are refused with a precise reason.

## Phase 4: User Story 2 - Know why an action stopped (Priority: P1)

**Goal**: Every grouped refusal names its first failed check, next actor and action.

**Independent Test**: Quickstart scenario 6 passes offline.

- [X] T006 [US2] Record why `View.choose` returns nothing in tooling/ci/triage_decisions.py (`selection_missing`, `selection_ambiguous`, `selection_changed`, `claim_mismatch` including inconsistent `Claim.issued` ([data-model.md](data-model.md)), `response_mismatch`). In tooling/ci/triage_sweep.py, for rounds with a decision ID only, make `validate_group` and `validate_live_decisions` raise one `GroupRefusal` per [contract](contracts/grouped-status.md) code in evaluation order, including `original_unverified`, `checkout_changed`, `threads_changed` and `outputs_invalid`, at stage `preparation` or `publication`. `validate_group` and `grouped_decision` keep raising `HistoryIncomplete` and `PermissionUnavailable`. For grouped preparation and publication, `main()` prints those as one grouped line (`history_incomplete` or `authority_unavailable`) whose action is the existing review-history message. Inline-only validation is unchanged. In the sweep, when an authorized response attempt is refused at selection, add that stage's line with the recorded `View.choose` reason to the per-PR row and log, without failing the job; existing history and permission rows stay unchanged. Tests first in tooling/tests/test_triage_decisions.py: each check failing alone gives its code; several failing give only the first; inline-only errors are unchanged; a refused authorized response yields one selection line, and no line appears without a response attempt; no line contains sensitive content. Update the grouped `main()` tests that expect a raised `ValueError` to expect exit 1 and the line.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes.

**Checkpoint**: Refusals are diagnosable from one line.

## Phase 5: User Story 3 - Request a fresh decision safely (Priority: P1)

**Goal**: An expired claim whose round provably stopped before publication gets exactly one fresh index; everything else waits or names the reset.

**Independent Test**: Quickstart scenarios 8–14 pass offline.

- [X] T007 [US3] Add run evidence in tooling/ci/triage_sweep.py: for each #N triage run created at or after `Claim.claimed_at`, list every attempt's jobs, require the listing to be complete, and classify the run ([data-model.md](data-model.md) `RunEvidence.id`, `RunEvidence.status`, `RunEvidence.conclusion`, `RunEvidence.run_attempt`, `RunEvidence.created_at`, `RunEvidence.grouped`, `RunEvidence.publication`, `RunEvidence.complete`; research R3). Tests first in tooling/tests/test_triage_decisions.py: binding step ran or skipped, `safe_outputs` skipped, succeeded or started in any attempt, multiple attempts, runs before the claim or for another PR excluded, and incomplete listings.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes.
- [X] T008 [US3] Replace the claim-branch rotation in `grouped_decision` in tooling/ci/triage_sweep.py with the [recovery rules](contracts/recovery-rules.md), producing a [data-model.md](data-model.md) `RecoveryOutcome`. Rows 1–11 cover the scan for trusted triage replies citing the claimed response, rereading the live index before the single refresh, and the status line in the sweep row, naming the next actor and the recheck time for `waiting`, without failing the job. Never dispatch, retry or unlock. Tests first in tooling/tests/test_triage_decisions.py: scenarios 8–14, including Q3's head, response and access changes, a grouped run that succeeded without publishing, a completed round, and an index deleted by a maintainer. Update `test_claim_is_persisted_before_dispatch_and_never_redispatched`, `test_active_run_prevents_retirement_even_after_a_changed_selection` and `test_claim_is_invalidated_by_partial_publication_and_cannot_fall_back` to the new outcomes.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` and `python3 -m unittest discover -s tooling/tests -p test_sweep_replay.py` pass.

**Checkpoint**: Recovery is safe, single-use and explained.

## Phase 6: Polish

- [X] T009 Update the grouped-decision guidance in docs/process.md: what a status line means, when to wait, the manual reset (confirm the round published nothing, then delete the **Review decisions** comment), that posted replies remain the record, and answering the refreshed index (FR-007, SC-004).
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks) passes; manually, each code in the [status contract](contracts/grouped-status.md) maps to one documented action.

## Phase 7: Cross-cutting review revision (PR #266 findings, Q18–Q20)

**Goal**: Keep every failed claim (no automatic retirement, Q18), block rotation on unknown runs whose publisher ran (Q19), report an unreadable original at selection (Q20), and close E6–E8. Tasks T001–T009 stay as delivered; where this phase changes their outcome, it says so.

**Independent Test**: Quickstart scenarios 9–20 pass offline.

- [X] T010 [US2] Update the status table in tooling/ci/triage_sweep.py to the [status contract](contracts/grouped-status.md): add `index_unreadable` and `reset_required` (stage `recovery`, actor `maintainer`, contract actions), and allow `original_unverified` at stage `selection` with its selection action, keeping the existing action at preparation and publication. Tests first in tooling/tests/test_triage_decisions.py (`GroupStatusTest`): the exact line for each new or changed code and stage, and no line carrying a login, comment text, code or token.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes.
- [X] T011 [US1] Stop the grouped lock-history read before an eleventh request (E7, [lock-sequence contract](contracts/lock-sequence.md)): give `_pr_nodes` in tooling/ci/triage_sweep.py an optional page limit, used only by `fetch_lock_events`, that raises `HistoryIncomplete` when the last allowed page still reports more, before requesting another page. Routine readers keep their paging. Tests first in tooling/tests/test_triage_decisions.py (quickstart 16): a tenth page reporting more makes exactly ten requests and yields `lock_incomplete` at selection and preparation; ten pages that end are read in full.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` and `python3 -m unittest discover -s tooling/tests -p test_sweep_replay.py` pass.
- [X] T012 [US2] In `grouped_decision` in tooling/ci/triage_sweep.py, evaluate a claimed index before choosing a response or looking up its original (E8, plan step 5). On an unclaimed index, a lookup that fails or returns malformed data stops selection with `original_unverified` at stage `selection`: no claim, no write, one line in the sweep row and log, job not failed. A verified edited or hidden original stays `selection_missing`. Tests first in tooling/tests/test_triage_decisions.py (quickstart 10 and 20): a claimed index never calls the original lookup, even when it would fail; a failing or malformed lookup on the unclaimed path gives that line and no claim or dispatch.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` passes.
- [X] T013 [US3] Replace the claim evaluation in tooling/ci/triage_sweep.py with the revised [recovery rules](contracts/recovery-rules.md) rows 1–12 and the [data-model.md](data-model.md) `RecoveryOutcome`. Remove `rotate_recovered` and its write, and remove the `recovered` status from the status table: an expired failed claim with no other blocker is `reset_required` with no write (Q18, E1, E3, E4, E5, E9). Before the completed-round check, block as `publication_possible` when a run of unknown kind ran `safe_outputs` in any attempt, success included (row 4, Q19, E2). Before a completed-round rotation, reread the live index: rotate when unchanged, skip a verified replacement with no write and no line, and report `index_unreadable` with no write when the reread fails or is malformed (E6). This changes T008's outcome for scenario 9. Tests first in tooling/tests/test_triage_decisions.py (quickstart 9, 10, 12, 13, 17–19): `recovered` is rejected as an unknown status; a failed claim after expiry is kept with `reset_required`; a failed grouped run for an older locator and an inline round's lock pair never retire a claim; an unknown run whose publisher succeeded blocks a completed rotation, and one whose publisher never ran does not; the three reread outcomes. Update `test_failed_round_waits_then_recovers_once_with_a_fresh_code`, `test_recovery_rechecks_the_live_index_before_its_one_write` and `test_recovery_ignores_changes_by_others` to the new outcomes.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` and `python3 -m unittest discover -s tooling/tests -p test_sweep_replay.py` pass.
- [X] T014 Update the grouped-decision guidance in docs/process.md: the sweep never retires a failed claim, so after the three-hour window `reset_required` and the other recovery codes name the manual reset; link #267 for automatic recovery; describe `index_unreadable`, `original_unverified` at selection, and runs of unknown kind blocking rotation; remove the *Recovered* guidance (FR-007, SC-004).
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks) passes; manually, each code in the [status contract](contracts/grouped-status.md) maps to one documented action.

**Checkpoint**: No failed claim is retired by the sweep; every stopped claim has one line and a safe next action.

## Phase 8: Completed rounds without a claimed-index write (Q23, E5009900275)

**Goal**: Never rewrite a claimed index. A completed grouped round keeps its claim, makes no index read-back or write and reports `rotation_unproven` with the manual step ([research.md R11](research.md#completed-round-index-write)). T013's completed-round rotation and reread are replaced; its other rows stay as delivered.

**Independent Test**: Quickstart scenarios 12, 13 and 17 pass offline, and no claimed-index outcome issues a `PATCH` or `POST` to the index.

- [ ] T015 [US3] In tooling/ci/triage_sweep.py, make recovery-rules row 5 `blocked(rotation_unproven)` with no write: replace `index_unreadable` with `rotation_unproven` in the status table (stage `recovery`, actor `maintainer`, the [status contract](contracts/grouped-status.md) action), remove the live-index reread (`fetch_index_comment`) and the claim-branch `view.rotate(True)`, so every claimed outcome returns before `refresh_index`. Failed-claim rows and the dispatch path's claim write to an unclaimed index stay unchanged. Tests first in tooling/tests/test_triage_decisions.py (quickstart 12, 13 and 17): a completed round keeps the claim, reports exactly `Grouped decision recovery: rotation_unproven. Next: maintainer. <contract action>` and makes zero index writes and no index read-back, including on a repeated sweep and after a person edited the index; after the index is deleted the next sweep posts one fresh index and the old response is not selectable; `index_unreadable` is rejected as an unknown code. Update the existing completed-round, reread and status-table tests (including `test_completed_round_rereads_the_live_index_before_its_one_write` and `test_completed_round_still_rotates_at_once`) to these outcomes, and any `fetch_index_comment` patches that no longer apply.
  Check: `python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py` and `python3 -m unittest discover -s tooling/tests -p test_sweep_replay.py` pass.
- [ ] T016 Update the grouped-decision guidance in docs/process.md: a completed grouped round reports `rotation_unproven` and keeps its claim; the manual step is to confirm the round's replies, then delete the **Review decisions** comment so the next sweep posts a fresh one; remove the reread and `index_unreadable` guidance; keep #267 as the home of automatic recovery (FR-007, SC-004).
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks) passes; manually, each code in the [status contract](contracts/grouped-status.md) maps to one documented action.

**Checkpoint**: The sweep writes no claimed index; every completed or failed claim has one line naming the manual reset.

## Dependencies & Execution Order

- T001 → T002 → T003 → T004 → T005 → T006 → T007 → T008 → T009.
- T009 → T010 → T011 → T012 → T013 → T014. T012 restructures `grouped_decision` before T013 changes its claim branch; T014 documents T010–T013.
- T014 → T015 → T016. T015 changes T013's row 5; T016 documents T015.
- Every code task edits tooling/ci/triage_sweep.py and tooling/tests/test_triage_decisions.py, so none runs in parallel.
- US2 (T006) and US3 (T007–T008) need T002 and T003; US3's rows 1 and 9 also use T004's lock checks.

## Parallel Example

None: all tasks share the two modules and their test file. T009 is documentation only, but it describes behavior that T008 delivers, so it follows T008.

## Implementation Strategy

1. **MVP (US1)**: T001–T005. Grouped actions refuse unproven lock history precisely.
2. **US2**: T006. Every refusal is diagnosable.
3. **US3**: T007–T008. Proven-safe recovery and explicit reset guidance.
4. **Polish**: T009.
5. **Review revision**: T010–T014. Q18–Q20 and findings E1–E9 ([research.md](research.md#pr-266-review-findings)).
6. **Completed-round write**: T015–T016. Q23 and finding E5009900275 ([research.md R11](research.md#completed-round-index-write)).

Record observed check results and any evidence in ledger history
(`gates.py log`) or the pull request, never in this file.
