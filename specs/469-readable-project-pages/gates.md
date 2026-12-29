---
feature: 469-readable-project-pages
issue: 469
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

# Gate ledger: 469-readable-project-pages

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

- 2026-12-29 — design drafted from issue #469 and the coordinating session's guidance of 2026-12-29 (short_summary is built here, #468 calls it; one separate fix for PROJECT_PATH_RE); an independent check against the helper led to corrections for drafts without Python, commit blocks, generated lines in EV-06 and findings with a decision
- 2026-12-29 — clarify round 1: 2 question(s) posted (P469a), each with a recommendation; everything else follows from issue #469
- 2026-12-29 — clarify round 1 answered: P469a Q1: A, Q2: A (https://github.com/PerfectThymeTech/agentic-engineering/pull/471#issuecomment-8195885451), decided by the coordinating agent under @marvinbuss's standing approval. Q2 is narrowed: only a component inside the solution counts, and with a decision but no such component the status page says it in one line
- 2026-12-29 — clarify passed after 1 round(s); the fresh scan found no remaining question. The one line on the status page also appears for a decision point without a record, because a first conversation often ends there
- 2026-12-29 — analyze pass 1 with an independent read-only check against the code: 4 findings (2 HIGH, 2 MEDIUM), each with one recommended fix. F1 (HIGH): an open finding of a saved project that the changed check no longer reports would stop the second review; the check before settling accepts it now. F2 (MEDIUM): the same evidence in an option, a decision and the brief gives separate findings. F3 (HIGH): the spec promised to keep a person's text everywhere; the context summary is now named as the exception and replaced once. F4 (MEDIUM): no change needed, a full design can't be saved without a container view, and that is made of components; the plan says so
- 2026-12-29 — analyze pass 2 on the changed parts: no finding. Every FR and SC has a task; no conflict with the constitution
- 2026-12-29 — analyze passed after 2 pass(es); waiting for approval of the design at e9e0b7de (Q3)
- 2026-12-29 — approved for implementation: P469b Q3: A for the design at e9e0b7de (https://github.com/PerfectThymeTech/agentic-engineering/pull/471#issuecomment-8196252919), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26
- 2026-12-29 — scope compared before implementation: issue #469, the design at e9e0b7de and the current artifacts agree; the coordinating session asked for all tasks without a stop
- 2026-12-29 — T001: 12 new tests failed first because short_summary and --upload-to didn't exist, and pass now with test_discovery_answers (80), test_visible_state (14) and test_live_run_findings. The label is 'Decisions' instead of the planned 'Decided', because an open decision stands there too
- 2026-12-29 — T002: 14 new tests failed first (missing sections, old wording, no context-summary page) and pass now. All other Workbench test files ran once with it; 8 tests that checked the old headings and wording or let an agenda name findings were adapted
- 2026-12-29 — T003: 3 of 5 new tests failed first and pass now, with test_review_fixes (48), test_golden_projects (9) and test_technology_decisions (74). On the registers of the live test the check reports the sentence about Dataverse and nothing else; Azure SQL in the same sentence is reported, too, because no cited evidence names it
- 2026-12-29 — T004: 9 new tests failed first and pass now, with test_visible_state (14), test_contracts (68), test_final_decisions (88), test_golden_projects (9), test_workbench (56), test_1_3 (43) and test_review_fixes (48). An open CV-01 finding of a saved project is settled by the second review of the next cycle. The example rich-context has no finding before its cycle any more, so its expected outcome changed, too
- 2026-12-29 — T005: a location with 5,000 slashes ran into the 60-second limit first and takes well under a second now; 14 typical and odd paths give the same result as before
- 2026-12-29 — T006: 4 new tests failed on the old texts and pass now; lint-artifacts --skills and package-skills --layout both --check-only report no problem; all skill texts have 506,471 characters (511,733 before), arch-orchestrator/SKILL.md 19,330 (19,593 before). The shared standard names the upload card as a process control, and onboarding no longer records an exception without a Workspace
- 2026-12-29 — T007: the documents name the generated pages, the card before the upload, EV-07 and the new meaning of CV-01; no current text calls one of the three pages written by hand
- 2026-12-29 — independent review of T001 to T007 found 4 defects, all reproduced and fixed with 6 tests that failed first: waiting CP3 and CP5 decisions were missing on the pages, a variable in the loop over proposed records replaced the open questions, EV-06 reported other common product names, and IDs in a quoted sentence stood in the first column. Three tests of the old texts were adapted
- 2026-12-29 — T008: the base has no new commit and #468 isn't merged yet, so there is nothing to replace. On 70ce21e0 all 755 tests in 16 files pass (1 skipped), each file as its own process, at most four at once with low priority; lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only report no problem
