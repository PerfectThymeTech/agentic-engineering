---
feature: 228-verify-preflight-evidence
issue: 228
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 4
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 8
converge_gap_passes: 3
review_rounds: 25
updated: 2026-12-23
---

# Gate ledger: 228-verify-preflight-evidence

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

- 2026-12-20 — Reproduced #228 on clean detached b464af46c2172813fee0ea525649911cbb520df0. Installed agentic Python scripts matched source. For #176 the installed gates.py budget --event resume and --event before --duration-seconds 60 subprocesses each exited 1 (execution evidence unavailable, next=human, publish=none); status in JSON and Markdown exited 0 (13/19 locally, published progress and capacity unknown). No task, retry or publication. Post-#221 main 7f46fc7 has ordinary budget without --event; 332def3 isolated the candidate. #244 owns enablement.
- 2026-12-20 — clarify round 1: 2 questions posted (P228a, spec 022844ad8ca025814eb493247562b6855e3f761f). Q1 required sessions; Q2 missing capacity contract. No replies or prior decisions. Native proof and implementation approval remain outstanding.
- 2026-12-20 — clarify round 1: 2 answered, 0 deferred. @marvinbuss answered P228a Q1 A and Q2 A at https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826 for 022844a (presented at 0045500). Updated SC-001 and FR-008 to require cloud proof and stop before implementation without a verified source. Later gates remain pending.
- 2026-12-20 — clarify passed after 1 round; fresh scan of cbe73d5 and verified P228a reply settled Q1 and Q2, no remaining questions. Checklist 15/16; native proof remains unverified, not an implementation approval.
- 2026-12-20 — Planning blocked in Phase 0 (P228a Q2 A): no verified native binding of cloud session context, remaining credits and action demand to the current writer/run/attempt, or independently verifiable approved fallback. See research.md#missing-contract. Maintainer: link a source on #251 to resume planning. #228 stays open; no implementation or #244 enablement.
- 2026-12-21 — Design reopened at f816f79 by @marvinbuss https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897262109. Retain P228a Q1 A. Supersedes https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826 Q2 A only for ordinary checkpoint reliability. Missing native telemetry still blocks advanced admission, not ordinary design. Reset clarify and all later gates; no approval to implement, activate or experiment.
- 2026-12-21 — clarify passed after 1 round; fresh scan of c954b3e found no remaining questions. Reverified both human sources: P228a Q1 retained, Q2 superseded for ordinary capacity only, no reply issues or deferrals. Checklist 15/16; outcomes require implementation. Writer verification remains mandatory, not inferred from resource telemetry.
- 2026-12-21 — plan created or updated: separate the installed ordinary consistency check from native host authority. No independent subprocess authentication or advanced capacity proof claimed. Source and installed replay only; no activation. Tasks, analysis and fresh implementation approval required.
- 2026-12-21 — tasks created or updated: 10 open tasks, three story phases, largest two tasks (phases 1–4), no size limits exceeded. T001 red installed recovery regression paired with T002 in the first ordinary phase. No tasks executed.
- 2026-12-21 — Fresh analysis started at 628ee3a; approval reset, no earlier implementation approval or size handoff.
- 2026-12-21 — analyze pass 1: 2 HIGH findings posted as questions P228b for 628ee3a: Q3 (A1, cloud writer verification boundary), Q4 (C1, first work-path regression). No accepted risks. All 9 FR and 5 SC mapped to 10 tasks; three story phases, largest two, no size finding. P228a history https://github.com/PerfectThymeTech/agentic-engineering/blob/628ee3a4a4183c2a5c3099ad1a63c01645dedc7d/specs/228-verify-preflight-evidence/questions.md. Await answers, rescan and request approval separately.
- 2026-12-21 — Resumed analysis; no prior approval. @marvinbuss answered P228b Q3 A (A1) and Q4 A (C1) https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897668091 for 628ee3a. Frozen scan, options and earlier decisions: https://github.com/PerfectThymeTech/agentic-engineering/blob/57f86eb2c505b392acdc26f774beaf24511420fc/specs/228-verify-preflight-evidence/questions.md. Require independent cloud host verification alongside installed consistency checks and reproduce next-task resume after lost acknowledgement without optional telemetry first. Reopen tasks, analysis and approval for the plan revision; no implementation approval.
- 2026-12-21 — plan created or updated: independent native host checks before and after the installed check, inspection only without binding. First regression now targets fresh resume after remote acceptance. Regenerate tasks before analysis pass 2.
- 2026-12-21 — tasks created or updated per P228b: T001/T002 now reproduce and restore installed next-task resume together; T004–T007 independently check native host ownership around child results; T010 requires actual binding evidence, not replay. All ten IDs retained and unchecked.
- 2026-12-21 — Fresh analysis at 0b6f065 after P228b remediation; no approval carried forward.
- 2026-12-21 — analyze passed after 2 passes; waiting for approval. Scan {"revision":"0b6f065f962f05fc82b3d56d99cbde716951cd00","pass":2,"finding_ids":[]}. A1 resolved in the host contract and T004–T007/T010; C1 resolved in T001/T002. 9 FR and 5 SC mapped, 10 open tasks, 3 story phases, largest 2, no size finding, risks or approval. Answered P228b: https://github.com/PerfectThymeTech/agentic-engineering/blob/0b6f065f962f05fc82b3d56d99cbde716951cd00/specs/228-verify-preflight-evidence/questions.md. Q5 separately requests implementation approval; outcomes and native binding still unverified.
- 2026-12-21 — approved for implementation by @marvinbuss: Q5 at https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7906705973 for design 0b6f065f962f05fc82b3d56d99cbde716951cd00 (P228c at 59ce431). Requirements checklist 15/16; the one outstanding measurable outcomes item remains required for completion. No activation or change to permissions or limits.
- 2026-12-21 — implement session: T001–T002 (Phase 1: Setup and bug reproduction)
- 2026-12-21 — T001 red: python3 -m unittest tooling.tests.test_ordinary ran one test. The fresh synced checkout contained the published first task, but installed ordinary.py was absent (exit 2 instead of 0). Unlike the historical b464af4 advanced refusal (exit 1), main has no ordinary resume companion yet. Readable status is not recovery.
- 2026-12-21 — T002 green: python3 -m unittest tooling.tests.test_ordinary passed 12 tests, including the unchanged c75d4a6 recovery assertion. Repeated after specify extension add --dev tooling/speckit/extensions/agentic --force on a disposable copy with installed Python byte parity. Synthetic host observations and a bare Git remote: resume exited 0 consistent with T001 confirmed and T002 alone in scope; platform exhaustion exited 1 stop with T001 retained and no task. Clean checkout, no publication by the checker. The quickstart ledger, relay and checkpoint suites passed 118 tests. This checks consistency only, not native writer binding, capacity or activation.
- 2026-12-21 — paused after T002: Phase 1: Setup and bug reproduction done
- 2026-12-21 — resumed: T003 after the first automatic request for approval round 1
- 2026-12-21 — implement session: T003–T004 (Phase 2: Foundational observations)
- 2026-12-21 — T003: four status regressions first failed at the missing event (exit 2); a hold also initially hid confirmed history. After a disposable specify extension add --dev installation, python3 -m unittest tooling.tests.test_ordinary passed all 16 tests. Status text and JSON distinguish unknown remote history from local work and preserve confirmed IDs through holds and failed checks. Manual empty input reported local unfinished work, unknown remote facts and no task.
- 2026-12-21 — T004: recorded host and GitHub reads around installed resume; mismatched approval round/transition and a superseded attempt initially escaped detection, now stop. At sync f501bde the extension Python sources matched installed bytes. python3 -m unittest tooling.tests.test_ordinary passed 23 tests; quickstart ledger, relay and checkpoint suites passed 118. GitHub run 50769089800 and Actions job 156667030266 corroborate a public launch and runner, not a trusted assignment of the calling publisher. Native host binding unavailable: the default returns stop for maintainer inspection. No live provider, activation or cloud acceptance; T010 still requires independent proof.
- 2026-12-21 — paused after T004: Phase 2: Foundational observations done
- 2026-12-21 — resumed: T005 after the second automatic request for approval round 1
- 2026-12-21 — implement session: T005–T006 (Phase 3: User Story 1 — Bounded ordinary checks)
- 2026-12-21 — T005: 23 negative assertions exposed consistent results despite incorrect prerequisite or validation evidence. After host-side derivation from approved order, integrated Git inputs and independent policy and GitHub records, python3 -m unittest tooling.tests.test_ordinary passed 27 tests. The base rename required fresh checks for both paths; the exact revalidated head passed. Recorded controls only.
- 2026-12-21 — T006: installed before and the host entry point were absent in the first regression run. A disposable specify extension add --dev installation passed 33 ordinary tests; 118 quickstart ledger, continuation and checkpoint regressions passed. Focused rerun covered reserve crossing after child success and duplicate or stalled relays. Manual recorded replay: resume and before selected only T002 with T001 confirmed; platform exhaustion retained T001 but stopped work. No writes, live activation or advanced admission. Native host binding remains unavailable.
- 2026-12-21 — Phase 3 verification: installed source parity failed before sync at 001ba8f. Spec Kit sync c5491dd restored byte parity; all 33 ordinary and 118 ledger, continuation and checkpoint tests passed there. CodeQL reported no alerts. Recorded inputs only; native assignment still unverified.
- 2026-12-21 — paused after T006: Phase 3: User Story 1 — Bounded ordinary checks done
- 2026-12-21 — resumed: T007 after the third automatic request for approval round 1
- 2026-12-21 — implement session: T007–T008 (Phase 4: User Story 2 — Recovery after interruption)
- 2026-12-21 — T007: four tests first exposed absent installed and host save paths. On a disposable specify extension add --dev installation, python3 -m unittest tooling.tests.test_ordinary passed 37 tests. Within the shutdown reserve a single tested local child of the exact remote was preservable, never confirmed or eligible for work. Changed final host checks or takeover, dirty work, extra commits, drift and expiry stopped preservation. Recorded inputs only; no publication or native caller proof.
- 2026-12-21 — T008: confirmation initially exited 2 and explicit reopening lost the closed task set. A negated reopening regression also caught an ambiguous history match. After a disposable specify extension add --dev install, python3 -m unittest tooling.tests.test_ordinary passed 44 tests; 118 quickstart regressions passed. Manual installed replay: before push confirm stopped with only T001; after fixture acceptance duplicate confirms reported T001 and T002 once each, then resume selected T003 alone. Clean checkout. Non-fast-forward rejection, takeover, stale confirmation after reopening and missing post-push validation blocked further work. Synthetic inputs, not cloud acceptance.
- 2026-12-21 — Phase 4 verification: Spec Kit sync 902415e matched all installed extension Python modules byte for byte. Both quickstart suites passed on that checkout (44 ordinary and 118 regression tests). CodeQL reported no alerts. Native publisher binding remains unverified; no live admission, dispatch or activation.
- 2026-12-21 — paused after T008: Phase 4: User Story 2 — Recovery after interruption done
- 2026-12-21 — resumed: T009 after the fourth automatic request for approval round 1
- 2026-12-21 — implement session: T009 (Phase 5: User Story 3 — Measure recovery)
- 2026-12-21 — T009: first four cases failed without the comparison report and replay. python3 -m unittest tooling.tests.test_ordinary passed 49 tests; the quickstart ledger, continuation and checkpoint suites passed 118. Same approved bare-remote replay, 18/18 distinct completions each. Synthetic baseline [4,10,1,2,1]: 5 starts, 4 automatic restarts, 4 requests, 0–1140 s, 23/23 jobs. Fresh checkout after T001 [1,3,10,1,2,1]: 6 starts, 5 automatic restarts, 5 requests, 0–1155 s, 24/24 jobs. Both: 1260 runner-seconds (60 writer + 10 overlapping validation per task; 15 s waits excluded). Separate controls distinguish unstarted requests, manual restarts, retries, duplicate notices, 10 elapsed vs 20 runner-seconds and incomplete totals vs measured zero. No live savings or admission inferred.
- 2026-12-21 — paused after T009: Phase 5: User Story 3 — Measure recovery done
- 2026-12-21 — resumed: T010 after the fifth automatic request for approval round 1
- 2026-12-21 — implement session: T010 (Phase 6: Verification and handoff)
- 2026-12-21 — T010 verification at b645421582f1f732e4f97494109f14af5f77cafa: specify extension add --dev tooling/speckit/extensions/agentic --force in a detached worktree; all five installed Python modules matched source and HEAD. python3 -m unittest tooling.tests.test_ordinary passed 49; python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_auto_continue tooling.tests.test_checkpoint_replay passed 118. Host subset separately passed 13 recorded controls, not native authentication. See research.md for comparison and handoff.
- 2026-12-21 — T010: python3 -m unittest discover -s tooling/tests -v passed 1343/1344 locally; only the PowerShell fixture lacked pinned PSScriptAnalyzer 1.24.0. Harness job 156691703671 and CI run 50776446895 passed at b645421 with the pinned tooling.
- 2026-12-21 — Blocked at T010 (Q6): run 50776668913 attempt 1 and job 156692417383 corroborate launch but do not authenticate the calling publisher. Without an independent native assignment, resume, before and save returned inspection only. Awaiting a documented native source with existing access; no cloud acceptance, convergence, #221 retry or #244 activation.
- 2026-12-21 — Design reopened at f4b9ab5 by @marvinbuss Q6 https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7909383776. No native publisher identity source cited. Separate the completed ordinary recovery implementation and inspection-only host behavior from live host integration; track verified native publisher identity as a separate activation prerequisite. Keep all mandatory checks and activation disabled. Reset clarify and all later gates; T001-T009 stay ticked; fresh analysis and separate implementation approval required.
- 2026-12-21 — clarify passed after 1 round; fresh scan of d90c0e7 found no remaining questions. Q6 from @marvinbuss (issuecomment-7909383776) is recorded as FR-010 and SC-006; P228a Q1 retained and Q2 revision unchanged. decisions.py reported no ready, blocked or reply issues. Checklist 15/16; outcomes still require implementation evidence. Not an implementation approval.
- 2026-12-21 — plan revised for Q6: host ships inspection-only by default; live host integration (native assignment provider and wiring) and verified native publisher identity are separate activation prerequisites; added verification and handoff step 6 (FR-010, SC-006). Contract and quickstart aligned. No code change planned for T001-T009.
- 2026-12-21 — tasks revised for Q6: T010 reworded to validate inspection-only host results and record both activation prerequisites (FR-001-010, SC-006); T001-T009 unchanged and remain ticked; no new tasks.
- 2026-12-21 — analyze reset for Q6 redesign; prior Q5 approval (0b6f065) superseded, not carried forward.
- 2026-12-21 — before analysis pass 3: reopened clarify to normalize FR-002 to 'verified native publisher identity (FR-010)' and list FR-010 after FR-009; no requirement meaning changed.
- 2026-12-21 — clarify passed after 1 round; fresh scan of the FR-002/FR-010 normalization found no remaining questions; checklist unchanged at 15/16.
- 2026-12-21 — plan rechecked against d013e4c: FR-002 wording and FR-010 order need no plan change.
- 2026-12-21 — tasks rechecked against d013e4c: T010 already covers FR-001-010 and SC-006; no task change.
- 2026-12-21 — self-review of the Q6 edits before recording analysis pass 3 found drafting errors in applying Q6: spec and plan named live host integration as an activation prerequisite while research lists native publisher identity and capacity evidence; the Q6 bullet read as disabling checks; plan step 3 did not say T004 used recorded assignments only; the quickstart lacked a runnable provider-free before check. Reopened clarify to correct them; no requirement meaning changed. 'Automatic restarts' kept: established #176 term, and FR-009 already separates requests.
- 2026-12-21 — clarify passed: fresh scan after the Q6 consistency corrections found no new question
- 2026-12-21 — plan reconfirmed: prerequisite wording, T004 recorded-assignment scope and runnable default-host quickstart check
- 2026-12-21 — tasks reconfirmed: T010 wording unchanged and covers the corrected quickstart
- 2026-12-21 — analyze reset for pass 3 after the Q6 consistency corrections; prior Q5 approval remains superseded
- 2026-12-21 — analyze passed after 3 pass(es); waiting for approval
- 2026-12-21 — analysis scan {"revision":"dac45e6d520b73610dae54a68c8924d06b84fdc2","pass":3,"finding_ids":[]}; independent read-only recheck reported no material findings; approval requested as Q7 (P228d)
- 2026-12-21 — approved for implementation by @marvinbuss (https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7909881326) for design revision dac45e6 (Q7, P228d); covers T010 only, no provider, live probe, activation or merge
- 2026-12-21 — implement session: T010–T010 (Phase 6: Verification and handoff)
- 2026-12-21 — implementation complete
- 2026-12-21 — converge pass 1 (full, initial): head 605698e, approval 5afe136 (no drift); 51/51 keys; local 49 ordinary + 118 regressions + default host OK; CI run 50787050718 attempt 1 and SDD gates 50787050544 attempt 1 success; gaps FR-005 HIGH (appended tasks rejected), SC-006 LOW (default before untested), plan:host-check LOW (child actor dropped); next=repair, appended T011-T013; details in research.md#converge-pass-1
- 2026-12-21 — paused in converge after pass 1: repairs wait for a fresh session
- 2026-12-21 — resumed: T011 (Phase 7: Convergence)
- 2026-12-21 — implement session: T011–T013 (Phase 7: Convergence)
- 2026-12-21 — T011: appended convergence task selected by installed resume and host verification; changed wording or verification lines, removed, reordered, inserted, duplicate, pre-ticked and reversed tasks, unexplained paths and appends outside convergence still stop; 51 ordinary and 118 regression tests passed with the synced copy
- 2026-12-21 — T012: default host resume, before and save each return the exact stop (maintainer, no task, native host binding unavailable) without calling the installed check or changing refs or the tree; a wrong-actor mutation fails the test; 52 ordinary tests passed with the synced copy
- 2026-12-21 — T013: host reports the installed check's first blocker and actor on refusal: reserve exhaustion names the agent in both host and child, a projection-only takeover returns the child's maintainer reason, a second active writer stays a host maintainer stop, and malformed, mode-converting, foreign-actor, wrong-event, empty-reason or exit-2 output stays the maintainer refusal; 53 ordinary and 118 regression tests passed with the synced copy
- 2026-12-21 — implementation complete
- 2026-12-21 — converge pass 2 started: full comparison after T011-T013 (no reconstructed history)
- 2026-12-21 — converge pass 2 (full, intermediate): head 9e8056a, approval 5afe136 (no drift); 54/54 keys; 7/7 checks success (CI 50791471787, SDD gates 50791471731); gaps F4-F6 (FR-005 x2, test:ordinary) match T011; next=repair, reopen T011 (research.md Converge pass 2)
- 2026-12-21 — convergence: reopened T011: approval-transition appends and free-text task edits are admitted, and the regression asserts no stop reason (converge pass 2 F4-F6)
- 2026-12-21 — paused in converge after pass 2: T011 reopened (F4-F6); repair waits for a fresh session
- 2026-12-21 — resumed: T011 repair (converge pass 2 F4-F6)
- 2026-12-21 — implement session: T011–T011 (Phase 7: Convergence)
- 2026-12-21 — implementation complete
- 2026-12-21 — converge pass 3 (full, head bb2b2f1, approval 5afe136, tree 437d006): 54/54 keys checked, 7/7 checks success (CI 50795060842, SDD gates 50795060770, attempt 1); gaps F7 (CRLF append rejected) and F8 (non-LF line break hides a ticked appended task) match T011; next=repair reopens T011; details in research.md Converge pass 3
- 2026-12-21 — paused in converge after pass 3: T011 reopened for F7-F8; repair waits for a fresh session
- 2026-12-21 — resumed: T011 repair (converge pass 3 F7-F8)
- 2026-12-21 — implement session: T011–T011 (Phase 7: Convergence)
- 2026-12-21 — T011 repair: installed and host task parsers accept only LF or CRLF line breaks (F8 lone CR, form feed, NEL, U+2028 stop before admission; host refuses before the installed check) and drop a final CR (F7 CRLF append consistent); failing tests first; test_ordinary 55/56 (installed copy awaits Spec Kit sync), 118 regressions OK
- 2026-12-21 — implementation complete
- 2026-12-21 — converge pass 4 (full) on a792aef: 54/54 keys, 7/7 checks success (CI 50799267522, SDD gates 50799267508, attempt 1); no gaps; next=eligible; F7-F8 resolved (research.md Converge pass 4)
- 2026-12-21 — converged after 4 pass(es); tests green
- 2026-12-21 — review round 1: 0 applied, 0 rejected, 3 escalated; permalink source fix pending Spec Kit sync and installed-head verification
- 2026-12-21 — review round 2: 3 applied, 0 rejected, 0 escalated
- 2026-12-21 — review round 3: 1 applied, 0 rejected, 0 escalated
- 2026-12-21 — review round 4: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — review round 5: 0 applied, 3 rejected, 1 escalated
- 2026-12-21 — review round 6: 0 applied, 0 rejected, 2 escalated
- 2026-12-21 — review round 7: 0 applied, 0 rejected, 3 escalated
- 2026-12-21 — review round 8: 0 applied, 0 rejected, 4 escalated
- 2026-12-21 — review round 9: 1 applied (existing fix verified), 10 rejected by maintainer and deferred to activation (#244), 0 escalated
- 2026-12-21 — review round 10: 0 applied, 1 rejected, 0 escalated; maintainer deferred independent host triage verification to activation (#244)
- 2026-12-21 — review round 11: 0 applied, 0 rejected, 2 escalated
- 2026-12-21 — review round 12: 0 applied, 2 rejected, 0 escalated; maintainer confirmed the existing open-PR guard and deferred approval-decision history binding to activation (#244)
- 2026-12-21 — review round 13: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — review round 14: 1 applied, 0 rejected, 0 escalated
- 2026-12-21 — review round 15: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — review round 16: 1 applied, 1 rejected, 0 escalated; ordinary validation orders current attempts by verified start time, including failed reruns of older runs. Ordinary suite: 65 passed; default remains inspection only. The maintainer dismissed the stale status-block finding; no manual PR status edit.
- 2026-12-21 — review round 17: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — review round 18: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — review round 18: maintainer direction issuecomment-7932420193 on E5009349904, E5009466517 and E5009466523; implementation fixes within data-model.md and contracts/ordinary.md, no design change, gates unchanged
- 2026-12-22 — review fix E5009349904: host runs only a digest-verified verifier copied from a trusted root outside the checkout; stops before execution otherwise (988ef94)
- 2026-12-22 — review fix E5009466523: status JSON and text report source and check-observed UTC time per retained fact and an unavailable reason per missing fact (ea9ce2b)
- 2026-12-22 — review fix E5009466517: completion credited only with latest-attempt success bound to the introducing commit; unproven tasks reported and block resume, before and save; host limits results to trusted workflows; installed check regenerated by Spec Kit sync with byte parity; test_ordinary 69 OK, regression suites 118 OK, full CI suite 1368 with 2 tool-only environment failures
- 2026-12-22 — converge recheck after round 18 fixes: Converged; 13/13 tasks done, fixes realize data-model Checkpoint (introducing commit and matching result), partial-fact provenance and the verifier trust boundary; activation stays off and #244 deferrals unchanged
- 2026-12-22 — review round 19: 0 applied, 0 rejected, 4 escalated
- 2026-12-22 — review fix E5010364657+E5010364538 (267bfdf, sync adeb64f): a direct introducing-commit result requires its recorded base to be an ancestor of that commit; merge results keep ordered parents [base, commit]
- 2026-12-22 — review fix E5010364580 (6b45dd7): host credits introducing-commit validation only when it equals the host's own Actions reads (run, latest attempt, job, check, tested sha, base, result) covering every applicable published rule; inclusion stays separate from tested completion
- 2026-12-22 — review fix E5010364614 (7aa7d59, 6b45dd7): host stops before any read unless every loaded verifier dependency, including gates and ordinary, comes from its trusted distribution outside the checkout
- 2026-12-22 — converge recheck: Converged; fixes realize the approved Validation contract with no design change, so no gate reopened; E5009349904, E5009466517 and E5009466523 rechecked on the final tree
- 2026-12-23 — review fix E5010364580 (919007e): introducing-commit validation is success only when its run, job and check are all completed successes; contradictory or unfinished states are now reported as unproven and block resume; 11 contradictory states regression-tested and reproduced end to end before the fix; companion verify_validation already required all three; no design change, gates unchanged
- 2026-12-23 — converge recheck: Converged after 5 pass(es), 3 nonconverging; full pass on 919007e (tree 74ca744, base 8e65ebe, approval 5afe136), 52/52 keys, 13/13 tasks, no gaps, next=eligible; local CI-equivalent suite 1373 OK, 0 skipped, merge preview with main b909f9e 1484 OK; pins, ShellCheck, actionlint, PSScriptAnalyzer, gh aw compile and sync parity clean
- 2026-12-23 — review round 21: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 22: 0 applied, 0 rejected, 2 escalated
- 2026-12-23 — review round 23: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review round 24: 0 applied, 0 rejected, 1 escalated
- 2026-12-23 — review fixes E5025864858, E5025906854, E5025906921, E5025974434, E5026058943 (cb2f89b, sync dad6ec6): host returns every contract result field from its own reads, keeps supported facts on refusal and withdraws contradicted ones; a tested merge needs the exact clean-merge tree, not just ordered parents, in host and installed check; host git() and task_text() share the installed isolated reader; no design change, gates unchanged
- 2026-12-23 — converge recheck: Converged after 6 pass(es), 3 nonconverging; full pass on dad6ec6 (tree df75f18, base 872994a, approval 5afe136), 52/52 keys, 13/13 tasks, no gaps, next=eligible; local CI-equivalent suite 1489 OK, 0 skipped, merge preview with main 872994a 1507 OK; pins, ShellCheck, actionlint, PSScriptAnalyzer, gh aw compile and sync parity clean
- 2026-12-23 — review round 25: 6 applied, 0 rejected, 1 escalated; verified six already-landed fixes at 50dbf22cf033 with 13 passing ordinary regressions and source/installed byte parity. No implementation or gate change.
- 2026-12-23 — review fixes E5030327691, E5030412958, E5030412953 (962ab56, af5fbf6, sync 53f1958): the source and installed check accept a current test merge only with the exact clean-merge tree, as for transitions; the host withdraws a pending claim that a final read, dirty checkout or failed pre-save check no longer supports and keeps independently proven progress; no design change, gates unchanged
- 2026-12-23 — converge recheck: Converged after 7 pass(es), 3 nonconverging; full pass on af5fbf6 (tree 6746d1e, base 872994a, approval 5afe136), 52/52 keys, 13/13 tasks, no gaps, next=eligible; local CI-equivalent suite 1492 OK, 0 skipped, merge preview with main 872994a 1510 OK, 0 skipped; pins, ShellCheck, actionlint, gh aw compile and sync parity clean, PSScriptAnalyzer no errors (1 existing warning)
- 2026-12-23 — review fixes E5031487597, review 6477663127: a final writer stop keeps confirmed progress only when the same final reads re-prove approval and introducing-commit validation, else it is unknown; the host checks, compares and passes to the installed child detached copies of its reads, never publisher records; E5030412953/E5030412958 regressions pass; full suite 1494 (2 CI-only supply-chain prerequisites), merge preview with main 872994a 1512 (same 2), approval drift none (5afe136), source/installed ordinary.py identical; no spec, plan or task change, gates unchanged
- 2026-12-23 — review fixes E5031819303, E5031819383: the host loads auto_continue, sdd_gates, gates and ordinary by file from its own distribution and never resolves them through sys.path or checkout packages (a hostile checkout ahead on sys.path executed 5 files before, none now); provider verifier digests must equal the host's own trusted gates.py and ordinary.py bytes, so a self-attested verifier stays inspection only; frozen-input and progress regressions pass; full suite 1497 (2 CI-only supply-chain prerequisites), approval drift none (5afe136), source/installed ordinary.py identical; no spec, plan or task change, gates unchanged
- 2026-12-23 — review fixes E5032628167, E5032628101: the host accepts a current test merge only via ordinary.exact_merge (equivalent to the old head-tree check while applicable_checks requires base in head, now independent of it); a preloaded tooling dependency or parent package is reused only from its distribution file or namespace, else loading stops with ImportError before the host reads it (earlier execution is not undone); closed, merged and stateless PRs already stop via pr_skip_reason; full suite 1496 (2 CI-only supply-chain prerequisites), approval drift none (5afe136); no spec, plan or task change, gates unchanged
- 2026-12-23 — design reopened by maintainer decision D1: B (https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7994366926) on e24ecc3: a historical base integration must equal its exact clean merge when one exists, an extra-change merge is not credited, a conflicted merge stops for maintainer reconciliation; spec, contract, data model, plan and tasks change, so clarify, plan, tasks, analyze, approval, implement and converge reset to pending and the prior approval (5afe136) no longer authorizes implementation
- 2026-12-23 — clarify round 2: 1 answered (D1: B by @marvinbuss, https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7994366926), 0 deferred; spec c084158 adds Session 2026-12-23, an edge case, US2 scenario 4 and the FR-005 base-integration rule
- 2026-12-23 — clarify passed after 2 round(s); fresh scan found no remaining questions (decisions.py: no ready, blocked or reply issues on c084158)
- 2026-12-23 — plan updated for D1 on 48ff83d: contract Work and base row, data model step 1, plan step 4 and quickstart step 2
- 2026-12-23 — tasks updated on 48ff83d: Phase 8 adds open T014 (clean, extra-change and conflicted base integrations); T001-T013 unchanged
- 2026-12-23 — analyze passed after 4 pass(es); waiting for approval (pass 4 on 48ff83d: no findings; T014 covers FR-005, US2 scenario 4 and the D1 edge case)
- 2026-12-23 — awaiting human: implementation approval P228e Q8 for design 48ff83d
- 2026-12-23 — approved for implementation by @marvinbuss (https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7994903135) for design revision 48ff83d (Q8, P228e); covers T014 only, no provider, live probe, activation or merge
- 2026-12-23 — implement session: T014–T014 (Phase 8: Base integrations)
- 2026-12-23 — T014 done: check_advance verifies each historical base integration against merged_tree of its parents; extra content stops (Reconcile a base integration that differs from its clean merge), conflicted parents stop for maintainer reconciliation; history() keeps earlier confirmed tasks and credits nothing from the merge onward. Regression test_base_integration_requires_its_exact_clean_merge: 6 failures before the fix, test_ordinary 86 OK after, full suite 1515 with only the 2 CI-only supply-chain prerequisites failing locally; source and installed ordinary.py byte-identical (specify 1.4.7 extension add --dev)
- 2026-12-23 — implementation complete
- 2026-12-23 — converge pass 8 (full, initial after T014) on ca3c3df (tree eeed815, base 872994a, approval 911b2c9 for design 48ff83d, no drift): 56/56 keys checked, 14/14 tasks, no gaps, next=eligible; checks success: local test_ordinary 86 OK, installed ordinary.py parity, action pins, ShellCheck; CI run 51349290809 attempt 1 (Harness checks 158640436593, Project checks 158640435899, Dependency review 158640436609); SDD gates run 51349290962 stopped before evaluating gates on 'Review history incomplete: round starts disagree' while the Copilot review of the new head was queued, so it is not pass evidence and reruns on the next push; CodeQL 0 alerts
- 2026-12-23 — converged after 8 pass(es); tests green
- 2026-12-23 — review fixes (E5033749519/E5033749534, E5033571921/E5033667640): every refused base integration keeps only the verified prefix in child and host; Git runs only from outside the inspected checkout; approved design unchanged; converge recheck: Converged
- 2026-12-23 — review fixes (E5034569234, E5034569249, FR-002): approval drift still runs the trusted child and keeps only the host-verified prefix before a refused integration with an empty scope; ticks from before a reapproval stay unproven in child and host (checkpoint transitions are since approval); the host accepts the presented named approval reply (P<id> Q<n>: A, optional model mention) and rejects stale, edited or other replies; approved design unchanged; test_ordinary 92 OK
- 2026-12-23 — review fix (E5034886285): host_progress credits a task only through the one transition of its introducing commit whose result is success, as the child's credit requires; a failure, missing or reopened result leaves that task unproven while later tested ticks keep their proof, and a child claiming the earlier proof no longer makes the host consistent; approved design unchanged (data model: matching result); test_ordinary 93 OK; converge recheck: Converged
- 2026-12-23 — review fix (E5035245651, D1 B): host_progress now checks every first-parent merge against its exact clean base integration on every host path, not only in prefix mode; a merge it refuses raises the host's own maintainer stop (extra content, conflict, outside base) even after a successful installed check and even with no later tick, keeping only the prefix both checks verify with an empty scope; unreadable merge evidence credits nothing; E5035245581/E5035245723 settled by D2 A; approved design unchanged; test_ordinary 94 OK; converge recheck: Converged
- 2026-12-23 — review fix E5036265305/E5036265321 (host only): a first-read writer stop re-proves revisions and agreed progress via read-only inspection; a refused integration reads only prefix transitions, so later unavailable or changed evidence neither erases nor earns credit; stops and empty scope unchanged
- 2026-12-23 — review fix E5037282157/E5037282166 (host only): host_progress and verify_transitions share one cutoff, so a record known to follow a refused integration is never read (a malformed one can't erase T001), while a malformed prefix or unclear record earns no credit; a lost final binding or unreadable final host read withdraws the claimed pending commit and refreshes local Git (dirty stays visible); stops, empty scope and verified progress unchanged; approved design unchanged; test_ordinary 97 OK; converge recheck: Converged
- 2026-12-23 — review fix E5037591761 (host only): a final assignment, GitHub or observation read that can't complete re-proves nothing, so it withdraws earlier confirmed and unproven facts (unknown, not empty) with claimed pending work and refreshes local Git; refusal and writer-stop prefixes, the stop and empty scope unchanged; regressions: 6 resume and 6 save failures before, test_ordinary 98 OK after; full suite 1527 with only the 2 CI-only supply-chain prerequisites; E5037591669: the forged dependency is reused, but code that runs before the host can also replace the host or patch the loader, so no in-process path check proves provenance; docstrings no longer claim it does, and provenance needs a launch boundary (decision requested, not implemented); approval 911b2c9 for design 48ff83d, no drift, installed ordinary.py identical; converge recheck: Converged (14/14 tasks, no gaps)
