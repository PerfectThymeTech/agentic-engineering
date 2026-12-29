---
feature: 434-fix-live-run-findings
issue: 434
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
implement: pending
converge: pending
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-29
---

# Gate ledger: 434-fix-live-run-findings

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

- 2026-12-29 — agent decision (visual): no new visual and no diagram - only the order of the questions in an existing card changes
- 2026-12-29 — clarify scan 1: no open question. Issue #434 states what is expected for each point, including Skip whichever button was used; the approval confirms the new arguments of meeting and the changed Skip rule
- 2026-12-29 — analyze pass 1: two findings, both fixed before any approval: arch-orchestrator/SKILL.md also asks for the check before the last draft review (MEDIUM), and implementation-design.md also states the old reschedule rule (LOW)
- 2026-12-29 — analyze pass 2: no findings. AC-001: T001, T002, T008; AC-002: T001, T003, T008; AC-003: T001, T004, T008; AC-004: T001, T005, T006, T008; AC-005: T001, T006, T008; AC-006: T001, T005, T008; AC-007: T001, T006, T008; AC-008: T007, T008. No conflict with the constitution
- 2026-12-29 — analyze passed after 2 passes; waiting for approval of the design at 35c96dc1
- 2026-12-29 — design approved (spec, plan and tasks at 35c96dc1) by the coordinating session under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/438#issuecomment-8179317606 . Not his personal decision; approved_by names the person who gave that approval. It includes the update of an existing meeting pack in place and the changed Skip rule, and doesn't cover merging. The comment has one hint for the wording of T006: say that a skipped question stays in the list of open questions
- 2026-12-29 — scope check before implementation: issue #434, the design approved at 35c96dc1 and the diff agree; only the design, questions and ledger changed so far, and no impact was added. Base dda84891 merged; its files equal c98a9416
- 2026-12-29 — T001: on the unchanged code 16 of the 17 cases in test_live_run_findings.py fail, each for its own reason: meeting has no --date or --title, a draft's date is ignored and a wrong one accepted, the committed agenda still lists a finding closed in the last round, the card names answered questions first, and the texts miss the new rules. The case for a draft without a pack describes behavior that stays and passes
- 2026-12-29 — T002: the six cases for AC-001 pass. meeting --date and --title check the open cycle and both values before the first write; an existing pack keeps its folder, and only meeting.json and the manifest change, also after the last review
- 2026-12-29 — T003: the cases for AC-002 and the 48 tests of test_review_fixes.py pass. An import takes the date and title of the bound pack into the manifest's nextMeeting, after the same checks as meeting; a draft without a pack keeps the record's meeting
- 2026-12-29 — T004: both cases for AC-003 pass. The findings table is gone from the agenda template; the generated part lists the open findings, and authored text may name one without its status or severity
- 2026-12-29 — T005: the cases for the order (AC-006) and for the error without --draft (AC-004) pass, and so do the 26 tests of test_visible_state.py
- 2026-12-29 — T006: the remaining cases for AC-004, AC-005 and AC-007 pass, and so do the skill lint and the package check for both layouts. A card returned without a choice is Skip in all five texts; interaction-standard.md, arch-clarify and the operating guide say that the question stays in the list of open questions. Two short Skip sentences in the rules of arch-clarify and arch-orchestrator now use the same words; the orchestrator's file got shorter
- 2026-12-29 — T007: docs/platform-verification.md has the observed prompt for three files with its limits, and the open point now names more than three files and an all-or-nothing save; one entry in CHANGELOG.md (AC-008)
