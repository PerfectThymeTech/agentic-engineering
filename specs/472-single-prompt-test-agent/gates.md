---
feature: 472-single-prompt-test-agent
issue: 472
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 2
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: in-progress
converge_passes: 1
converge_gap_passes: 1
updated: 2026-12-30
---

# Gate ledger: 472-single-prompt-test-agent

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

- 2026-12-29 — clarify round 1: 3 question(s) posted (P472a). plan.md and tasks.md are drafts until all are answered
- 2026-12-29 — clarify round 1 answered (P472a Q1: A, Q2: A, Q3: A) in https://github.com/PerfectThymeTech/agentic-engineering/pull/474#issuecomment-8201618768; the coordinating agent decided under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation
- 2026-12-29 — agent decision Q4 (clarify round 2): withdrawing an approved source doesn't lower the review limit - otherwise the review of the withdrawal would be refused and the cycle would have to start again
- 2026-12-29 — fresh clarify scan after round 2: no remaining question; plan.md and tasks.md follow the answers
- 2026-12-29 — analyze pass 1 at 35bd6da481e4732ecb01b4ccc88d6d0cead5a16d: 1 LOW (I1: contracts/cli.md and spec.md didn't name the exception for cycle reconcile that plan item 1 has)
- 2026-12-29 — agent decision Q5 (analyze pass 1, I1): name the exception for cycle reconcile in the spec and the contract - the command checks that the owner calls it, and the plan already says so
- 2026-12-29 — analyze pass 2 at b2d549832856b9112607a622677a9eafdb96edf3: 0 CRITICAL, 0 HIGH, 0 MEDIUM, 0 LOW; all 9 criteria have tasks, all 14 tasks trace to criteria, no size limit exceeded, no constitution conflict
- 2026-12-29 — analyze passed after 2 passes; waiting for approval of design revision b2d549832856b9112607a622677a9eafdb96edf3 (Q6)
- 2026-12-29 — Q6: A - design revision b2d549832856b9112607a622677a9eafdb96edf3 approved, including Q4 and Q5, in https://github.com/PerfectThymeTech/agentic-engineering/pull/474#issuecomment-8201726341; the coordinating agent decided under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation. Not his personal decision; it doesn't cover merging
- 2026-12-29 — scope check before T001: issue, approved design and diff agree; no code changed yet
- 2026-12-29 — scope recheck: base b89efe86 taken in without conflicts; the generated pages and stored readiness it adds change no requirement here; issue, approved design and task list unchanged
- 2026-12-29 — T001: 10 new cases for AC-001, AC-002, AC-003 and AC-009 on the unchanged code: 8 fail for their own reasons (real name kept, name in examples, missing test note); the real project and the page without a missing note pass.
- 2026-12-29 — T002: cases for AC-005 to AC-008 on the unchanged code: 4 of 5 review cases stop at the fixed limit or lack the text, 4 discard cases and the unchanged older copy fail; no new source, a changed copy and an interrupted write pass.
- 2026-12-29 — T003: the cases for AC-004 fail on the unchanged code for the handoff, a draft and a new project, with and without a PC path.
- 2026-12-30 — T004 done: a test project records Test agent for every person who starts, answers, approves or confirms, and answers as scripted. Scope check: unchanged. In-scope addition: transfer pack applies the same rule to its answers, because AC-001 covers every answer and a transfer has no --by per answer. Existing tests adapted to the names; affected modules pass except the cases of T005 to T011.
- 2026-12-30 — T005 done: the example projects and tests name Vera Lang instead of the real person. Scope check: unchanged. A search finds the name only in the author line of the two design documents. The affected modules pass except the cases of T006.
- 2026-12-30 — T006 done: cycle handoff and upload prepare return the same rule with the number of files. For a new project without a path, the question for the path stays before the upload, because the manifest of the project stores the path. Scope check: unchanged. test_direct_upload ListOfFiles and ProjectUpload: 21 tests, OK.
- 2026-12-30 — T007 done: review_limit computes the limit from the approval times. The finding schema also loses its maximum of two earlier reviews, because it is the same limit. Two mistakes in the test data of T002 were fixed (missing source file, wrong name of the lint function). Scope check: unchanged. NewSource passes except the case of T008; test_1_3, test_live_run_findings and test_sparse_handoff: OK.
- 2026-12-30 — T008 done: add SRC returns the text in next for a cycle with a review. Public documentation gets no text, because it is approved for the whole project and not on a card, and it doesn't allow a further review. Scope check: unchanged. The case of T002 passes.
- 2026-12-30 — T009 done: save deletes the private copy of an earlier upload of the same cycle if it still owns the lock and nothing was changed in it, and goes on with the new upload. Any other copy stays, with the printed command. Scope check: unchanged. test_save_block: 50 tests, only the cases of T010 fail.
- 2026-12-30 — T010: scope unchanged. cycle discard names what it did with the copy and the lock. Without a copy, only this command releases the person's own lock without a flag; the note says that a copy in another folder can still take it again. 13 discard cases pass.
- 2026-12-30 — T011: scope unchanged. One function adds the note in init, before the review, before the handoff, in the commit and before an ADR, plan, storyboard or media approval records a digest. Pages whose exact content a person approved before stay as they are (accepted ADRs, approved plans, storyboards and disclosures, legacy recommendations): a note there would undo the approval. The fixture that turns a finished test project into a real one removes the note from its brief; two save cases accept the note above the notes. test_test_projects 10, test_review_fixes 53, test_readable_pages 54, test_live_run_findings 27 and test_temporary_folders 24 pass, and every case that failed in the first run of the other modules passes now. The full suite follows in T014.
- 2026-12-30 — T012: ten skill files shortened, none longer than before; the skill lint and package check pass, and the text cases pass (test_contracts 68, test_direct_upload SaveTexts 11, test_discovery_answers 80, test_readable_pages 54, test_visible_state 14).
- 2026-12-30 — T013: guide, design, vision, contract test, four example READMEs and CHANGELOG updated; no current text names a fixed limit of three reviews per cycle (implementation-design-v2.md is kept as history and unchanged). A check of all relative links and anchors found only the placeholders of page templates, which resolve in a generated project.
- 2026-12-30 — T014: all 18 test modules run on the T013 code: 822 tests, 1 skipped, one failing text case that pinned the sentence T012 replaced. The case now expects the new sentence; its module was rerun completely (89 tests, no failure), no other file changed. Lint of skills, schemas and packages passes.
- 2026-12-30 — scope reassessed before converge: spec.md and plan.md unchanged since the approved revision b2d54983, tasks.md differs by ticks only, the diff stays within cowork/architecture-workbench and this directory; the same evidence applies
- 2026-12-30 — implementation complete: T001 to T014
- 2026-12-30 — converge pass 1 (full, initial, 52 keys at 2dd0d3b6): next=repair. One gap, HIGH, US1/AC5 and plan item 5: the report template and arch-review name the review number alone, but the helper accepts only n/<limit>, so a report written from the template is refused; review write also doesn't return the limit. Reopened T012. All 822 tests (1 skipped) and the three lint commands passed on this code
- 2026-12-30 — T012 done again after converge pass 1: review write returns the limit, the report template and arch-review show n/<limit>, both files stay shorter than on the base. The shared test helper writes its report line from the shipped template: with the old template 5 of 5 NewSource cases failed with 'review report does not describe the current cycle, iteration, outcome and findings', now 5 pass. The three lint commands pass
