---
feature: 425-workbench-decides-technology
issue: 425
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 5
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: pending
converge_passes: 0
converge_gap_passes: 0
review_rounds: 0
updated: 2026-12-29
---

# Gate ledger: 425-workbench-decides-technology

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Mark a gate as passed only
after its requirements are met. *Who decided* in `REVIEW.md` says what counts
as a person's answer or approval.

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

- 2026-12-28 — clarify round 1: 5 question(s) posted (P425a), each with a recommendation
- 2026-12-28 — plan and tasks drafted on the recommended answers so that they can be read together with the questions, as the coordinating session asked; both gates stay pending until the answers are in
- 2026-12-29 — clarify round 1 answered: P425a Q1: A, Q2: A, Q3: B, Q4: A, Q5: B, in the live session on 2026-12-29. Decided by the coordinating agent under @marvinbuss's standing instruction to apply recommended options (2026-12-24 and 2026-12-25), not by him personally. The basis of Q1 is his own request: 'ask the right qualifying questions to make the decision on its own'
- 2026-12-29 — scope addition with the answers, from the same source: whether AI is needed is a technology decision, too; bike library as fourth example; identity questions ask for the need. Added from the live test files: a source that lists a technology as undecided is not a question
- 2026-12-29 — clarify passed after 1 round(s); the fresh scan found one contradiction about showing a decision without AI, fixed from the answers, and no remaining question
- 2026-12-29 — plan created or updated; tasks created or updated for the answers
- 2026-12-29 — analyze pass 1: 10 findings (6 HIGH, 3 MEDIUM, 1 LOW), 9 from an independent read-only check of the plan against the helper code and 1 from the coverage pass. Each had one recommended fix. The coordinating agent asked on 2026-12-29 to settle such findings by their recommendation, under @marvinbuss's standing instruction; not his personal decisions
- 2026-12-29 — decision Q6 (F1, HIGH): the shared list becomes part of the question bank file in the single-skill package, and --check-only checks both layouts (T009) - that layout already has the maximum of 20 files
- 2026-12-29 — decision Q7 (F2, HIGH): question follow-up hands over an unanswered question and _question_chain follows the link; the old status stays - supersededBy alone is ignored and obsolete breaks the backlog
- 2026-12-29 — decision Q8 (F3, HIGH): after acceptance the comparison stays frozen as today and only the recommendation changes; the accepted decision is never provisional - other changes would invalidate it before CP5
- 2026-12-29 — decision Q9 (F4, HIGH): the Workbench can decide only decision points marked as technology; all others need a person at CP3 - otherwise the command could bypass CP3 for a risk
- 2026-12-29 — decision Q10 (F5, HIGH): facts and prescribed technologies rule candidates out first, then the weighted total decides, on a tie the simpler one - order and totals could contradict each other
- 2026-12-29 — decision Q11 (F6, HIGH): an objection in a first conversation is recorded as the person's statement in the evidence - there is no decision point yet
- 2026-12-29 — decision Q12 (F7, MEDIUM): own task T010 for the way from provisional to accepted
- 2026-12-29 — decision Q13 (F8, MEDIUM): two existing tests with a CP3 card about hosting become decisions of the Workbench (T003)
- 2026-12-29 — decision Q14 (F9, MEDIUM): T006 updates the two test files that expect exactly four example projects
- 2026-12-29 — F10 (LOW), a wrong count, corrected: the bike library notes list seven open points, two of them technologies, not six technologies
- 2026-12-29 — the fixes added edge cases to the spec, so clarify, plan and tasks were reset; a fresh scan found no open question and no changed answer
- 2026-12-29 — analyze pass 2: two LOW findings about wording, fixed; pass 3: no finding
- 2026-12-29 — analyze passed after 3 pass(es); waiting for approval of the design at 44bebd44
- 2026-12-29 — approved for implementation: Q15: A for the design at 44bebd44 (https://github.com/PerfectThymeTech/agentic-engineering/pull/428#issuecomment-8168211475), decided by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, not by him personally. Confirms Q6 to Q14
- 2026-12-29 — scope compared before implementation: issue #425, design at 44bebd44 and current artifacts agree; only ledger and questions changed since. The coordinating session asked for all tasks in this session, with a report after T002
- 2026-12-29 — T009: both new tests failed first (no layout check; exit 0 with too many files). The check also found that the single-skill SKILL.md had 17 characters left, so its note is shorter now. After the change test_contracts (67) and the package test pass, and --check-only reports no problem
- 2026-12-29 — T001: the new test file failed first because the list and the new questions didn't exist. Now 6 tests pass: all codes exist in the bank, none of the 135 questions offers a technology except the licence question, and the four examples lead to the expected technologies. The consequence of QB-INT-02 named a product and was reworded, too
- 2026-12-29 — T002: 5 errors and 6 failures before the change, all for missing behavior (no names_technology, no warning, unanswered questions couldn't be linked). Besides _question_chain, next_batch, the review check QQ-01, the proposals and one check of the example projects had to skip replaced questions. Afterwards test_technology_decisions (14), test_contracts (67), test_1_3 (43), test_research_saves (55), test_discovery_answers (80) and test_golden_projects (9) pass; skill lint clean
- 2026-12-29 — T003: 9 errors and 3 failures before the change, all for missing behavior; the name workbench counted as a person. Afterwards test_technology_decisions (26), test_1_3 (43), test_review_fixes (48) and test_workbench (56) pass, including the two hosting tests that now use a decision of the Workbench. The seeded selection by a person stays valid
- 2026-12-29 — T010: before the change the lifecycle test failed because nothing asked for a new decision once the fact was there. Afterwards test_technology_decisions (29) and test_1_3 (43) pass: provisional save, new cycle, answered fact, changed recommendation and comparison, new decision, named acceptance and save, without a person as author or a CP3 approval
- 2026-12-29 — T004: 8 errors and 1 failure before the change, all for missing behavior; the first-conversation test already passed with existing functions. Afterwards test_technology_decisions (36), test_visible_state, test_review_fixes (48) and test_1_3 (43) pass
- 2026-12-29 — T005: the text tests failed first on the old wording. Afterwards test_technology_decisions (39), test_contracts (67) and test_mediated (44) pass and the skill lint is clean. arch-orchestrator has 19,631 characters; the generated single-skill entry stays below 20,000
- 2026-12-29 — T006: the examples and both checks didn't exist before. Now the recorded facts of all four lead through the shared list to the expected technologies, and service-desk runs to a named acceptance and a save. test_golden_projects (9), test_technology_decisions (44), test_workbench (56) and test_review_fixes (48) pass
- 2026-12-29 — T007: no text outside history sections says that a person selects a technology. Two scripts for live runs that still expected a CP3 dialog for technology were corrected, too
- 2026-12-29 — independent read-only review of the finished code before T008: 2 HIGH and 5 MEDIUM findings, all reproduced by failing tests and fixed. (1) An answered CP3 card of an earlier build blocked the save after a new decision; (2) a rule that mentions a product was taken for a technology decision; (3) a CP3 approval could be added to a decision of the Workbench; (4) pages called a ruled-out option the leader; (5) a provisional decision needed a route to ruled-out options; (6) a closed card was still checked before the save; (7) two tables used a fact that they didn't ask for. Scope compared: no new requirement. One addition to contracts/cli.md: a decision point can state kind: rule, which wins over the option names, because FR-011 can't be met without it; the approved documents stay unchanged
- 2026-12-29 — paused after T007 and the review fixes: T008 waits for the merge of #418. A trial merge with its head ec41055a has one conflict, in CHANGELOG.md; the code merges cleanly
- 2026-12-29 — short product names, asked for by the coordinating session: 9 of 19 short names weren't recognized before. One table-driven test now covers every candidate of technology-decisions.md and the short names, so a new candidate can't be forgotten; the question bank test uses the same pattern instead of its own copy. test_technology_decisions (53), test_golden_projects (9) and test_workbench (56) pass
- 2026-12-29 — design change, asked for by the coordinating session: kind: rule is part of the contract, so it belongs in plan.md, data-model.md and contracts/cli.md and not only in this ledger. Reason: a rule that mentions a product must stay with a person (FR-011). The plan changed after implementation started, so tasks, analyze, approval, implement and converge are pending again; the code is unchanged
- 2026-12-29 — analyze pass 4 on the change: two LOW findings about wording (kind can be missing on new decision points, too; the rejected alternative now also names rules that mention a product), both fixed by their recommendation; pass 5: no finding. T003 already covers the change, so tasks.md stays unchanged
- 2026-12-29 — analyze passed after 5 pass(es); waiting for approval of the design at d4bb4629 (Q16). T008 also waits for the merge of #418
- 2026-12-29 — approved for implementation: Q16: A for the design at d4bb4629 (https://github.com/PerfectThymeTech/agentic-engineering/pull/428#issuecomment-8170400321), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation, not by him personally
- 2026-12-29 — paused after the approval: T008 and converge wait for the merge of #418
- 2026-12-29 — resumed: #418 is merged (f050887a); merge the new base, then T008 and converge. Issue #425, the design approved at d4bb4629 and the current artifacts agree
- 2026-12-29 — T008: merged base f050887a (#418); only CHANGELOG.md conflicted, both entries kept. Complete suite once on f514ce4e, each file as its own process, at most four at low priority: 515 tests in 12 files pass (test_1_3 43, test_contracts 67, test_discovery_answers 80, test_golden_projects 9, test_mediated 44, test_research_saves 55, test_review_fixes 48, test_sparse_handoff 22, test_technology_decisions 53, test_temporary_folders 24, test_visible_state 14, test_workbench 56). lint-artifacts.py --skills, validate-schemas.py --self-check and package-skills.py --layout both --check-only exit with 0
