# Tasks: Promote eligible cloud drafts

Use the [plan](plan.md), [state model](data-model.md), [contract](contracts/readiness.md)
and [quickstart](quickstart.md). Paths are repository-relative. Each task
is one green push after approval: write the failing case first, implement,
run the indicated check, then tick only that task. Use fake GitHub responses,
not live writes. Record observed results in ledger history or on the PR.

## Phase 1: Setup

- [ ] T001 Define and test the trusted `auto`/`manual` policy reader in `tooling/ci/readiness.py` and `tooling/tests/test_readiness.py` with the shipped `.github/sdd-readiness.json` and `sdd:hold-ready` in `tooling/repo/labels.txt` (FR-002/004). Do not connect a writer.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) accepts the shipped default and label, and rejects unknown, missing or malformed policy for automation.

## Phase 2: Foundations

- [ ] T002 Test then implement paginated candidate and authority reads in `tooling/tests/test_readiness.py` and `tooling/ci/readiness_github.py` using `ci_recovery_github.GitHub.feature`, `ci_recovery.implementing_agent` and live access checks (FR-001–003; `data-model.md` Candidate.head SHA, Authority.author and Authority.latest attributable Copilot run).
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) accepts both eligible author types and session start before the final push; rejects forged identity, forks, unsupported refs, multiple owners, open questions, incomplete work, active authors and truncated pages.
- [ ] T003 Test then resolve live mandatory checks with `ci_recovery.expected_checks` and trusted Actions jobs in `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-003; `data-model.md` Pre-ready evidence.workflow ID, latest attempt, job and outcome).
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) requires successful draft gates and exact-head required jobs, rejects unknown providers, changed gate sources, old attempts, wrong bases, skipped or absent results and ignores advisory and post-ready work.

## Phase 3: US1 — Start review without a click (P1)

Goal: demonstrate the eligible transition with a fake writer, independently
of workflow activation. Reject any unsupported evidence.

- [ ] T004 [US1] Test then implement the pure decision and guarded operation in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-001–003/006; SC-001). Require affirmative hold clearance and a reserved attempt as inputs; re-read all eligibility and the relay actor before the mutation and reconcile the live PR afterwards.
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) records one fake ready write in either completion order, none for already-ready or closed PRs, changed policy, actor, head or approval, and no certification of an in-flight push.

## Phase 4: US2 — Keep control of a draft (P1)

Goal: replay human actions independently of check outcomes and pushes.

- [ ] T005 [US2] Test then implement independent label and conversion holds, verified maintainer release and last-moment history checks in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` (FR-004; SC-002; `data-model.md` Draft round.event ID, actor IDs and current labels).
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) blocks new holds, uncertain history, unauthorized removal and returns across pushes and retries; only human readiness ends a conversion hold.

## Phase 5: US3 — Recover safely (P1)

Goal: simulate uncertain and forbidden changes; inspect the resulting
revision, reason, actor and action without posting real comments.

- [ ] T006 [US3] Test then implement one bot-owned round record, reservation readback, denial stop and bounded reconciliation in `tooling/ci/readiness_github.py`, `tooling/ci/readiness.py` and `tooling/tests/test_readiness.py` (FR-005/006; SC-001/002; `data-model.md` Reservation.operation, attempt, originating sweep run and result).
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) replays overlapping events, lost success, refusal, restart, ambiguous receipts, spoofed comments and subsequent conversion; at most one transition, no repeat denial and at most one verified transient retry.
- [ ] T007 [US3] Test then extend `tooling/ci/notify.py` and `tooling/ci/status_block.py` with optional handoff rendering and safe in-place updates in `tooling/tests/test_pr_state.py` (FR-005; SC-002/004). Keep old callers working. Preserve human text, gate details and same-head observations across refreshes; discard stale data and fall back to the check summary when posting is unsafe.
  Check: `python3 -m unittest tooling.tests.test_pr_state tooling.tests.test_gates.NotifyTest tooling.tests.test_sweep_replay -v` (quickstart) shows state, revision, next actor/action first, one reasoned notice, no bypass reminder, no overwrites on ambiguous ownership or concurrent edits and unchanged assessment output.

## Phase 6: US4 — Verify the handoff (P1)

Goal: simulate manual and automatic readiness with no push and verify
each downstream start independently.

- [ ] T008 [US4] Test then implement exact-round evidence, independent start rows, clock and recovery in `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py`, `tooling/ci/status_block.py` and `tooling/tests/test_readiness.py` (FR-007/008; SC-003; `data-model.md` Handoff.ready event ID, time and head, Start observation.kind, attempt/job, timestamp and state).
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) distinguishes actual review and full validation work from requests, earlier rounds, draft-only or skipped jobs; verifies immediate suppression, 299/300 seconds, delayed recheck, late evidence and started-but-failed work.
- [ ] T009 [US4] Test then add targeted full CI dispatch and readback in `tooling/ci/readiness_github.py` and `tooling/tests/test_readiness.py` using T006 reservations and T008 evidence (FR-007–009; SC-003/004).
  Check: `python3 -m unittest tooling.tests.test_readiness -v` (quickstart) dispatches only existing full CI once for a verified no-push handoff; no dispatch on equivalent queued work, ambiguous targets or changed workflow/head; no false start from a receipt or duplicate after a lost response.

## Phase 7: Integration and operator guidance

- [ ] T010 Test then connect `tooling/ci/readiness_github.py` to the trusted serialized step in `.github/workflows/sdd-triage-sweep.yml` and coordinate `.github/workflows/sdd-gates.yml`, `tooling/ci/notify.py` and `tooling/ci/status_block.py` in the same push. Cover the event and fallback matrix in `tooling/tests/test_readiness.py`, `tooling/tests/test_sweep_replay.py` and `tooling/tests/test_pr_state.py` (FR-001–009; SC-001–004).
  Check: run `python3 -m unittest tooling.tests.test_readiness -v` and `python3 -m unittest tooling.tests.test_pr_state tooling.tests.test_gates.NotifyTest tooling.tests.test_sweep_replay -v` (quickstart) and `python3 tooling/ci/check_action_pins.py` (Harness checks). Expect one writer and notice owner, default-branch-only relay use, bounded reads, read-only fork guidance, manual fallback when disabled, no extra permissions, cross-event loops, queue changes or regression to ordinary triage, local and assessment behavior. CI workflow lint must pass.
- [ ] T011 Document capability verification, supported policy, both holds, missing-start recovery, rollback and human merge in `docs/setup.md`, `docs/process.md` and the cloud guidance in `tooling/speckit/extensions/agentic/commands/speckit.agentic.pr.md` (FR-002/005/008/009). Leave generated copies to sync.
  Check: manually walk the quickstart matrix against all three sources. Expect no routine click for eligible drafts, a precise manual path otherwise, separate starts and no implied approval. Confirm local instructions unchanged; run `python3 -m unittest discover -s tooling/tests -v` with CI fixtures (Harness checks) and expect no regressions.

## Dependencies and implementation strategy

T001 → T002 → T003 → US1 → US2 → US3 → US4 → T010 → T011.
US1 is the offline minimum demonstration, not a deployable partial writer.
Do not wire any workflow until all four stories work together. No `[P]`
pushes: the adapter, status code and fixtures overlap. Within a story,
independent scenarios can be prepared together (US1 completion orders,
US2 hold types, US3 lost/denied responses, US4 three missing-start cases).
No task authorizes rollout, live testing, approval or merge.
