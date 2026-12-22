---
feature: 261-keep-escalations-visible
issue: 261
awaiting: agent
clarify: passed
clarify_rounds: 2
plan: done
tasks: done
analyze: passed
analyze_passes: 3
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 3
converge_gap_passes: 1
review_rounds: 9
updated: 2026-12-22
---

# Gate ledger: 261-keep-escalations-visible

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

- 2026-12-22 — specify: bug spec from #261; resolver evidence: Copilot code review native auto-resolution
- 2026-12-22 — clarify round 1: 3 question(s) posted (presentation P261-C1)
- 2026-12-22 — clarify round 1: 3 answered, 0 deferred (P261-C1 A/A/A by @marvinbuss, relayed Project form)
- 2026-12-22 — clarify passed: fresh scan after round 1 found nothing left to ask
- 2026-12-22 — plan created or updated
- 2026-12-22 — tasks created or updated
- 2026-12-22 — analyze passed after 1 pass(es) on f521555: 0 findings; Q4 waits for approval; Q1-Q3 answers recorded in questions.md at 8e7c535
- 2026-12-22 — approved for implementation by @marvinbuss: Q4 A for design f521555 in the Project form (relayed); push and pull request allowed after validation
- 2026-12-22 — implement session: T001-T003 (Phases 2 and 3; the assignment names all three tasks, 3 of at most 10)
- 2026-12-22 — T001: 53 decision tests run, only the new test fails; E11 reads 'undecided · Next: maintainer' as expected
- 2026-12-22 — T002: 53 decision tests pass, no existing test edited
- 2026-12-22 — T003: corrected who resolves escalated threads in docs/process.md, docs/setup.md and the undecided_resolutions docstring; action-pin check passed
- 2026-12-22 — implementation complete
- 2026-12-22 — converge pass 1 (initial, full): head 0f71bf7, base 8e65ebe, tree 4202771, approval e646d77, no drift; 29/29 keys checked, 0 gaps, 0 open tasks; next=eligible
- 2026-12-22 — converge checks on 0f71bf7 (local Linux, Python 3.13, git 2.56, node 24): harness 1301 tests OK with 2 skipped (PSScriptAnalyzer and the dependency-review bundle not installed), action pins, ShellCheck, actionlint on CI's file list; gh-aw lock check left to CI (no workflow changed)
- 2026-12-22 — environment note: git 2.34 lacks merge-tree --write-tree and fails 7 test_checkpoint_replay tests here and on origin/main alike; they pass with git 2.56
- 2026-12-22 — converged after 1 pass(es); tests green
- 2026-12-22 — review round 1: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 2: 0 applied, 0 rejected, 4 escalated
- 2026-12-22 — design revision 2 (plan, tasks, research, quickstart; new data-model.md and contracts/decision-index.md) for review threads E5016009692 and E5016062985 (missing artifacts, one correction) and E5016062948 (size boundary), per maintainer direction https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7948622314; spec unchanged, clarify stays passed; plan change reopens tasks, analyze, approval, implement and converge; earlier approval of f521555 does not cover this revision
- 2026-12-22 — tasks updated: T004 (near-limit regression) and T005 (size boundary) added in Phase 4
- 2026-12-22 — analyze pass 2 at 4713c56: 1 finding (F1 MEDIUM, residual size fallback vs FR-001) -> Q5, presentation P261-A2; awaiting human
- 2026-12-22 — provenance (review thread E5016062964): https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7948622314 was posted from @marvinbuss's account by Copilot with his explicit permission after a Project decision form confirmation on 2026-12-22; it confirms Q1-Q3 A and the Q4 approval of f521555 only, was not typed by him personally, and does not approve design revision 2
- 2026-12-22 — review round 3: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — analyze pass 2 answers: Q5 A by @marvinbuss for presentation P261-A2 at 4713c56 (https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7949322028); decisions.py: Q5 settled, F1 disposed, no reply issues
- 2026-12-22 — spec changed for Q5 A: size boundary edge case (only case without the marker), FR-001 pointer, SC-004 and assumption; contract step 3 and research cite it; reopens clarify and every later gate
- 2026-12-22 — clarify passed after 2 round(s); fresh scan found no remaining questions (round 2 integrated Q5 A from analyze; SC-004 ordered after SC-003)
- 2026-12-22 — plan rechecked for Q5 A: unchanged; research and contract cite the human decision, quickstart maps SC-004
- 2026-12-22 — tasks rechecked for Q5 A: unchanged; T004 covers contract steps 1-3 (SC-004), T005 implements them
- 2026-12-22 — analyze pass 3 at 07ec6e8: no findings (size.py: 5 tasks, nothing exceeded; checklists complete)
- 2026-12-22 — analyze passed after 3 pass(es); waiting for approval
- 2026-12-22 — approval requested as Q6 for design revision 07ec6e8, with one direct confirmation of Q1-Q3 by @marvinbuss
- 2026-12-22 — approved for implementation by @marvinbuss: Q6 A for design revision 07ec6e8, which also confirms Q1-Q3 A (https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7949991903); design files unchanged since 07ec6e8
- 2026-12-22 — implement session: T004-T005 (Phase 4: US1 - Keep near-limit indexes whole)
- 2026-12-22 — T004: near-limit regression added; 54 decision tests run and only test_marked_index_that_fit_before_stays_whole fails, at assertTrue(view.complete), because the marked index falls back to the oversized text (T005 makes it pass)
- 2026-12-22 — T005: size boundary implemented in View.render(); all 54 decision tests pass with no existing test edited; full harness 1300 of 1302 pass, the other two (dependency-review action checkout, PSScriptAnalyzer) need CI-only fixtures; action pins OK; 600 random indexes match a brute-force reading of contract steps 1-4
- 2026-12-22 — implementation complete
- 2026-12-22 — review round 4: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 5: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — converge pass 2 (full, after approval of 07ec6e8 reopened converge): head 8bafeed, base 8e65ebe, tree 358dca7, approval 9fe0ab6, no drift; 34/34 keys checked, 1 gap (FR-001, contradicts, HIGH), 0 open tasks before repair; next=repair, T006 appended
- 2026-12-22 — gap: an index already over the limit without markers is shortened and shown as complete instead of keeping the inline-only fallback (spec size boundary, Q5); reproduced at 8bafeed: 181 selectable IDs at 59997 bytes with the thread resolved, none with it open. Reported in https://github.com/PerfectThymeTech/agentic-engineering/pull/272#discussion_r5016968979. T005's 600-index comparison followed the contract's step order, so it missed this; contract step 2 omits the spec's condition
- 2026-12-22 — converge checks on 8bafeed: CI run 51054996831 attempt 1, Harness checks job 157636428509 success (unit tests, ShellCheck, PowerShell lint, action pins, actionlint, gh-aw lock check); none covers the gap
- 2026-12-22 — paused in converge after pass 2: T006 needs a fresh session (this one already implemented T004-T005)
- 2026-12-22 — resumed: T006 (Phase 5), per maintainer direction https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7950979197; sole writer checked: no other run in progress on the branch, no sdd:review-triage label, head 7552881
- 2026-12-22 — T006: new test_marked_index_that_was_already_oversized_keeps_inline_fallback failed before the fix (only it, at assertFalse(view.complete) for the marked view; 55 decision tests); after the fix all 55 pass with no existing test edited; full harness 1301 of 1303 pass on local Linux, Python 3.12, git 2.56 (the other two, dependency-review checkout and PSScriptAnalyzer, need CI-only fixtures, as before); action pins OK; 300 random near-limit indexes keep complete and selectable unchanged when threads are resolved and stay within LIMIT (the same check fails at index 1 without the fix)
- 2026-12-22 — contract size boundary step 2 now applies only when the index fits without markers, and step 3 names that case, per maintainer direction https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7950979197; it restates the approved spec's size boundary edge case (Q5 A, FR-001, SC-004), so spec, plan and tasks are unchanged and no gate reopens
- 2026-12-22 — implementation complete
- 2026-12-22 — converge pass 3 (full): head 3f157fe, base 8e65ebe, tree 88a3a98, approval 9fe0ab6; 36 keys checked (FR-001..005, US1/AC1-3, US2/AC1, SC-001..004, plan, T001-T006, constitution I-VII, tests); no gaps; CI run 51061130087 Harness checks job 157657433707 success
- 2026-12-22 — converged after 3 pass(es); tests green
- 2026-12-22 — review round 6: 1 applied, 0 rejected, 1 escalated
- 2026-12-22 — review round 7: 0 applied, 0 rejected, 1 escalated
- 2026-12-22 — provenance (review thread E5016062964): @marvinbuss directly confirmed the original Q4 approval of the spec, plan and tasks at f521555d2339889ca38d5fdf77849400ef3f76f8 (https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7953614426); linked in questions.md; the Q6 approval of 07ec6e8 stands; no behavior, design or gate change
- 2026-12-22 — merged origin/main 45fb216 (#266) cleanly; 1347 harness tests run, all pass except the two CI-only fixture tests (dependency-review checkout, PSScriptAnalyzer), as before; gates check --require merge OK
- 2026-12-22 — review round 9: 1 applied, 0 rejected, 0 escalated
