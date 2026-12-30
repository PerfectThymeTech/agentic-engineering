---
feature: 473-ask-missing-fact
issue: 473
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

# Gate ledger: 473-ask-missing-fact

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

- 2026-12-29 — design drafted from issue #473, its comment, the report and the records of the live test (sixth run), and the coordinating session's guidance of 2026-12-29. Q-008 of claims-check wasn't asked because of its audience, not its depth
- 2026-12-29 — clarify passed without a question: a scan of scope, data, interaction, edge cases and wording found nothing that issue #473 doesn't settle
- 2026-12-29 — analyze pass 1 with an independent read-only check against the code: 13 findings (9 HIGH, 4 MEDIUM), each with one recommended fix that is in the design. The most important ones: stored conditions stay authoritative, so no decision becomes final by mistake; asked questions are checked by their round and not by audience; Continue works after a round that ended by itself; the direction needs its marker; the finding card gets its answers when it's bound to the review; the example knows its fact by its words. Narrowed: thin projects stay as they are
- 2026-12-29 — analyze pass 2, independent and on the corrected design: 2 findings (HIGH), both fixed: the new answers of the finding card need their own consequences, and DQ-03 must not demand a condition again
- 2026-12-29 — analyze pass 3 on the changed parts: no finding. Every FR and SC has a task; no conflict with the constitution
- 2026-12-29 — analyze passed after 3 pass(es); waiting for approval of the design at 9e976b50 (P473a Q1)
- 2026-12-30 — approved for implementation: P473a Q1: A for the design at 9e976b50 (https://github.com/PerfectThymeTech/agentic-engineering/pull/475#issuecomment-8202711844), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26
- 2026-12-30 — scope compared before implementation: issue #473 with its comment, the design at 9e976b50 and the current artifacts agree; the only addition is a sixth step of the live test in quickstart.md, for a first conversation with few notes, as asked with the approval
- 2026-12-30 — T001: 6 of 9 new tests failed first and pass now, with test_final_decisions (88), test_technology_decisions (74) and test_readable_pages (54). Five tests linked a question next to a condition in words, which is refused now; their condition names the question. Decisions of builds without stored facts keep their linked questions as missing, because those builds didn't tell the two apart
- 2026-12-30 — T002: 8 of 9 new tests failed first and pass now, with test_discovery_answers (80), test_contracts (68), test_live_run_findings (27), test_research_saves (56), test_golden_projects (9), test_readable_pages (54), test_review_fixes (48), test_final_decisions (88) and test_technology_decisions (74). In three tests that save a provisional decision, the person stops the questions first
- 2026-12-30 — T003: 6 new tests failed first and pass now, with test_final_decisions (88), test_technology_decisions (74), test_readable_pages (54) and test_review_fixes (48). Six tests that checked the one-line form were adapted
- 2026-12-30 — T004: 5 new tests failed first and pass now, with test_visible_state (14) and the files of T003. In one commit with T003, because both change the same functions
- 2026-12-30 — T005: 5 new tests failed first and pass now, with test_contracts (68), test_1_3 (43), test_discovery_answers (80), test_mediated (44) and test_sparse_handoff (22)
- 2026-12-30 — T006: 5 of 6 new tests failed first and pass now, with test_golden_projects (9), test_technology_decisions (74) and test_final_decisions (88). On the uploaded draft of the live test, claims-check fails because nobody was asked for Q-008, the condition of its runtime is refused, and that of the platform is accepted once its reason doesn't repeat the question. The model in facts.md (GPT-5.5, data zone EU) is listed on the public page for region availability
- 2026-12-30 — T007: all skill texts have 506,265 characters (506,274 before), arch-orchestrator/SKILL.md 19,351; lint-artifacts --skills and package-skills --layout both --check-only report no problem. While reading arch-clarify one more case came up: a question handed to somebody else after 'I don't know yet' would have been put to the same person again; fixed with a test that failed first. test_final_decisions (88), test_technology_decisions (74) and test_live_run_findings (27) pass
- 2026-12-30 — T008: design, operating guide, test README and changelog describe the new rules; no current text demands the exact phrase or calls a linked question a missing fact
- 2026-12-30 — independent review of T001 to T008 found 11 defects, all reproduced; fixed with tests that failed first. The most important ones: lists near a direction were deleted, a skipped card about a resolved finding couldn't be reopened, something said in the request counted as asking the question, a finished check stayed on the page, and an old objection named another technology than the decision above it. Questions for a role are asked in rounds only, as before; the check before a save says how to start one
- 2026-12-30 — T009: the base has no new commit and #472 isn't merged yet. On c3b18841 all 853 tests in 18 files pass (1 skipped), each file as its own process, at most four at once with low priority; lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only report no problem
