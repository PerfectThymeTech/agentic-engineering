---
feature: 260-ready-bug-drafts
issue: 260
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 11
accepted_risks: 1
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 3
converge_gap_passes: 0
review_rounds: 12
updated: 2026-12-23
---

# Gate ledger: 260-ready-bug-drafts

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
- I1 (MEDIUM) SC-002 and FR-004 vs an `issue` notice write that fails or can't be confirmed while the PR stays a draft: the summary carries only the neutral line and the PR status may lack the notice (category: inconsistency; location: spec.md SC-002 and FR-004, contracts/readiness-eligibility.md Publication race report; analyze pass 7 at 90840ee, Q15 in P260-a5) — accepted by @marvinbuss on 2026-12-22: the approved design already had this scoped gap and a later sweep republishes the notice; spec.md stays unchanged, no second write is added (Q8: B, Q9: A) ([PR #262 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7971097299))

## History

- 2026-12-21 — clarify round 1: 3 question(s) posted (presentation P260-c1)
- 2026-12-21 — clarify round 1: 3 answered, 0 deferred (P260-c1, https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7917709408); spec updated, later gates stay pending
- 2026-12-21 — clarify passed after 1 round(s); fresh scan found no remaining questions
- 2026-12-21 — plan created or updated
- 2026-12-21 — tasks created or updated
- 2026-12-21 — analyze cycle started: pass 1
- 2026-12-21 — clarify round 1 record (P260-c1, revision 8c66db5, answers PR #262 comment 7917709408) preserved in spec.md Clarifications and commit 2fdf9f6 before analyze replaces questions.md
- 2026-12-21 — analyze pass 1: 2 finding(s) posted as questions (P260-a1)
- 2026-12-21 — analyze pass 1 answers (P260-a1 Q4: A, Q5: A by @marvinbuss, PR #262 comment 7919996690) applied to tasks.md T002
- 2026-12-21 — T002 reworded by analyze remediation: analyze and approval reset to pending
- 2026-12-21 — analyze cycle resumed: pass 2
- 2026-12-21 — analyze round 1 record (P260-a1, revision 714804b, answers PR #262 comment 7919996690) preserved in commit 7e3bcdd before the approval prompt replaces questions.md
- 2026-12-21 — analyze passed after 2 pass(es); waiting for approval
- 2026-12-21 — implementation approval requested (Q6, analyze round 2, design revision 7e3bcdd)
- 2026-12-21 — approved for implementation by @marvinbuss (PR #262 comment 7921093463, design revision 7e3bcdd)
- 2026-12-21 — implement session: T001–T001 (Phase 1: Reproduce the stall)
- 2026-12-21 — T001: reproducer SweepTest.test_converged_bug_draft_is_promoted_like_a_feature fails as expected (bug+sdd:triage draft stays draft, 0 ready writes, empty summary; the same draft with sdd:feature is promoted); 155 other readiness tests pass
- 2026-12-21 — paused after T001: Phase 1: Reproduce the stall done
- 2026-12-21 — resumed: T002 (Phase 2)
- 2026-12-21 — implement session: T002–T002 (Phase 2: User Story 1 — Ready a converged bug fix (P1))
- 2026-12-21 — T002 done: readiness.eligible_request accepts sdd:feature or bug without assess:idea; candidate() and sweep() use it. test_readiness 160/160 OK (T001 now passes); bug parity holds for hold, return, failing checks, open question, revoked approval, author activity and already-ready; failed or incomplete label reads promote and publish nothing. Full suite 1303/1305: the 2 test_supply_chain failures need CI-only tooling and fail identically without this change. No workflow or permission change.
- 2026-12-21 — paused after T002: Phase 2: User Story 1 — Ready a converged bug fix (P1) done
- 2026-12-21 — resumed: T003 (Phase 3)
- 2026-12-21 — implement session: T003–T003 (Phase 3: User Story 2 — Explain a skipped converged draft (P1))
- 2026-12-21 — T003 done: ineligible converged drafts get a Manual action required notice (summary + status, Maintainer named); held/disputed keep their notice; ready PRs stay silent; readiness 164/164, full suite 1307/1309 (2 env-only test_supply_chain)
- 2026-12-21 — paused after T003: Phase 3: User Story 2 — Explain a skipped converged draft (P1) done
- 2026-12-21 — resumed: T004 (Phase 4)
- 2026-12-21 — T004 done: setup.md capability step names sdd:feature or bug without assess:idea; process.md says feature or bug fix and explains the ineligible-issue Manual action required notice; full suite 1307/1309 (2 env-only test_supply_chain)
- 2026-12-21 — implementation complete
- 2026-12-21 — converge pass 1 (full, initial) at 1b7495c (tree a69a3a5, base 8e65ebe, approval a306f65): 42/42 keys checked (FR-001–009, US1/AC1–3, US2/AC1–3, SC-001–004, 3 plan, T001–T004, constitution I–VII, 9 tests), 0 gaps, 0 open tasks; checks: local test_readiness 164/164, check_action_pins OK; CI run 50865504302 attempt 1 (Harness, Project, Dependency review) success; SDD gates run 50865504361 attempt 1 success; next=eligible
- 2026-12-21 — converged after 1 pass(es); tests green
- 2026-12-21 — review round 1: 1 applied, 0 rejected, 0 escalated; preserved the uncertain ready-attempt notice after closing-issue eligibility changes (T003). Readiness tests: 165/165 passed. Harness: 1308/1310 passed; the dependency-review action and PSScriptAnalyzer 1.24.0 test prerequisites were unavailable.
- 2026-12-21 — review round 2: 1 applied, 0 rejected, 1 escalated; fixed the ineligible-issue handoff after a manual ready transition (T003), and left the approved plan unchanged pending a maintainer decision. Readiness: 166/166 passed; action pins passed. Harness: 1309/1311 passed; the pinned dependency-review action and PSScriptAnalyzer 1.24.0 test prerequisites were unavailable.
- 2026-12-21 — review round 3: 1 applied, 0 rejected, 0 escalated; suppressed the ineligible-issue fallback when a publication read sees a ready PR (T003). Readiness: 166/166 passed; PR state: 100/100 passed; action pins passed. Harness: 1309/1311 passed; the pinned dependency-review action and PSScriptAnalyzer 1.24.0 test prerequisites were unavailable.
- 2026-12-21 — review round 4: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — review fix (maintainer request, PR #262 comment 7928439663, E5007528195, T003): publish_handoff suppresses the fallback on the original issue kind, so a returned or held rendering of an ineligible draft made ready during publication prints nothing; disputed and uncertain unchanged. Regression failed before the fix (Held summary), passes after; test_readiness 166/166, test_pr_state 100/100 (6de8648)
- 2026-12-21 — plan.md updated (maintainer request, PR #262 comment 7928439663, E5006867660): Technical Context names lint/format (none configured; git diff --check) and the Harness CI commands per constitution Technology Constraints; tasks, analyze, approval, implement and converge reset to pending
- 2026-12-21 — tasks rechecked against the updated plan: tasks.md unchanged (T001–T003 already name python3 -m unittest discover -s tooling/tests -v from Harness checks; no task touches workflows, so check_action_pins.py adds no task check); size: 4 tasks, 2 story phases, no limits exceeded
- 2026-12-21 — tasks created or updated
- 2026-12-21 — analyze cycle restarted after the plan change: pass 3; the Q6 approval for design revision 7e3bcdd is superseded and not carried forward
- 2026-12-21 — approval round 2 record (Q6, design revision 7e3bcdd, approval PR #262 comment 7921093463, ledger commit a306f65) preserved before the new approval prompt replaces questions.md
- 2026-12-21 — analyze pass 3 at ebe52b0: 0 findings (scan {revision ebe52b0, pass 3, finding_ids []}; decisions.py: no dispositions); plan now names lint/format and the Harness CI commands (constitution Technology Constraints); FR-001–FR-009 and SC-001–SC-004 still map to T001–T004; size 4 tasks, 2 story phases, no limits exceeded; checklists 0 unchecked
- 2026-12-21 — analyze passed after 3 pass(es); waiting for approval
- 2026-12-21 — implementation approval requested (Q7, analyze round 3, design revision ebe52b0)
- 2026-12-21 — review round 5: 0 applied, 0 rejected, 1 escalated
- 2026-12-21 — approved for implementation by @marvinbuss (PR #262 comment 7929025698, design revision ebe52b0)
- 2026-12-21 — implementation complete: T001–T004 already ticked under the ebe52b0 design (plan change was policy/CI text only); convergence rechecks 6de8648
- 2026-12-21 — converge pass 2 (full, after re-approval) at 7fbdbf2 (tree 559a110, base 8e65ebe, approval c14f5b5 for design ebe52b0): 47/47 keys checked (FR-001–009, US1/AC1–3, US2/AC1–3, SC-001–004, 4 plan incl. lint-ci-policy, T001–T004, constitution I–VII, 13 regression tests incl. 6de8648 ready-during-sweep and uncertain-survives), 0 gaps, 0 open tasks; checks: local test_readiness 166/166, check_action_pins OK, git diff --check clean; CI run 50917513190 attempt 1 (Harness, Project, Dependency review) success. SDD gates not counted: it checks this ledger's merge state and 3 escalated review threads awaiting human triage; next=eligible
- 2026-12-21 — converged after 2 pass(es); tests green
- 2026-12-21 — review round 6: 2 applied, 0 rejected, 2 escalated; verified existing fixes d75bf75 and 6de8648; no plan or behavior change
- 2026-12-21 — review round 7: 1 applied, 1 rejected, 0 escalated; removed the stale clarification note and recorded the maintainer dismissal of the superseded status finding
- 2026-12-21 — review round 8: 0 applied, 0 rejected, 3 escalated
- 2026-12-22 — plan.md updated (maintainer request, PR #262 comment 7932420304): E5009379860 adds the Principle VII rejected-alternatives table from research R1–R4; E5009379866 and E5009459585 specify one guarded publication-race cleanup (research R7: GitHub ignores If-Match on PR PATCH, so publish_handoff reconciles only the exact issue handoff it wrote, keeps concurrent edits, never restores the whole body or writes over a moved revision). spec.md unchanged: the fix restores the contract's ready row. tasks, analyze, approval, implement and converge reset to pending; the Q7 approval for ebe52b0 is superseded
- 2026-12-22 — tasks created or updated: added T005 (Phase 5, publication race regression then fix in status_block.publish_handoff); T001–T004 unchanged; size: 5 tasks, 2 story phases plus setup, polish and review-fix phases
- 2026-12-22 — analyze cycle restarted after the plan change: pass 4; the Q7 approval for design revision ebe52b0 is superseded and not carried forward
- 2026-12-22 — tasks: Phase 5 heading names User Story 2 so size.py can group T005 [US2] (no task wording change)
- 2026-12-22 — approval round 3 record (Q7, design revision ebe52b0, approval PR #262 comment 7929025698, ledger commit c14f5b5) preserved before the analyze round 4 questions replace questions.md
- 2026-12-22 — analyze pass 4: 7 finding(s) posted as questions (P260-a4, Q8-Q14, revision c9dcedd)
- 2026-12-22 — analyze round 4 answers (P260-a4 Q8: B, Q9: A, Q10: A, Q11: A, Q12: A, Q13: A, Q14: A by @marvinbuss, PR #262 comment 7942831493, presented revision c9dcedd); decisions.py: 7 settled, 0 reply issues; Q8 B controls: no automatic cleanup write; Q9-Q12 and Q14 apply only where consistent with no second write; Q13 and the cleanup parts of Q14 are inapplicable
- 2026-12-22 — analyze round 4 record (P260-a4, revision c9dcedd, scan pass 4 D1 U1 D2 U2 I1 D3 C1, answers PR #262 comment 7942831493) preserved in commit 391ddd3 before analyze round 5 replaces questions.md
- 2026-12-22 — plan changed (Q8: B): publication race is reported, never cleaned up; at most one body PATCH, race line only on a confirmed trust snapshot and exact handoff region, neutral line on unknown state; residual stale notice documented in plan, research R7, contract, data model and quickstart; spec unchanged; tasks, analyze, approval, implement and converge reopened, Q7 approval for ebe52b0 stays superseded
- 2026-12-22 — T005 reworded for the race report (one PATCH, zero cleanup writes, no tracking write on untracked and tracked PRs, retarget, exemption, CRLF, hold, return, moved region, failed read, applied-then-raised PATCH, return to draft)
- 2026-12-22 — tasks regenerated: T001-T004 done, T005 open
- 2026-12-22 — analyze pass 5 (revision 0da8e41, independent review): 7 finding(s) I1 I2 I3 U1 I4 I5 C1; I2 fixed per Q12 A (existing draft fallback prints the pre-write rendering), I3 and U1 per Q9 A (attempted PATCH, unusable readback = unknown state), I4 and C1 per Q14, Q10 and Q11 A (at most one PATCH, independent guard tests, controls), I5 per the maintainer's honest-residual instruction (comment 7942831493); I1 (SC-002 vs a failed or unconfirmed write) needs a human
- 2026-12-22 — T005 reworded for pass 5 fixes (independent guard tests, unusable readback, unapplied PATCH, controls); analyze and approval stay pending
- 2026-12-22 — analyze pass 6 (revision 01bc86c, independent review): U1 I4 I5 resolved; I2 (changed round with matching revision) fixed per Q12 A, I3 (Held rendering) and new I6 (exempt draft no longer in scope) per Q9 A, C1 (no tracking-label or comment write) per Q14 A; T005 reworded; I1 still needs a human
- 2026-12-22 — analyze pass 7 (revision 90840ee, independent review): I2 I3 C1 I6 resolved; no new findings; I1 (SC-002 vs an unconfirmed write while still draft) remains for a human
- 2026-12-22 — analyze pass 7: 1 finding(s) posted as questions (P260-a5, Q15, revision 90840ee)
- 2026-12-22 — review round 9: 0 applied, 0 rejected, 2 escalated
- 2026-12-22 — analyze round 5 answer (P260-a5 Q15: B by @marvinbuss, PR #262 comment 7971097299, presented revision 90840ee; presentation and ready set verified, sole writer, design unchanged since 90840ee); decisions.py routes the risk option to the human-only rule (reply issue: risk acceptance), applied as the explicit acceptance of I1 (MEDIUM) with its reason; spec.md unchanged; R7 and the contract document the accepted limitation; no plan or task change, so tasks stay done
- 2026-12-22 — analyze pass 8 (revision 532ce6c, independent review): 4 finding(s) I7 I8 U3 I9; I7 fixed per Q15 B (accurate republish wording in R7 and the contract), I8 per the maintainer's instruction to preserve uncertain behavior (comment 7932420304), U3 per Q9 A (a readback missing a compared revision field is unusable), I9 per R4 and FR-007 (performance goal scoped to the approved trust-check reads); I1 stays resolved by the accepted risk
- 2026-12-22 — plan.md changed (performance goal, unusable readback definition): tasks reopened; T005 reworded for U3; analyze and approval stay pending
- 2026-12-22 — tasks confirmed against the revised plan
- 2026-12-22 — analyze pass 9 (revision 9c9f9a1, independent review): I8 I9 resolved; I7 (republish needs a successful publication) fixed per Q15 B, U3 (omitted body on the draft path) fixed per Q9 A; no new findings; I1 stays resolved by the accepted risk
- 2026-12-22 — plan.md changed (unusable readback covers an omitted body): tasks reopened; T005 reworded; analyze and approval stay pending
- 2026-12-22 — tasks confirmed against the revised plan
- 2026-12-22 — analyze pass 10 (revision b73ddad, independent review): I7 U3 resolved; new I10 (R7 widened the accepted gap to any later publication failure) fixed per Q15 B by limiting it to its accepted scope; I1 stays resolved
- 2026-12-22 — analyze pass 11 (revision da48b6c, independent review): clean; I10 resolved
- 2026-12-22 — round 5 record (P260-a5, revision 90840ee, reply comment 7971097299) preserved in commits 1684ffa and 532ce6c
- 2026-12-22 — analyze passed after 11 pass(es); waiting for approval
- 2026-12-22 — implementation approval requested (Q16, analyze round 6, design revision da48b6c5a85051cf3a521b22aa3cd9d130aa5554)
- 2026-12-22 — review round 10: 0 applied, 0 rejected, 3 escalated
- 2026-12-22 — approved for implementation by @marvinbuss (Q16: A, PR #262 comment 7972428185, design revision da48b6c5a85051cf3a521b22aa3cd9d130aa5554; head 5b6af00 verified, design files unchanged since da48b6c, sole writer)
- 2026-12-23 — T005 done: publish_handoff sends at most one issue body PATCH; a ready readback with the trust snapshot and byte-identical handoff region gets the race line, any other ready, raised or unusable outcome gets the neutral line, with no notice or second write; return to draft keeps the fallback; test_readiness 173 OK, test_pr_state 100 OK, full suite 1429 with only the 2 environment-only test_supply_chain failures
- 2026-12-23 — implementation complete
- 2026-12-23 — converge pass 3 (full, initial after re-approval) at 6c42908 (tree f79003d, base b909f9e, approval 9fd0e58 for design da48b6c): 51/51 keys checked (FR-001–009, US1/AC1–3, US2/AC1–3, SC-001–004, 5 plan incl. publication-race, T001–T005, constitution I–VII, 15 regression tests incl. 7 T005 race tests and test_pr_state publish_handoff), 0 gaps, 0 open tasks; checks (local, same tree): unittest discover 1429 run with only the 2 CI-fixture test_supply_chain tests failing (DEPENDENCY_REVIEW_ACTION and PSScriptAnalyzer exist only in CI; inputs outside this feature), test_readiness 173 OK, test_pr_state 100 OK, check_action_pins OK, git diff --check clean; contract race and neutral texts match ISSUE_RACE and ISSUE_UNCONFIRMED; no .github change. Not counted: CI and SDD gates on the pushed head (required, run after the single push); docs/setup.md intro wording stays with the escalated review thread awaiting a triage: decision; next=eligible
- 2026-12-23 — converged after 3 pass(es); tests green
- 2026-12-23 — readiness left to the maintainer: Q16 approval comment 7972428185 asks not to change readiness, reviewer decisions or thread states; 3 review threads from round 10 remain escalated
- 2026-12-23 — review round 11: 5 applied or verified, 2 rejected, 1 escalated; corrected the cloud readiness introduction, verified the approved plan, both landed T005 fixes and the Analyze status, and left the stale authored PR summary open for the maintainer
- 2026-12-23 — review round 12: 1 applied, 0 rejected, 0 escalated; verified the maintainer-refreshed PR #262 description for E5025286161 at 88f7247268c2: shared eligibility, T005 publication behavior, tests and docs, all five tasks complete, Fixes #260 and final Refs #260; no code or PR body edit
