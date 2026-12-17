---
feature: 182-promote-cloud-drafts
issue: 182
awaiting: agent
clarify: passed
clarify_rounds: 3
plan: done
tasks: done
analyze: passed
analyze_passes: 3
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 3
converge_gap_passes: 0
review_rounds: 3
updated: 2026-12-17
---

# Gate ledger: 182-promote-cloud-drafts

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Don't mark a gate as passed
on the human's behalf.

| Key | Meaning |
| --- | --- |
| `awaiting` | Who must act next: `human` (open questions), `agent`, or `none` |
| `clarify` | `passed` only when a fresh clarify scan finds **no** remaining questions |
| `analyze` | `passed` only when a fresh analyze pass reports **no** unresolved findings |
| `accepted_risks` | LOW/MEDIUM analyze findings that the human explicitly accepted (listed below) |
| `approval` | The human approved the plan and tasks for implementation |
| `converge` | `/speckit-converge` reported `Converged` |
| `converge_gap_passes` | Nonconverging passes since the last explicit answer to the converge gate, across sessions |
| `review_rounds` | Rounds of automated review triage on the pull request (decisions are in the PR's triage summary comments) |

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-17 — clarify round 1: 5 question(s) posted
- 2026-12-17 — clarify round 1: 5 answered, 0 deferred (PR #225 comment 7809947355 at f48140f7: A, A, A, A, B; no implementation, activation or merge approval)
- 2026-12-17 — clarify passed after 1 round(s); fresh scan found no remaining questions; 16/16 checklist items pass
- 2026-12-17 — plan created or updated
- 2026-12-17 — tasks created or updated
- 2026-12-17 — analyze pass 1: 4 finding(s) posted as questions (I1, U1, U2, C1; HIGH). All 9 FRs and 4 SCs mapped across 11 planned pushes; no accepted risks.
- 2026-12-17 — analyze pass 1: @marvinbuss answered Q1–Q4 A/A/A/A on PR #225 comment 7810652713 at 70563b1. Reopened design gates for race handling, tracking history, dispatch proof and field citations. No implementation, activation, permission changes or merge authorized.
- 2026-12-17 — clarify passed after 1 round(s); fresh scan after analysis answers found no remaining questions. Checklist 16/16 unchanged; 28 ledger and approval tests passed.
- 2026-12-17 — plan created or updated: I1 dispute stop, U1 label-first reservation, U2 dispatch receipt and independent readback, C1 named state invariants.
- 2026-12-17 — tasks created or updated: preserved T001–T011 and their order; all 23 named fields cited by implementing tasks. Added dispute, damaged tracking and receipt replay cases.
- 2026-12-17 — analyze passed after 2 pass(es); waiting for approval. I1, U1, U2 and C1 resolved at dc04242; 9/9 requirements, 4/4 success criteria and 23/23 constrained fields covered. All 11 pushes mapped and independently verifiable; 0 unresolved findings, accepted risks or unchecked checklist items. 76 targeted harness tests passed.
- 2026-12-17 — approved for implementation by @marvinbuss (PR #225 comment 7811135297 at a2bb46a; 0 unchecked checklist items). No live promotion, activation, permission change or merge authorized.
- 2026-12-17 — implement session: T001 (Phase 1: Setup)
- 2026-12-17 — T001: readiness tests first failed on the missing module, then 6/6 passed (auto/manual, revision mismatch, invalid or redirected policy, distinct catalog labels). 59 setup, recovery, ledger and reapproval tests passed; no approval drift. Offline only; no writer connected.
- 2026-12-17 — paused after T001: Phase 1: Setup done
- 2026-12-17 — resumed: T002 after Phase 1 setup
- 2026-12-17 — implement session: T002–T003 (Phase 2: Foundations)
- 2026-12-17 — T002–T003: tests first failed on missing readers; 20 readiness tests passed, including paginated authority, activity, changed attempts, source drift and incomplete job evidence. 126 recovery, 98 status/notification/sweep and 30 gate tests passed. Offline fixtures only; no writer or permissions changed.
- 2026-12-17 — paused after T003: Phase 2: Foundations done
- 2026-12-17 — resumed: T004 after Phase 2 foundations
- 2026-12-17 — implement session: T004 (Phase 3: US1 — Start review without a click)
- 2026-12-17 — T004 at 50608a1: test-first cases reproduced missing guards, late role/target changes and a transient head conflict. All 33 readiness tests and 254 related tests passed. Offline replay: one fake write for either completion order, none on stale eligibility, and a disputed result with live state and maintainer alert on a racing hold. No workflow activation or live mutation.
- 2026-12-17 — paused after T004: Phase 3: US1 — Start review without a click (P1) done
- 2026-12-17 — resumed: T005 after Phase 3 guarded readiness
- 2026-12-17 — implement session: T005 (Phase 4: US2 — Keep control of a draft)
- 2026-12-17 — T005: offline tests reproduced ambiguous event order, mismatched removal identity and late label or return races. Replay confirmed verified label removal preserves a return hold across pushes; only human readiness releases that hold. 48 readiness, 156 recovery/gate and 98 status/notification/sweep tests passed, as did the action-pin check. No live promotion or activation.
- 2026-12-17 — paused after T005: Phase 4: US2 — Keep control of a draft (P1) done
- 2026-12-17 — resumed: T006 after Phase 4 draft holds
- 2026-12-17 — implement session: T006–T007 (Phase 5: US3 — Recover safely)
- 2026-12-17 — T006: 61 readiness and 126 recovery tests passed offline. Replayed label-first initialization, lost success, conflicting histories, overlapping reservations, timeout and denial. A racing push now blocks both observed revisions. Shared the existing recovery bot edit-history reader without changing recovery policy.
- 2026-12-17 — T007: 108 status/notification/sweep and 217 readiness/recovery/gate tests passed offline, plus the action-pin check. Fake GitHub replay changed a saved denial to held on label application and dropped the notice on conversion. Concurrent edits stop publication; fork and denied reporting use check summaries. No workflow wiring or live action.
- 2026-12-17 — paused after T007: Phase 5: US3 — Recover safely (P1) done
- 2026-12-17 — resumed: T008 after Phase 5 recovery and notices
- 2026-12-17 — implement session: T008–T009 (Phase 6: US4 — Verify the handoff)
- 2026-12-17 — T008: 69 readiness, 108 status/notification/sweep and 126 recovery tests passed offline. Replayed no-push starts, skipped work, failed executions, 299/300 seconds, late evidence, suppression and a push during timeline pagination. The shared notice renderer preserves independent job links only for the current ready event. No live writes.
- 2026-12-17 — T009: 85 readiness and 234 status/notice/sweep/recovery tests passed offline, plus the action-pin check. Synthetic no-push dispatch verified the receipt, unique PR, ready event, latest attempt and three distinct executing CI jobs. Competing runs, lost receipts, failed saves and restarts produced no duplicate or guessed starts. No workflow wiring or live dispatch.
- 2026-12-17 — paused after T009: Phase 6: US4 — Verify the handoff (P1) done
- 2026-12-17 — resumed: T010 after Phase 6 handoff verification
- 2026-12-17 — implement session: T010–T011 (Phase 7: Integration and operator guidance)
- 2026-12-17 — T010: 315 focused readiness, status, sweep, notice and recovery adapter tests passed offline. Replayed trusted and excluded wakes, repeated promotion, holds, changed head, manual readiness, unavailable receipts and disabled fallback. Pinned actionlint passed on every non-lock workflow and the pin check passed on 18 files. No live promotion, dispatch or permission changes.
- 2026-12-17 — T011: Walked the quickstart matrix against setup, process and cloud PR command source: capability and receipt checks, both holds, manual recovery, disputed writes, independent starts and human merge; workstation command unchanged. All 946 offline harness tests passed with both pinned CI fixtures. ShellCheck passed; PSScriptAnalyzer 1.24.0 reported only the existing empty catch warning. All five gh-aw workflows compiled without drift. No rollout or live tests.
- 2026-12-17 — implementation complete
- 2026-12-17 — Convergence pass 1: checked FR-001–009, SC-001–004, 14 scenarios, T001–T011, five plan decisions and principles I–VII. Appended T012–T015 for pre-call aborts, nonzero CLI refusals, skipped work and already-ready observation during activity. No design change.
- 2026-12-17 — paused in converge after pass 1: Phase 7 complete; T012–T015 require a fresh implementation session
- 2026-12-17 — resumed: T012 after convergence pass 1
- 2026-12-17 — implement session: T012–T015 (Phase 8: Convergence)
- 2026-12-17 — T012: Three failing offline replays now pass with all 99 readiness tests. A pre-call hold or check change permits a verified fresh sweep; aborting a retry preserves the first uncertain call. Crashes and damaged records stay blocked.
- 2026-12-17 — T013: Reproduced a nonzero GraphQL refusal misclassified as uncertain. All 102 offline readiness tests passed, including explicit denial, malformed output and loss after success. Replays issued no second call or raw diagnostics.
- 2026-12-17 — T014: All 105 readiness tests passed offline. At 299 seconds, confirmed skipped jobs and steps in completed current runs now surface immediate recovery for only the affected row. Queued or superseded work stays unverified; late execution updates the row without redispatch.
- 2026-12-17 — T015: Reproduced missing handoff rows during author and triage activity. All 209 readiness, PR state and sweep tests passed offline. Verified current observations and existing receipts without new dispatches, one notice, and no attribution from an active run alone.
- 2026-12-17 — implementation complete
- 2026-12-17 — converged after 2 passes; tests green. Pass 2 checked FR-001–009, SC-001–004, 14 scenarios, T001–T015, five plan decisions and principles I–VII with no remaining findings. All 959 offline harness tests, action pins, ShellCheck and actionlint passed. PSScriptAnalyzer 1.24.0 had one existing warning and no errors; five gh-aw workflows compiled without drift. No live promotion, dispatch or rollout.
- 2026-12-17 — review round 1: 2 applied, 0 rejected, 3 escalated
- 2026-12-17 — review round 2: 0 applied, 0 rejected, 1 escalated
- 2026-12-17 — review decisions reopen approved design; implementation waits for renewed approval
- 2026-12-17 — clarify passed after 2 rounds; review decisions are explicit and fresh scan found no remaining questions
- 2026-12-17 — plan and tasks updated for consolidated review decisions; T016-T019 await renewed approval
- 2026-12-17 — clarification wording refined to preserve independent tracking-history duplicate prevention; reopen design gates
- 2026-12-17 — clarify passed after 3 rounds; fresh scan after wording refinement found no remaining questions
- 2026-12-17 — revised plan and T016-T019 reviewed against final clarified spec
- 2026-12-17 — analyze passed after 3 passes; no unresolved findings, waiting for renewed approval
- 2026-12-17 — analyze passed after 3 passes; renewed implementation approval requested for the revised design
- 2026-12-17 — approved for implementation by @marvinbuss (renewed for T016–T019 at 6482f07, PR #225 comment 7818084565; no live action, rollout, permission change or merge).
- 2026-12-17 — implement session: T016–T019 (Phase 9: Review-driven design revisions)
- 2026-12-17 — T016–T019: 119 status/continuation tests, 121 reconciliation tests, 32 notification tests and 125 final readiness tests passed offline. Verified variable-only and blocked identities, no timeout retry, writer/history matching, hold removal and attempt-specific gates proof. Both workflow pin checks and actionlint passed. No live trial, permission or configuration changes.
- 2026-12-17 — implementation complete
- 2026-12-17 — T019 validation correction: GateScriptsSourceTest extracted the new dispatch step as shell because of the preceding YAML comment. Returned to Phase 9 for a comment-only fix before completing convergence. All eight supply-chain tests passed with the complete pinned fixture.
- 2026-12-17 — implementation complete: after moving the YAML comment inside the T019 step, all 16 gate-script and start tests, actionlint, pin checks and 977 offline tests passed; no workflow logic or test changes in the correction.
- 2026-12-17 — converged after 3 passes; tests green. Pass 3 checked FR-001–009, SC-001–004, 15 acceptance scenarios, T001–T019, five plan decisions and principles I–VII. All 977 offline tests passed at 403d719 with both pinned fixtures. ShellCheck, action pins and actionlint passed; PSScriptAnalyzer reported one existing warning. Five gh-aw workflows compiled without drift. No live promotion or dispatch.
- 2026-12-17 — review round 3: 5 applied, 0 rejected, 0 escalated (4 maintainer decisions verified at 8e52ca3 via T016-T019; final pre-write cloud-activity recheck added)
