# Tasks: Promote eligible cloud drafts

Use the [plan](plan.md), [state model](data-model.md), [contract](contracts/readiness.md)
and [quickstart](quickstart.md). Paths are repository-relative. Each task
is one green push after approval: write the failing case first, implement,
run the indicated check, then tick only that task. Use fake GitHub responses,
not live writes. Record observed results in ledger history or on the PR.

## Phase 1: Setup

- [X] T001 Test then implement the trusted policy reader in `tooling/ci/readiness.py` and `tooling/tests/test_readiness.py` with `.github/sdd-readiness.json` and separate `sdd:hold-ready` and `sdd:ready-tracked` labels in `tooling/repo/labels.txt` (FR-002/004/006). Enforce `data-model.md`: `Authority.policy`. Do not connect a writer.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) accepts the shipped default and distinct labels, and rejects unknown, missing or malformed policy for automation.

## Phase 2: Foundations

- [X] T002 Test then implement paginated candidate and authority reads in `tooling/tests/test_readiness.py` and `tooling/ci/readiness_github.py` using `ci_recovery_github.GitHub.feature`, `ci_recovery.implementing_agent` and live access checks (FR-001–003). Enforce `data-model.md`: `Candidate.pr`, `Candidate.head`, `Authority.author`, `Authority.writer`, `Authority.session`, `Evidence.design`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) accepts both eligible author types and session start before the final push; rejects forged identity, forks, unsupported refs, multiple owners, open questions, incomplete work, active authors and truncated pages.
- [X] T003 Test then resolve live mandatory checks with `ci_recovery.expected_checks` and trusted Actions jobs in `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-003). Enforce `data-model.md`: `Evidence.check`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) requires successful draft gates and exact-head required jobs, rejects unknown providers, changed gate sources, old attempts, wrong bases, skipped or absent results and ignores advisory and post-ready work.

## Phase 3: US1 — Start review without a click (P1)

Goal: demonstrate the eligible transition with a fake writer, independently
of workflow activation. Reject any unsupported evidence.

- [X] T004 [US1] Test then implement the pure decision and guarded operation in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-001–003/006; SC-001/002). Require affirmative hold clearance and a reserved attempt as inputs. Recheck all eligibility and the relay actor before the call; reconcile actual state and return a maintainer alert on conflict. Enforce `data-model.md`: `Authority.writer`, `Reservation.result`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) records one fake ready write in either completion order, none for already-ready or closed PRs or any detected pre-call change. An in-flight push or hold yields actual state and head, an alert and no retry, reversal, downstream dispatch or verification claim.

## Phase 4: US2 — Keep control of a draft (P1)

Goal: replay human actions independently of check outcomes and pushes.

- [X] T005 [US2] Test then implement independent label and conversion holds, verified maintainer release and ordered history comparisons before and after the call in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-003/004; SC-002). Enforce `data-model.md`: `Draft.creation`, `Draft.returnEvent`, `Draft.round`, `Draft.holds`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) distinguishes creation and two same-SHA returns, blocks uncertain history and unauthorized removal, and detects a hold added and removed during the call. Only human readiness ends a conversion hold, even after a push or timeout.

## Phase 5: US3 — Recover safely (P1)

Goal: simulate uncertain and forbidden changes; inspect the resulting
revision, reason, actor and action without posting real comments.

- [X] T006 [US3] Test then implement bot tracking label reservation before comment creation, history and ownership validation, per-round records, operation readback and bounded reconciliation in `tooling/ci/readiness_github.py`, `tooling/ci/readiness.py` and `tooling/tests/test_readiness.py` (FR-005/006; SC-001/002). Enforce `data-model.md`: `Tracking.labelEvent`, `Tracking.comment`, `Reservation.key`, `Reservation.attempt`, `Reservation.result`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) verifies label-first order; restart in the gap, deletion, relabeling, spoofed or conflicting edits require manual recovery without recreation or budget reset. Replay overlap, lost success, refusal, dispute and subsequent conversion; expect at most one transition, no repeated denial or disputed write, and no replacement record or attempt reset.
- [X] T007 [US3] Test then extend `tooling/ci/notify.py` and `tooling/ci/status_block.py` with optional handoff rendering and safe in-place updates in `tooling/tests/test_pr_state.py` (FR-005; SC-002/004). Keep old callers working. Preserve human text, gate details and only same-head, same-round observations across refreshes; discard stale data and fall back to the check summary when posting is unsafe.
  Check: `python3 -m unittest tooling.tests.test_pr_state tooling.tests.test_gates.NotifyTest tooling.tests.test_sweep_replay -v` (quickstart) shows state, revision, next actor/action first, one reasoned notice, actual state and maintainer alert on dispute, no bypass reminder, no overwrites on ambiguous ownership or concurrent edits and unchanged assessment output.

## Phase 6: US4 — Verify the handoff (P1)

Goal: simulate manual and automatic readiness with no push and verify
each downstream start independently.

- [X] T008 [US4] Test then implement exact-round evidence, independent start rows, clock and recovery in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py`, `tooling/ci/status_block.py` and `tooling/tests/test_readiness.py` (FR-007/008; SC-003). Accept independently verified CI evidence as input. Enforce `data-model.md`: `Handoff.event`, `Start.kind`, `Start.proof`, `Start.state`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) distinguishes actual review and full validation work from requests, disputed handoffs, earlier rounds, draft-only or skipped jobs; verifies immediate suppression, 299/300 seconds, delayed recheck, late evidence and started-but-failed work.
- [X] T009 [US4] Test then bind full CI dispatch receipts to T006 reservations in `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-007–009; SC-003/004). Independently verify run ID, PR, revision, ready event, latest attempt and actual jobs before supplying T008 evidence. Enforce `data-model.md`: `Reservation.key`, `Handoff.event`, `Dispatch.runId`, `Dispatch.attempt`, `Start.proof`.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) dispatches existing full CI once for an undisputed no-push handoff; none on equivalent queued work, ambiguity, dispute or workflow/head change. Reject competing same-SHA runs, wrong PR/round, mixed attempts, queued jobs and receipt alone. Lost receipts, timeout and restart never cause redispatch or a guessed start.

## Phase 7: Integration and operator guidance

- [X] T010 Test then connect `tooling/ci/readiness_github.py` to the trusted serialized step in `.github/workflows/sdd-triage-sweep.yml` and coordinate `.github/workflows/sdd-gates.yml`, `tooling/ci/notify.py` and `tooling/ci/status_block.py` in the same push. Cover the event and fallback matrix in `tooling/tests/test_readiness.py`, `tooling/tests/test_sweep_replay.py` and `tooling/tests/test_pr_state.py` (FR-001–009; SC-001–004).
  Check: run `python3 -m unittest tooling.tests.test_readiness -v` and `python3 -m unittest tooling.tests.test_pr_state tooling.tests.test_gates.NotifyTest tooling.tests.test_sweep_replay -v` (quickstart) and `python3 tooling/ci/check_action_pins.py` (Harness checks). Expect one writer and notice owner, default-branch-only relay use, bounded reads, read-only fork guidance, manual fallback when disabled, no extra permissions, cross-event loops, queue changes or regression to ordinary triage, local and assessment behavior. CI workflow lint must pass.
- [X] T011 Document capability and dispatch receipt verification, supported policy, both holds, tracking label, dispute and missing-record recovery, missing starts, rollback and human merge in `docs/setup.md`, `docs/process.md` and the cloud guidance in `tooling/speckit/extensions/agentic/commands/speckit.agentic.pr.md` (FR-002/005/008/009). Leave generated copies to sync.
  Check: manually walk the quickstart matrix against all three sources. Expect no routine click for eligible drafts, a precise manual path otherwise, separate starts and no implied approval. Confirm local instructions unchanged; run `python3 -m unittest discover -s tooling/tests -v` with CI fixtures (Harness checks) and expect no regressions.

## Dependencies and implementation strategy

T001 → T002 → T003 → US1 → US2 → US3 → US4 → T010 → T011.
US1 is the offline minimum demonstration, not a deployable partial writer.
Do not wire any workflow until all four stories work together. No `[P]`
pushes: the adapter, status code and fixtures overlap. Within a story,
independent scenarios can be prepared together (US1 completion orders,
US2 hold types, US3 lost/denied responses, US4 three missing-start cases).
No task authorizes rollout, live testing, approval or merge.
After renewed approval, implement Phase 9 in task-ID order; it updates the
verified hold, uncertainty, status and start evidence without enabling any
live promotion or changing permissions.

## Phase 8: Convergence

- [X] T012 Test then distinguish a proven pre-call abort from an interrupted ready attempt in `tooling/ci/readiness_github.py` and `tooling/ci/readiness.py` per FR-003/004/006 and US2/AC3 (partial). Do not strand an unchanged head behind a reservation when the uninterrupted writer knows no request was sent. Preserve consumed attempts, disputes and human returns.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` with a hold or pending check introduced after reservation. Expect no stale call, accurate held/waiting status, then exactly one fresh promotion after verified release or completion; crashes, ambiguous writes and damaged records must not authorize another call.
- [X] T013 Test then recognize verified permission denials through the actual nonzero `gh` transport path in `tooling/ci/readiness_github.py` per FR-005/006 and US3/AC1 (partial). Keep ambiguous failures uncertain, reconcile live state first and never expose raw diagnostics.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` with synthetic subprocess failures including a structured GraphQL refusal, an ambiguous failure and a lost response after success. Expect a single call, the precise manual Ready for review step for a denied unchanged draft, and no retry or misleading prompt on replay.
- [X] T014 Test then surface confirmed skipped work within a completed current run in `tooling/ci/readiness_github.py` per FR-007/008 and SC-003 (partial). Distinguish explicit suppression of required jobs or steps from queued or incomplete evidence and from work that started but failed.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` with skipped review, ready gates and receipt-bound CI work before 300 seconds. Expect immediate recovery only for the affected row, pending for queued work, no stale proof or redispatch, and independent updates on late evidence.
- [X] T015 Test then separate observation of an undisputed ready handoff from active-work restrictions in `tooling/ci/readiness_github.py` per FR-005/007/008 and US4/AC2 (partial). Do not let a pending author request or triage run hide independent starts on an already verified cloud feature. Preserve eligibility and attribution checks for writes.
  Check: `python3 -m unittest tooling.tests.test_readiness tooling.tests.test_pr_state tooling.tests.test_sweep_replay -v` with manual readiness or a replay during active work. Expect three current start rows and timely recovery, no unsafe dispatch or promotion, no duplicate notice and no observations attributed to unrelated or disputed revisions.

## Phase 9: Review-driven design revisions

These tasks are new work from the maintainer's consolidated review decisions.
They refine behavior beyond the completed baseline and remain unchecked
until renewed human implementation approval.

### US2 — Keep control of a draft (P1)

- [X] T016 [US2] Test then pass the existing `SDD_MAINTAINERS` variable to the `Refresh the status block` step in `.github/workflows/sdd-gates.yml` and add variable-only maintainer coverage in `tooling/tests/test_auto_continue.py` and `tooling/tests/test_pr_state.py` (FR-004/005; SC-002/004). Enforce `data-model.md`: `Authority.maintainers` and `Draft.holds`. Keep notification and status-refresh identity handling consistent; do not change the variable value or permissions.
  Check: `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_pr_state -v` (Harness checks) confirms the existing variable reaches status refresh and a maintainer present only in that variable can release the temporary hold without losing the verified notice.

### US3 — Recover when promotion is unavailable (P1)

- [X] T017 [US3] Test then restrict uncertain ready reconciliation in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-003/006; SC-001/002). Enforce `data-model.md`: `Reservation.writer`, `Reservation.history`, `Reservation.result`, `Draft.round`, `Draft.history` and `Handoff.event`. Confirm only when the original writer matches the ready actor, the exact head and round match, and complete verified history rules out intervening pushes, holds (including removed holds) and conversions; otherwise require manual reconciliation with no retry, reversal, dispatch or verified-start claim.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) confirms the matching actor and complete unchanged history; mismatched actor/head/round, missing pages, a push, added-then-removed hold or conversion remains manual and triggers no downstream work.
- [X] T018 [US3] Test then change the automation-off manual reminder in `tooling/ci/notify.py` and `tooling/tests/test_gates.py` (FR-004/005; SC-002/004). Enforce `data-model.md`: `Draft.holds` and `Tracking.labelEvent` remain independent of reminder eligibility. Suppress for a hold only while the temporary hold label is currently present; its removal restores the reminder unless verified tracking history independently prevents a duplicate. Neither case releases a human return-to-draft hold or authorizes promotion.
  Check: `python3 -m unittest tooling.tests.test_gates.NotifyTest -v` (quickstart) verifies current hold, removed hold, valid tracking duplicate prevention and returned-to-draft cases, with no reminder that asks a person to bypass a current hold.

### US4 — Verify the handoff (P1)

- [X] T019 [US4] Test then verify post-ready SDD-gates review events, uniquely bound recovery dispatches and qualifying reruns in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-007/008; SC-003). Enforce `data-model.md`: `GateRecovery.receipt`, `Handoff.event`, `Start.proof` and `Start.state`. Verify workflow, PR, head, round, current attempt and actual jobs; count a rerun only when that attempt started after readiness. Keep the independent full-CI `Dispatch.runId` receipt requirement and leave ambiguous associations missing.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) counts a verified review-triggered run, exact recovery receipt and post-ready rerun attempt; rejects wrong workflow/PR/head/round, pre-ready attempts, missing jobs and ambiguous receipts without substituting a SHA/time match.
