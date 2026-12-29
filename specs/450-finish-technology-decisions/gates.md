---
feature: 450-finish-technology-decisions
issue: 450
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 2
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: in-progress
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-29
---

# Gate ledger: 450-finish-technology-decisions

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

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-29 — clarify round 1: 3 question(s) posted (P450a), each with a recommendation; everything else follows from issue #450
- 2026-12-29 — agent decision (visual, diagram): no new visual and no diagram - the decision text keeps the block and reading order approved in #425
- 2026-12-29 — plan and tasks drafted on the recommended answers so that they can be read together with the questions, as the coordinating session asked; both gates stay pending until the answers are in
- 2026-12-29 — two independent read-only checks of the draft against the helper code: 15 findings, then 8 on the revision, all worked in. The main changes: at least one recorded deciding fact, a stored mark for early decisions instead of a guess from the current state, accepted records keep an answer that was there at the acceptance, the deciding facts are part of the digest, names are checked before anything is written
- 2026-12-29 — clarify round 1 answered: P450a Q1: A, Q2: A, Q3: A (https://github.com/PerfectThymeTech/agentic-engineering/pull/461#issuecomment-8185460828), decided by the coordinating agent under @marvinbuss's standing approval, not by him personally. Q2 is narrowed: a product fact keeps a decision provisional only if another option would win without it. Two simplifications from the same source: one check before the save for names of test agents in real projects, and the helper writes sections 4 and 9 of the brief completely while older text stays labelled
- 2026-12-29 — both simplifications checked against the code. The artifact check runs before every save and sees every name except the one that confirms the save, which gets the same condition. The direction of a first conversation (#425) stays in section 4 until the first decision point, because there is nothing yet that the helper could write there
- 2026-12-29 — clarify passed after 1 round(s); the fresh scan found no remaining question
- 2026-12-29 — analyze pass 1 with an independent read-only check against the code: 4 findings (3 HIGH, 1 MEDIUM), each with one recommended fix, settled by it. F1: only an assessment after the first decision point starts the full design. F2: a product fact as a condition points to the research entry that couldn't confirm it. F3: the decision keeps the wording of its facts, not only their IDs. F4: open questions of the record concern only the acceptance and don't make the decision provisional. The formal evidence of the plan was added, too
- 2026-12-29 — analyze pass 2 with a second independent check of the changed parts: no finding. Every FR and SC has a task; no conflict with the constitution
- 2026-12-29 — analyze passed after 2 pass(es); waiting for approval of the design at 5fdcea0b (Q4)
- 2026-12-29 — approved for implementation: Q4: A for the design at 5fdcea0b (https://github.com/PerfectThymeTech/agentic-engineering/pull/461#issuecomment-8185930059), decided by the coordinating agent under @marvinbuss's standing approval for plans with a clear recommendation, not by him personally
- 2026-12-29 — scope compared before implementation: issue #450, the design at 5fdcea0b and the current artifacts agree. The coordinating session asked for all tasks without a stop, or a split after T004 if the diff without test data gets larger than about 1,500 lines
- 2026-12-29 — T001 done. First failure: all 11 new tests ended with exit 2 because question answer had no --evidence. After the change test_final_decisions 12, test_contracts 68 and test_technology_decisions 74 pass on the committed code. test_discovery_answers 80, test_review_fixes 48, test_visible_state 26, test_golden_projects 9 and test_mediated 44 passed just before the last correction, which restored how spike and demo cards are read (test_contracts had found that) and are run again later. Added within the design: a question whose file answer no longer holds can be asked again, and the statement that lost a settled conflict does not count.
- 2026-12-29 — T002 done. First failure: scripted answers stayed suggestions (unknown-verify), checkpoint cards refused them, and lint of a real project did not notice the name. After the change test_final_decisions 25, test_contracts 68, test_discovery_answers 80 and test_mediated 44 pass; the last two corrections were in tests only (the expected order in one brief test, a new spike and demo test) and their classes were run again. The tests for a real project first prove that the same save works without such a name.
- 2026-12-29 — T003 done. First failure: 8 of 10 new tests ended with the two refusals of the live test (sparse context; first design needs L2 core coverage). After the change these files pass: test_final_decisions 35, test_sparse_handoff 22, test_contracts 68, test_1_3 43, test_technology_decisions 74, test_review_fixes 48, test_visible_state 26, test_golden_projects 9, test_workbench 56. Found by the save test and fixed within the design: the review asked for a diagram that shows an accepted early decision, although only the context view is required then; that check now starts with the full design. Decided within the design: only a confirmed requirement counts as a fact; a recommendation may name its options when they are created in the same step.
- 2026-12-29 — T004 done. First failure: no function for the text and the missing facts, generated parts and facts that do not count were accepted, and a question in the conditions was not linked. After the change test_final_decisions 47, test_technology_decisions 74, test_review_fixes 48, test_golden_projects 9 and test_visible_state 26 pass. Eleven existing cases used the old text form (deciding facts inside --reason, a question in words) and now use the approved one. A condition in words of an earlier decision repeats its linked question and does not count twice.
- 2026-12-29 — T005 done. First failure: no command for the text, the brief kept Not yet known after a decision, no test notice on generated pages, and a major finding was called CP6. After the change test_final_decisions 57, test_sparse_handoff 22, test_contracts 68 and test_research_saves 55 pass, and the classes of test_technology_decisions, test_visible_state, test_1_3 and test_workbench with outdated expectations pass again. Two of these (test_1_3, test_workbench) decided without naming a fact and had been failing since T004, whose run did not include them. An objection stands below its decision in the brief.
- 2026-12-29 — T006 done. First failure: approve had no --official-docs and the source card offered no approval for the whole project. After the change test_discovery_answers 80, test_final_decisions 65, test_research_saves 55, test_review_fixes 48 and test_visible_state 26 pass. A withdrawal ends the approval for the next page; a page that was already used keeps it, so the cycle can still be saved.
- 2026-12-29 — T007 done. All shared and skill texts have 512179 characters (before 512344) and arch-orchestrator/SKILL.md 19574 (before 19598). lint-artifacts --skills and package-skills --check-only report no problem. New text tests hold each rule to one place; with the existing text tests 28 pass. Found while checking: modes.md and the orchestrator would have stopped the repeated assessment after an early decision; both now say that only other decision points fix it. The sentence about scripted answers in commit-modes.md stays for T010.
- 2026-12-29 — T008 done. test_golden_projects 9, test_technology_decisions 74 and test_final_decisions 71 pass. The new runs passed at once, because the earlier tasks had removed the gates that they check; the two missing facts were the only change to the examples.
- 2026-12-29 — T009 done. A search in the design document, the operating guide, the tests README, the changelog and the skills finds no text that calls an answer of a test agent a proposal or asks for an approval per documentation page. The one exception is the sentence in commit-modes.md, which T010 handles.
- 2026-12-29 — T010: took in the base 0daa9daf without a conflict and without a Workbench file. An independent review of the finished code found 6 major and 4 minor defects and one rare gap; each was reproduced by a failing test (class IndependentReview, 13 failures) and is fixed within the approved design. #455 is not in the base, so the sentence about scripted answers in commit-modes.md stays and is named in the pull request.
- 2026-12-29 — T010: the first complete run on d7025c25 passed in 13 of 14 files; test_discovery_answers found that arch-context described the approval of the documentation before its card, and that its text check did not know --evidence. Both corrected; the complete run is repeated on the corrected commit.
- 2026-12-29 — T010 done on 5e815316: 659 tests in 14 files pass, each file as its own process, at most four at once with low priority: test_1_3 43, test_contracts 68, test_discovery_answers 80, test_final_decisions 83, test_golden_projects 9, test_live_run_findings 27, test_mediated 44, test_research_saves 55, test_review_fixes 48, test_sparse_handoff 22, test_technology_decisions 74, test_temporary_folders 24, test_visible_state 26, test_workbench 56. lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exit with 0. #455 is not in the base; the sentence in commit-modes.md is named in the pull request.
