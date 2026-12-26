---
feature: 253-recover-grouped-claims
issue: 253
awaiting: agent
clarify: passed
clarify_rounds: 4
plan: done
tasks: done
analyze: passed
analyze_passes: 8
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 3
converge_gap_passes: 0
review_rounds: 17
updated: 2026-12-22
---

# Gate ledger: 253-recover-grouped-claims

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

- 2026-12-21 — clarify round 1: 2 questions posted locally (P5250f46e) at f38b8dc4d3e5f25c25def7bb35de22a3dd25baff. No remote publication. Awaiting human choices on sweep trigger and status layout.
- 2026-12-21 — clarify round 1: 2 answered (P5250f46e Q1: A, Q2: A by marvinbuss, live session), 0 deferred
- 2026-12-21 — clarify round 2: 2 questions posted locally (P5b00fdcb, Q3 recovery after unrelated changes, Q4 manual reset) at edc7b60825547cf09bab94a812067b19ea7ba262. No remote publication.
- 2026-12-21 — clarify round 2: 2 answered (P5b00fdcb Q3: A, Q4: A by marvinbuss, live session form), 0 deferred
- 2026-12-21 — clarify passed after 2 round(s); fresh scan found no remaining questions
- 2026-12-21 — plan created or updated
- 2026-12-21 — tasks created or updated
- 2026-12-21 — tasks created or updated: T001 moved to a shared phase after size.py rejected the story label; expected failure clarified (TypeError). size: 9 tasks, 3 story phases, largest 2, none exceeded
- 2026-12-21 — analyze cycle started: approval reset; no prior approval prompt
- 2026-12-21 — analyze pass 1: 8 finding(s) posted as questions (P484a5108, Q5-Q12; HIGH C1 C2, MEDIUM C3 C4 I1, LOW I2 I3 U1) at 11b8d0b55ac6962ca1190d1931dfe962ab10cd79
- 2026-12-21 — analyze pass 1 answered: P484a5108 Q5-Q12 all A by marvinbuss (live session form; questions.md#answers-p484a5108); no risks accepted
- 2026-12-21 — design artifacts and tasks updated from analyze pass 1 answers (data-model, contracts, research, quickstart, tasks T004 T005 T007 T008); tasks and analyze reopened
- 2026-12-21 — tasks created or updated: T004 one- and 30-entry controls, T005 lock_incomplete, T007 RunEvidence fields, T008 RecoveryOutcome and rows 1-11; size 9 tasks, 3 story phases, largest 2, none exceeded
- 2026-12-21 — analyze cycle resumed for pass 2 after remediation; approval remains pending
- 2026-12-21 — analyze pass 2: 1 finding posted as a question (Pffdd2b72, Q13; MEDIUM C5) at 97761259480c1068d9cac91d5f43d50b083a8a60; pass-1 fixes verified
- 2026-12-21 — analyze pass 2 answered: Pffdd2b72 Q13 A by marvinbuss (live session form; questions.md#answers-pffdd2b72); no risk accepted
- 2026-12-21 — contract and task T006 updated from analyze pass 2 answer; tasks and analyze reopened
- 2026-12-21 — tasks created or updated: T006 reports refused authorized responses at selection; size unchanged (9 tasks)
- 2026-12-21 — analyze cycle resumed for pass 3 after remediation; approval remains pending
- 2026-12-21 — analyze pass 3: 1 finding posted as a question (Pc96b2fc6, Q14; MEDIUM C6) at f51bb8e13270a40f3fa81ed9ca1cdfd4600fd39d; Q13 fix verified
- 2026-12-21 — analyze pass 3 answered: Pc96b2fc6 Q14 A by marvinbuss (live session form; questions.md#answers-pc96b2fc6); no risk accepted
- 2026-12-21 — tasks T004 and T005 updated from analyze pass 3 answer; tasks and analyze reopened
- 2026-12-21 — tasks created or updated: T004 and T005 name existing main() test companions; size unchanged (9 tasks)
- 2026-12-21 — analyze cycle resumed for pass 4 after remediation; approval remains pending
- 2026-12-21 — analyze pass 4: 2 findings posted as questions (P9f935044, Q15 escalated reappearance of C6 as C7, Q16 I4; both MEDIUM) at 82827abca7813302656bc44a3e34073411fb064f
- 2026-12-21 — analyze pass 4 answered: P9f935044 Q15 A, Q16 A by marvinbuss (live session form; questions.md#answers-p9f935044); no risk accepted
- 2026-12-21 — status contract and tasks (shared Existing tests rule, T005, T006) updated from analyze pass 4 answers; tasks and analyze reopened
- 2026-12-21 — tasks created or updated: shared Existing tests rule, T005 direct callers and claimed(), T006 grouped-only scope; size unchanged (9 tasks)
- 2026-12-21 — analyze cycle resumed for pass 5 after remediation; approval remains pending
- 2026-12-21 — analyze passed after 5 pass(es); waiting for approval (clean design revision 68900ddd15bd8bb618f55142772a60cd9972169f; scan pass 5: no findings)
- 2026-12-21 — approval question Q17 posted for design revision 68900ddd15bd8bb618f55142772a60cd9972169f
- 2026-12-21 — approved for implementation by @marvinbuss (Q17 A, live session form; design revision 68900ddd15bd8bb618f55142772a60cd9972169f verified unchanged)
- 2026-12-21 — implement session: T001-T001 (Phase 1: Reproduce)
- 2026-12-21 — T001 done: test_triage_decisions 53 tests, 2 expected TypeError errors (no lock_events input), 51 others pass; test_sweep_replay 48 OK. Baseline without the new input: hidden post-claim acquisition gets the generic refusal; hidden second acquisition is accepted. T004 restores green.
- 2026-12-21 — correction to the T001 entry: 53 tests ran; the new test errored in its 2 subtests with the expected TypeError, and the other 52 tests passed
- 2026-12-21 — merged origin/main d2e215c53fd05ed933bafb19bf29131c0873075f: model and tier wording only; no change to triage jobs, binding step, safe_outputs condition, concurrency or triage modules. After merge: test_triage_decisions 53 tests, only the 2 expected T001 subtest errors; test_sweep_replay 48 OK
- 2026-12-21 — paused after T001: Phase 1: Reproduce done
- 2026-12-21 — resumed: T002-T003 (Phase 2: Foundational) on coordinator-relayed maintainer continue; branch at 10a644e contains main d2e215c; approved design unchanged except the T001 tick; local only
- 2026-12-21 — implement session: T002-T003 (Phase 2: Foundational)
- 2026-12-21 — T002 done: GroupStatusTest 4 tests red (AttributeError) before the code, green after; test_triage_decisions 57 tests with only the 2 expected T001 subtest errors; 23 status codes match the contract; test_sweep_replay 48 OK; test_gates 195 ran, 74 skipped, 1 timing failure (concurrent budget hook worker exceeded 60 s join) that passed twice on rerun (50.5 s, 57.5 s) and passes on main; it does not touch triage_sweep
- 2026-12-21 — T003 done: LockSequenceTest 5 tests red (AttributeError) before the code, green after; test_triage_decisions 62 tests with only the 2 expected T001 subtest errors; test_sweep_replay 48 OK. Incident shape (24 of 52 REST starts, post-claim acquisition only in GraphQL) gives lock_disagrees at selection, preparation and recovery; agreeing histories pass
- 2026-12-21 — Phase 2 checks: origin/main d2e215c already contained (no merge); test_gates 195 ran, 74 skipped, OK
- 2026-12-21 — paused after T003: Phase 2: Foundational done
- 2026-12-21 — resumed: T004-T005 (Phase 3: User Story 1) on coordinator-relayed continue; branch at 38593ff contains main d2e215c; approved design unchanged except T001-T003 ticks; local only
- 2026-12-21 — implement session: T004-T005 (Phase 3: User Story 1)
- 2026-12-21 — T004 done: new and updated tests red (TypeError: no lock_events input) before the code; after: test_triage_decisions 64 OK including T001 (incident shape and hidden second acquisition give preparation lock_disagrees), one- and 30-entry controls accepted with older REST omissions, lock_missing/lock_released/lock_multiple/lock_incomplete at preparation and publication; test_sweep_replay 48 OK
- 2026-12-21 — T005 done: 4 new selection tests red (TypeError: no load_lock_events) before the code; after: test_triage_decisions 68 OK (agree/none claim; latest round hidden from REST gives lock_disagrees, held gives lock_held, unreadable or unnamed gives lock_incomplete; index untouched, response stays selectable; no lock read without an eligible response or while a run is active; sweep exits 0 with one log line and a grouped summary row), test_sweep_replay 48 OK, test_gates 195 ran, 74 skipped, OK. Read-only local check: #224 REST and GraphQL agree on all 106 lock events (UNLE release ids match) and selection returns no code
- 2026-12-21 — Phase 3 checks: origin/main d2e215c already contained (no merge); suites green after T005 (decisions 68, replay 48, gates 195 with 74 skipped)
- 2026-12-21 — paused after T005: Phase 3: User Story 1 done
- 2026-12-21 — resumed: T006 (Phase 4: User Story 2) on coordinator-relayed continue; branch at 442f931 contains main d2e215c; approved design unchanged except T001-T005 ticks; local only
- 2026-12-21 — implement session: T006-T006 (Phase 4: User Story 2)
- 2026-12-21 — T006 done: new tests red before the code (View has no refusal; grouped main() still printed the old message; plain ValueError instead of codes); after: test_triage_decisions 72 OK (choose reasons for missing, ambiguous, changed, claim and response mismatch; each grouped check alone gives its code at preparation and publication, several give the first; grouped history and permission failures print one coded line without logins; inline-only errors unchanged; one selection line for a refused authorized response and none without an attempt), test_sweep_replay 48 OK, test_gates 195 ran, 74 skipped, OK. The pre-check refusal for a non-original locked round stays uncoded: no contract code covers it
- 2026-12-21 — merged origin/main d0812195594aa04ccf65b8c5454ac30045c3e088 (#247: #241 spec, replay fixture and history tests; no tooling/ci change; test_gates auto-merged). Merged #241 spec treats the #224 post-claim interval in #253 as separate. After merge: test_triage_decisions 72 OK, test_sweep_replay 48 OK, test_gates 200 ran, 75 skipped, OK
- 2026-12-21 — paused after T006: Phase 4: User Story 2 done
- 2026-12-21 — resumed: T007-T008 (Phase 5: User Story 3) on coordinator-relayed continue; branch at 3bdfe7c contains main; approved design unchanged except T001-T006 ticks; local only
- 2026-12-21 — implement session: T007-T008 (Phase 5: User Story 3)
- 2026-12-21 — T007 done: RunEvidenceTest 3 tests red (no GROUP_BINDING_STEP) before the code; after: test_triage_decisions 75 OK. Read-only check: the only #224 triage run in the original claim window (50702311748, attempt 1, failure) classifies as grouped, publication none, complete
- 2026-12-21 — T008 done: 6 recovery tests red (no fetch_index_comment) before the code; after: test_triage_decisions 81 OK (waits within 3 h with sweep recheck time; one refresh with a new code after expiry and proof; old response never valid again; repeat writes nothing; head, response or access changes do not block; active run, held, disagreeing, unreadable or missing lock, incomplete jobs, no or two grouped runs, publisher started, citing reply and success-without-publication block without writes; live index change skips the write; completed round still rotates at once; deleted index refuses the old claim and the next sweep posts a fresh one). Three existing claim tests updated to the approved outcomes. test_sweep_replay 48 OK, test_gates 200 ran, 75 skipped, OK
- 2026-12-21 — Phase 5 checks: origin/main d081219 already contained (no merge); suites green after T008 (decisions 81, replay 48, gates 200 with 75 skipped)
- 2026-12-21 — paused after T008: Phase 5: User Story 3 done
- 2026-12-21 — resumed: T009 (Phase 6: Polish) on coordinator-relayed continue; approved design unchanged except T001-T008 ticks; local only
- 2026-12-21 — implement session: T009-T009 (Phase 6: Polish)
- 2026-12-21 — T009 done: docs/process.md grouped-decision status and manual reset guidance; every status code maps to a documented action and the contract link resolves
- 2026-12-21 — full suite 1329 tests: 16 test_checkpoint_replay failures, 1 test_doctor error and 1 test_readiness error; the same tests fail identically on main d081219 in a clean worktree (pre-existing, not caused by this branch); temporary baseline worktree removed
- 2026-12-21 — merged main 8e65ebe (#263, workflow config and docs only); test_triage_decisions 81 OK, test_sweep_replay 48 OK
- 2026-12-21 — implementation complete: T001-T009 done, local and unpushed; converge not run
- 2026-12-21 — converge pass 1 started (initial, full): approval c4721ed authenticated, no drift; local checks: test_triage_decisions 81 OK, test_sweep_replay 48 OK, action pins OK; hosted CI on the PR head supplies the full suite
- 2026-12-21 — converge pass 1 (initial, full, 44/44 keys): head f6b29daabd3102436c0f62056d43e6be85cdcacf tree d10ff9e590f5b2c1af7b5056648b1bccb0deed0a base 8e65ebef78935da2dc54562e42af045410ed95df approval c4721edc7a5ebc7cfcd7486645c153601322dd55; 0 gaps, 0 open tasks; checks success: local test_triage_decisions 81, test_sweep_replay 48, action pins; pr_head CI run 50863358724 a1 (Harness incl. full unittest suite, Project, Dependency review), CodeQL 50863352927 a1, SDD gates 50863358818 a1; next=eligible
- 2026-12-21 — converged after 1 pass(es); tests green
- 2026-12-21 — review round 1: 1 applied, 0 rejected, 3 escalated
- 2026-12-21 — review round 2: 5 applied, 0 rejected, 2 escalated
- 2026-12-21 — review round 3: 3 applied, 0 rejected, 0 escalated; grouped-decision tests passed (87). Full harness: 1335 tests, two CI prerequisite failures (pinned dependency-review action and PSScriptAnalyzer 1.24.0).
- 2026-12-21 — review round 4: 0 applied, 0 rejected, 3 escalated
- 2026-12-21 — review round 5: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — design revision for PR #266 review: 9 escalated findings (E1-E9, threads at head c0823e7) mapped in research.md R10; spec FR-002 to FR-006, SC-003, US3/AC1, edge cases and assumptions revised; Q17 approval at 68900dd no longer covers the design; clarify and all later gates reopened; branch implementation is not the approved design and is not changed in this session
- 2026-12-21 — clarify round 3 (presentation P794f0d69, revision aa214ec): Q18 recovery scope under the no-workflow-change contract, Q19 runs of unknown kind, Q20 unreadable original at selection; Q1 and Q3 blocked on Q18; Q2 and Q4 re-verified; E6, E7 and the spent-claim part of E8 decided by FR-002 to FR-006; awaiting human answers
- 2026-12-21 — review round 6: 0 applied, 0 rejected, 3 escalated
- 2026-12-21 — clarify round 3 answered: P794f0d69 Q18 A, Q19 A, Q20 A by marvinbuss (live session structured reply, after the coordinator relay); decisions.py: Q18-Q20 settled, no reply issues; Q1 and Q3 superseded by Q18 A; Q2 and Q4 settled; spec integrated, follow-up #267 linked
- 2026-12-21 — clarify loop closed: fresh scan of the revised spec found nothing left to ask
- 2026-12-21 — plan created or updated: review revision (Q18-Q20); claim evaluation without automatic retirement (recovery rows 1-12, reset_required), completed-round index reread (index_unreadable), unknown-kind publisher blocks rotation, lock pager stops before request 11, selection lookup split (original_unverified at selection); contracts, data-model, quickstart and research R3/R6/R8/R10 updated; #267 linked
- 2026-12-21 — tasks updated: Phase 7 review revision T010-T014 appended; T001-T009 unchanged
- 2026-12-21 — analyze cycle reopened for the review revision; Q17 approval prompt superseded
- 2026-12-21 — tasks fix before analyze pass 6: Phase 7 heading renamed to a shared (cross-cutting) title so size.py can parse it
- 2026-12-22 — analyze pass 6 (revision e8a1e94): 1 finding F1 (HIGH, T010 removed recovered before T013); Q21 A by marvinbuss (live, presentation Pcc01498d); applied to T010 and T013
- 2026-12-22 — analyze pass 7 (revision c9f09f037c293a3994b665957816ebe7f2b4481d): clean, 0 findings; F1 verified fixed; size 14 tasks, 3 story phases, largest phase 5
- 2026-12-22 — analyze passed after 7 pass(es); waiting for approval
- 2026-12-22 — approval prompt Q22 posted for design revision c9f09f037c293a3994b665957816ebe7f2b4481d; awaiting human
- 2026-12-21 — review round 7: 0 applied, 0 rejected, 4 escalated
- 2026-12-21 — review round 8: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — approved for implementation by @marvinbuss (Q22 A, live session form, design revision c9f09f037c293a3994b665957816ebe7f2b4481d); an earlier coordinator-supplied answer was not counted
- 2026-12-22 — review round 7 escalations (8 threads, roots 5008885717-5009437154) are code gaps covered by approved T010-T014; no design change
- 2026-12-22 — implement session: T010-T014 (Phase 7: Cross-cutting review revision)
- 2026-12-22 — T010 done: index_unreadable and reset_required added, original_unverified allowed at selection with its own action; test_triage_decisions 88 OK, test_sweep_replay 48 OK
- 2026-12-22 — T011 done: lock pager stops before request 11 (exactly 10 requests, HistoryIncomplete page limit); routine pager unchanged; test_triage_decisions 88 OK, test_sweep_replay 48 OK
- 2026-12-22 — T012 done: claimed index evaluated before choosing or looking up the original; selection lookup failure is original_unverified at selection with no claim or write; test_incomplete_competitor_cannot_revive_a_grouped_claim now expects the sweep stage to evaluate the claim without reading the competitor (E8); test_triage_decisions 90 OK, test_sweep_replay 48 OK
- 2026-12-22 — T013 done: rotate_recovered and the recovered status removed; expired failed claim is reset_required with no write; unknown-kind run whose publisher ran blocks every rotation (row 4); completed rotation rereads the live index (unchanged rotates, replacement skipped, unreadable or malformed is index_unreadable); existing tests updated for the reread and Q18; test_triage_decisions 92 OK, test_sweep_replay 48 OK
- 2026-12-22 — T014 done: docs/process.md drops the Recovered guidance, documents reset_required, index_unreadable, original_unverified at selection, unknown-kind runs and #267; manual check: all 24 contract codes map to documented guidance; full harness verified on hosted CI for the pushed head
- 2026-12-22 — implementation complete: T010-T014 done (14/14 tasks)
- 2026-12-22 — review round 8 escalations (roots 5009437120, 5009437154: unknown-kind publisher success, failed-claim rotation) are implemented by T013; no design change
- 2026-12-22 — review round 9: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — converge pass 2 (initial for the review revision, full, 49/49 keys): head 85c63cc9aef72fb52246f8708a573b329849c549 tree 41c863d5be8b476c0be24a01fc90216b2bcb91c8 base 8e65ebef78935da2dc54562e42af045410ed95df approval c9f09f037c293a3994b665957816ebe7f2b4481d; 0 gaps, 0 open tasks; checks success: local test_triage_decisions 92, test_sweep_replay 48, test_gates 200 (75 skipped), action pins, gates.py check; pr_head CI run 50930247437 a1 (Harness 157220497014 incl. full unittest suite, Project 157220497618, Dependency review 157220497388), CodeQL 50930241651 a1; SDD gates excluded as it reads this ledger (failed only on converge pending); next=eligible
- 2026-12-22 — converged after 2 pass(es); tests green
- 2026-12-22 — review round 9 escalations: 5009710492 (possible replay through inline dispatch) checked by code reading, no path found (inline dispatch reads review-thread replies only, decision_id None; grouped responses are top-level comments); left for a human triage decision. 5009710584 (PR summary described automatic retirement) fixed in the PR description
- 2026-12-22 — review round 10: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 11: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 12: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review fix E5010131829: binding and publication classified per attempt; an attempt without the binding step that ran safe_outputs makes the run unknown kind (row 4); contract row 4 and data-model RunEvidence.grouped aligned; regression test_skipped_binding_in_one_attempt_never_masks_an_unclassified_publishing_attempt and RunEvidenceTest mixed attempts (failed before the fix); test_triage_decisions 94 OK, test_sweep_replay 48 OK, test_gates 200 OK
- 2026-12-22 — review check E5009710492: offline regression test_consumed_grouped_command_never_drives_a_later_inline_dispatch runs sweep.main with a recovery-blocked claim (run_missing): no dispatch and no index write; the consumed command repeated as a thread reply is not an inline decision (DECISION excludes grouped forms); an independent inline reply still dispatches once without decision_id. No code change needed
- 2026-12-22 — design reopened for E5009900275 (maintainer direction, PR comment 7942512952): the completed-round reread and PATCH are not atomic; automated writers are serialized by the per-PR sweep concurrency group, but GitHub has no conditional comment update, so a hand edit can be overwritten. Clarify round 4 Q23 posted (Pf7ad17c9) at c9fcd1189e04bb860ddf0fb5cb7619ef22fc29fa; clarify, plan, tasks, analyze, approval, implement and converge reopened; awaiting human
- 2026-12-22 — resumed: Q23 answered A by marvinbuss (PR comment 7942986301, presentation Pf7ad17c9 verified, decisions.py settled Q23 with no reply issues); sole writer verified (only run 51009269447 on head 4700922)
- 2026-12-22 — clarify round 4: 1 answered, 0 deferred (Q23 A integrated: FR-003, FR-006, US3 scenario 4, Edge Cases, SC-003, Key Entities, Assumptions)
- 2026-12-22 — clarify passed after 4 round(s); fresh scan found no remaining questions
- 2026-12-22 — plan revised for Q23 A: plan summary and design 2-4, research R6 note and R11, recovery-rules row 5 (blocked rotation_unproven, no write; reread removed), grouped-status rotation_unproven replaces index_unreadable, data-model Claim and RecoveryOutcome, quickstart 12, 13, 17
- 2026-12-22 — tasks: Phase 8 added (T015 code and regressions, T016 docs) for Q23 A; T001-T014 unchanged
- 2026-12-22 — analyze cycle reset for Q23 design revision; earlier approval prompts superseded
- 2026-12-22 — analyze pass 8 at 3a1d621: no findings; analyze passed after 8 pass(es); waiting for approval (Q24)
- 2026-12-22 — review round 13: 0 applied, 0 rejected, 6 escalated
- 2026-12-22 — approved for implementation by @marvinbuss (Q24 A, PR comment 7943938848, design revision 3a1d62161a75284399d09afe07ad19dd907d25bb verified unchanged; sole writer run 51014196017 on head ff6a540)
- 2026-12-22 — implement session: T015-T016 (Phase 8: Cross-cutting completed-round revision)
- 2026-12-22 — T015 done: row 5 is blocked(rotation_unproven) with no write; index reread (fetch_index_comment) and claim-branch rotate removed, every claimed outcome returns before refresh_index; index_unreadable removed from the status table; regressions failed before the fix (3 failures, 4 errors); test_triage_decisions 93 OK, test_sweep_replay 48 OK, test_gates 200 OK. Note: a person's edit moves claimed_at (index updated_at, data-model Claim), so after an edit the claim is kept with zero writes but reports waiting, then run_missing, not rotation_unproven as quickstart 13 words it; design unchanged, left for a human decision
- 2026-12-22 — T016 done: docs/process.md documents rotation_unproven (claim kept, no index read or write) and the manual step (confirm the replies, delete the Review decisions comment, next sweep posts a fresh one); index_unreadable and the reread removed; #267 kept. Every grouped-status code is named in the guidance. Harness: 1341 tests, only the 2 CI-only test_supply_chain checks fail locally, also before T015
- 2026-12-22 — implementation complete: T015-T016 (16/16)
- 2026-12-22 — review fixes under FR-002 and contracts/lock-sequence.md (no design change, maintainer-requested batch in PR comment 7943938848): E5013817169 a REST timeline event of unknown kind carrying the lock label is lock_incomplete (unrelated unknown events and other labels still ignored); E5013817261 fetch_lock_events rejects a missing or invalid PR head (reuses the 40-hex _revision check) before any read, so both callers report lock_incomplete instead of an unbound read. Regressions failed first (13 subtests); test_triage_decisions 94, test_sweep_replay 48, test_gates 200 pass
- 2026-12-22 — converge not started: decision needed. quickstart 13 expects rotation_unproven after a person edits a completed claim's index, but data-model.md makes claimed_at the index updated_at, so an edit moves the watermark past the round and recovery reports waiting (1h) then run_missing (48h). Zero writes hold either way. Either resolution changes the approved design (quickstart 13 or the claimed_at source), so it waits for the maintainer
- 2026-12-22 — resumed: quickstart 13 answered A by marvinbuss (PR comment 7947799111); sole writer verified (only run 51038221197 on head c4c0331), main already merged
- 2026-12-22 — quickstart 13 A integrated: claimed_at stays the index updated_at; quickstart 13 now covers a repeated or delayed sweep of an unedited completed claim (rotation_unproven, zero writes) and new quickstart 21 an edited index (waiting until three hours after the edit, then run_missing; claim kept, zero writes, no read-back); recovery-rules note, research R11 row, docs/process.md (don't edit, delete) and the test docstring aligned; code and assertions unchanged
- 2026-12-22 — design recheck: spec.md, plan.md and tasks.md unchanged since approval fce55b0 (approval_drift empty; tasks ticks only). FR-006 defines a completed round as one grouped run since the claim, and data-model.md makes the claim time the index updated_at, so an edited index has no completed round and US3 scenario 4 and SC-003 do not cover it; the manual reset and no-overwrite rule hold; no gate reopened
- 2026-12-22 — converge pass 3 (initial for the quickstart 13 alignment, full, 51/51 keys): head bafb838 tree 7003f4b base 8e65ebe approval fce55b0; 0 gaps, 0 open tasks; checks success: local test_triage_decisions+test_sweep_replay+test_gates (342 OK), action pins, gates check; pr_head CI run 51039123898 attempt 1 (Harness job 157582480534 incl. full unittest suite, Project 157582480799, Dependency review 157582479852); SDD gates excluded as it reads this ledger; next=eligible
- 2026-12-22 — converged after 3 pass(es); tests green
- 2026-12-22 — review round 14: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — resumed: maintainer request PR comment 7949991249 from 72e1049 (sole writer: only run 51052047380 on head 72e1049; approval fce55b0 by marvinbuss unchanged, spec/plan/tasks unchanged)
- 2026-12-22 — review fix E5015885288 under FR-002 and contracts/lock-sequence.md (no design change): fetch_lock_events validates the head directly with _is_revision (shared with _revision) so the literal unknown sentinel no longer passes; regression test_missing_or_invalid_head_is_incomplete_before_the_read adds unknown beside absent and invalid heads (failed before the fix); test_triage_decisions+test_sweep_replay+test_gates 342 OK
- 2026-12-22 — full harness at 55adbd2: 1342 tests, only the 2 CI-only test_supply_chain checks fail locally (as before). Converge not rerun this session: maintainer scoped the batch to focused offline checks (PR comment 7949991249); converge pass 3 recorded at bafb838
- 2026-12-22 — escalation check (30 threads, notice 7948380113) against 55adbd2: fixed 17 (E5005803702 E5009437120 ac30d73; E5006591160 E5008885835 e776d08; E5006591167 E5008885717 d63d6a5; E5009235499 2c50cc5; E5009235443 E5009437154 ac30d73; E5013940963 2744f8f; E5009235547 7f0c527; E5013941076 E5013941138 7e9654d; E5010131829 e4f2d42; E5013817169 E5013817261 f5ff502; E5015885288 55adbd2), superseded by Q18/Q23 or later state 12 (E5005803594 E5005833167 E5009900275 E5005803759 E5006825525 E5005833178 E5006591144 E5008885778 E5009235392 E5009710584 E5010028299 E5013941213), addressed by regression without code change 1 (E5009710492 c9fcd11); none still actionable in code; decisions remain with the maintainer
- 2026-12-22 — review round 15: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 17: 1 applied, 0 rejected, 0 escalated
