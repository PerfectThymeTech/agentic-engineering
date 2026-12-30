---
feature: 512-ask-every-deciding-fact
issue: 512
awaiting: agent
clarify: passed
clarify_rounds: 0
plan: done
tasks: done
analyze: passed
analyze_passes: 3
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: in-progress
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-30
---

# Gate ledger: 512-ask-every-deciding-fact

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

- 2026-12-30 — design drafted from issue #512, the log and the archives of the eighth live run and the coordinating session's guidance of 2026-12-30. Cause: without a recorded decision the helper knows no deciding fact; Q-007 of claims-check was marked for the customer and linked to nothing, and the question about the steps didn't exist
- 2026-12-30 — clarify passed without a question: a scan of scope, data, interaction, edge cases and wording found nothing that issue #512 doesn't settle
- 2026-12-30 — analyze pass 1 with an independent read-only check against the code: 9 findings (7 HIGH, 2 MEDIUM), each with one recommended fix that is in the design
- 2026-12-30 — analyze pass 2, independent and on the corrected design: 2 findings (HIGH), both fixed in the design
- 2026-12-30 — analyze pass 3 on the changed parts: no finding. Every FR and SC has a task; no conflict with the constitution
- 2026-12-30 — analyze passed after 3 pass(es); waiting for approval of the design at 3f136852 (P512a Q1)
- 2026-12-30 — approved for implementation: P512a Q1: A for the design at 3f136852 with the fixes for all nine HIGH findings (https://github.com/PerfectThymeTech/agentic-engineering/pull/516#issuecomment-8219173055), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26
- 2026-12-30 — scope compared before implementation: issue #512, the design at 3f136852 and the current artifacts agree; the base with #504 is taken in
- 2026-12-30 — T001: 7 new tests failed first and pass now. The calls of question start in six older test files state that the round is about none
- 2026-12-30 — T002: 6 new tests failed first and pass now, with test_missing_facts (61), test_discovery_answers (80), test_research_saves (56), test_contracts (68), test_live_run_findings (27), test_readable_pages (54) and test_visible_state (14). In one commit with T001, because both change the same functions
- 2026-12-30 — T003 done: 7 new tests in NamedEverywhere failed first and pass now; test_deciding_facts (20), test_visible_state (14), test_readable_pages (54), test_direct_upload (49), test_sparse_handoff (22), test_workbench (57), test_final_decisions (90) pass
- 2026-12-30 — T004 done: 5 new tests in TheExamples failed first and pass now; test_golden_projects (9), test_deciding_facts (25), test_live_run_findings (27), test_technology_decisions (74), test_missing_facts (61) pass. The archived records of the live run (claims-check C001 and C002) fail the new check, and the card about the documentation passes no-technology-question
- 2026-12-30 — T005 done: skill texts 505697 characters (limit 505706), arch-orchestrator/SKILL.md 19294 (limit 19295); lint-artifacts --skills and package-skills --layout both --check-only ok; test_missing_facts (61), test_visible_state (14), test_technology_decisions (74), test_readable_pages (54), test_final_decisions (90), test_discovery_answers (80) and the 2 new tests in SkillTexts pass. The commands of the skills are checked against the helper's parser
- 2026-12-30 — Independent review of the implementation: 8 findings, 7 fixed with 7 new tests that failed first (a closed topic no longer blocks a fact that decides; no AI needs its own reason; the cards name what a provisional technology waits for; a later cycle also needs technology; an unprompted guess counts as not asked; narrower pattern for licence plans; decides accepts only deciding facts; no wrong depth warning). For ask after a decision the sentence in technology-decisions.md was corrected, not the behaviour. test_deciding_facts (34), test_technology_decisions (74), test_discovery_answers (80), test_sparse_handoff (22), test_golden_projects (9), test_contracts (68), test_missing_facts (61), test_research_saves (56) pass
- 2026-12-30 — The complete suite passed on 6a2ac9ca (923 tests, 20 files). #517 was merged meanwhile, so the base is taken in now and the suite runs again on the final code
- 2026-12-30 — Review by Copilot at 2c13f5c0: 1 finding, fixed test-first. Closing the topic AI needs a reason and its source (FR-006)
- 2026-12-30 — T006: the complete suite passed on fa82ed74 with the base at d5c99180: 929 tests in 20 files, each file its own process, 3 at once with low priority; lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exit 0
