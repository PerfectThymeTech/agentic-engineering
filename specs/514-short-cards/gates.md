---
feature: 514-short-cards
issue: 514
awaiting: agent
clarify: passed
clarify_rounds: 0
plan: done
tasks: done
analyze: passed
analyze_passes: 2
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 2
converge_gap_passes: 1
updated: 2026-12-30
---

# Gate ledger: 514-short-cards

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

- 2026-12-30 — design drafted from issue #514 with its comment, the log and the archives of the eighth live run, and the coordinating session's guidance of 2026-12-30. Base c5ec3523 with #516
- 2026-12-30 — clarify passed without a question: a scan of scope, interaction, edge cases and wording found nothing that the issue doesn't settle, except the points that come with the approval
- 2026-12-30 — analyze pass 1 with an independent read-only check against the code: 21 findings (8 HIGH, 13 MEDIUM). 19 are fixed in the design; two stay as they are: the live test follows the merge, because a package is only built from the merged branch, and the first sentence of a cycle is only checked there
- 2026-12-30 — analyze pass 2 on the corrected design and against #527 and #530: 2 findings fixed (an accepted record has its entry in its own history; what is switched on for the project belongs into the first line). No open finding; every FR and SC has a task; no conflict with the constitution
- 2026-12-30 — analyze passed after 2 pass(es); waiting for approval of the design at 1f151aac (P514a Q1)
- 2026-12-30 — approved for implementation: P514a Q1: A for the design at 1f151aac with all 11 points and the fixes for the eight HIGH findings (https://github.com/PerfectThymeTech/agentic-engineering/pull/531#issuecomment-8227191859), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26
- 2026-12-30 — scope compared before implementation: issue #514 with its comments, the design at 1f151aac and the current artifacts agree; #527 and #530 follow before the full suite
- 2026-12-30 — T001 and T002 in one commit, because both change round_summary and what it uses: 19 new tests in test_short_cards failed first and pass now. The older tests of the long text check the complete list instead: test_readable_pages (54), test_deciding_facts (40), test_missing_facts (61), test_visible_state (14), test_live_run_findings (30), test_research_saves (57), test_discovery_answers (80), test_direct_upload (52) and test_save_block (56) pass. With the archived records of the live run the two lines have 59 words instead of 280 (C001) and the whole card 66 (C002, before 192 without target and note). Names are cut at 40 characters, below the 60 of the design, so that the longest card stays short, too
- 2026-12-30 — T003 done: 4 new tests failed first and pass now. Every run of the save block checks that a saved cycle or project names the next conversation and that no other run does; test_save_block (57), test_direct_upload (52) and test_short_cards pass
- 2026-12-30 — T004 done: skill texts 503481 characters (limit 503487), arch-orchestrator/SKILL.md 19211 (limit 19295); lint-artifacts --skills and package-skills --layout both --check-only ok; 4 new tests in SkillTexts failed first and pass now; test_contracts (68), test_direct_upload (52), test_visible_state (14), test_live_run_findings (30), test_readable_pages (54), test_short_cards (25) pass
- 2026-12-30 — Independent review of the implementation: 10 findings (7 medium, 3 low), all fixed; 9 tests failed first. An answer to a handed-over question counts once; cancelled and rejected experiments and demos aren't new; without AI its platform isn't open; two decisions about one technology keep their names; the question of a contradiction counts once; a pending draft stays in its conversation; after Not now the message says how to go on; no-current-render is no warning; a draft without projectId has no sentence; the list has role and owner. The example in contracts/cli.md now has the order of the output (folders before the sentence). Skill texts 503481, arch-orchestrator/SKILL.md 19278. test_short_cards (31), test_visible_state (14), test_contracts (68), test_direct_upload (52), test_readable_pages (54), test_deciding_facts (40) pass
- 2026-12-30 — The base with #530 and main 2.9.1 (3e2bb60d) is taken in. Conflicts by hand: CHANGELOG.md (both entries stay) and the long text in workbench.py (its line 'Tried and shown' is now in the complete list). test_final_decisions (93), test_short_cards (31), test_missing_facts (63), test_technology_decisions (74), test_readable_pages (54) pass. #527 follows before the full suite
- 2026-12-30 — Review by Copilot at c05f91da: 1 finding, fixed test-first. After a new project, the terminal and the closing message say Run instead of Continue, for the first cycle
- 2026-12-30 — Spec-conformance review at c05f91da: 5 findings. Fixed: the list of waiting questions is no longer in the output of question budget, start and continue; without the helper, Not now shows every open point of the registers; the first cycle of a new project starts with Run. Measured for SC-001 with target and note, both archived records with 82 files: C001 4 lines and 115 words, C002 4 lines and 75 words. Open until #527 is taken in: what a cycle switches on for the project. test_short_cards (31), test_deciding_facts (40), test_discovery_answers (80), test_contracts (68) pass
- 2026-12-30 — The base with #527 (2e368f79) is taken in; one conflict by hand in open_points. What a cycle switches on for the project stands on the first line and in the complete list, test-first (last finding of the spec-conformance review). Skill texts 502988 (limit 503487), arch-orchestrator/SKILL.md 19252 (limit 19295, the base had 19326). test_optional_work (16), test_short_cards (32), test_contracts (68), test_visible_state (14) pass. The complete run follows in CI with #537 instead of on this PC, by decision of the coordinating agent
- 2026-12-30 — The base with the shorter converge text (#534, #538) and with #537 (31d039ef) is taken in without a conflict. Project checks now runs every Workbench test; by decision of the coordinating agent it replaces the complete run on this PC
- 2026-12-30 — T005: Project checks and Harness checks passed on 21e7faa6 (https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/52823007616): 1001 Workbench tests in 22 files, 12 of them Windows-only and skipped there. The 14 Windows tests pass on this PC at the same commit (discover -k OnWindows -k on_windows -k LocalWriters, 220 s)
- 2026-12-30 — converge pass 1 at 21e7faa6 (63 keys, 6 checks passed): next=repair. Open gap: plan:skills-and-documents, LOW, docs/implementation-design.md section 28.6 still describes short_summary as the long text; T004 is reopened
- 2026-12-30 — T004 repaired: sections 25 and 28.6 of docs/implementation-design.md describe the two lines and the complete list; a new test failed first and passes now
- 2026-12-30 — final-reassessment {"type":"full","changes":"Issue #514 with its comments, the design approved at 1f151aac (P514a Q1) and the full diff to the base 31d039ef agree: no gap, no new requirement; only cowork/architecture-workbench and this feature directory change. Since pass 1 only docs/implementation-design.md (sections 21.3 and 28.6) and its test changed. Evidence: Project checks and Harness checks passed on bf095ec4 (https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/52825267180); the 14 Windows tests that CI skips, the skill lint, the schema check and the package check passed on this PC at bf095ec4. Which text Cowork folds (FR-005, FR-010) needs the live test after the merge, as planned.","request":{"selection":{"snapshot":{"feature":"514-short-cards","approval":"commit:d376e5c08e4083ebccde4e9b1c2b8fe9205f0f1c","head":"commit:bf095ec4bd9c105016e754389ebb9e7b5bf901bc","base":"commit:31d039efd99787e40b35e6a07a376b85424ea285","tree":"commit:09a716b0abf24e8f95d5944c7f1e64329aea2860","inputs":{"spec":"sha256:8006d5339f21888cce4024bd0af5ec4bf50ba082e5d57dd51c9c85e572110ee8","plan":"sha256:4e468933cf356f8e99d0c0ec6058be504704a6eb26ede795e17ef975abf7e230","tasks":"sha256:747b1e8080bca507bb6fd3f8364cef97f5c0762b5768dd9264e22030ff22614e","constitution":"sha256:69090ccbe02e28cdcc41ddbefeb49c7c9c35d4acaa6f2454c72a06142d3d3b7e"}},"sources":{"requirements":["FR-001","FR-002","FR-003","FR-004","FR-005","FR-006","FR-007","FR-008","FR-009","FR-010","FR-011"],"acceptance":["US1/AC1","US1/AC2","US1/AC3","US1/AC4","US1/AC5","US2/AC1","US2/AC2","US2/AC3","US3/AC1","US3/AC2","US3/AC3"],"success":["SC-001","SC-002","SC-003"],"plan":["plan:two-lines","plan:end-of-a-round","plan:terminal","plan:skills-and-documents"],"tasks":["T001","T002","T003","T004","T005"],"constitution":["constitution:specification-before-code","constitution:humans-own-decisions","constitution:test-first","constitution:one-issue-one-branch","constitution:separation-of-duties","constitution:secure-by-default","constitution:simplicity-and-traceability"],"tests":["test:1-3","test:contracts","test:deciding-facts","test:direct-upload","test:discovery-answers","test:final-decisions","test:golden-projects","test:live-run-findings","test:mediated","test:missing-facts","test:optional-work","test:readable-pages","test:research-saves","test:review-fixes","test:save-block","test:short-cards","test:sparse-handoff","test:technology-decisions","test:temporary-folders","test:test-projects","test:visible-state","test:workbench"]},"checks":["Project checks","Harness checks","windows-tests","skill-lint","schema-check","package-check"]},"ordinal":2,"open_tasks":[],"gaps":[],"matches":[],"applicable":{"Project checks":{"environment":"merge","run":52825267180,"attempt":1},"Harness checks":{"environment":"merge","run":52825267180,"attempt":1}},"results":{"Project checks":{"outcome":"success"},"Harness checks":{"outcome":"success"},"windows-tests":{"outcome":"success"},"skill-lint":{"outcome":"success"},"schema-check":{"outcome":"success"},"package-check":{"outcome":"success"}}},"approval":"commit:d376e5c08e4083ebccde4e9b1c2b8fe9205f0f1c","snapshot":"snapshot:b58241d33749cc98c1b48ee079b942d8da3832e94e0aeab8eb3125dca1d940b7","pass":2}
- 2026-12-30 — converged after 2 pass(es); tests green
