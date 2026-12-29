---
feature: 455-save-without-zip
issue: 455
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 1
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: pending
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-29
---

# Gate ledger: 455-save-without-zip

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

- 2026-12-29 — clarify round 1: 3 question(s) posted (P455a). plan.md and tasks.md are drafts until all are answered
- 2026-12-29 — clarify round 1 answered (P455a Q1: A, Q2: A, Q3: A) in issuecomment-8185030154, with one sentence each; the coordinating agent decided under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation. Integrated: the message after the upload names the full target folder again, a hand-written evidence file still works, and without a terminal confirm-access says that a person has to run it in PowerShell
- 2026-12-29 — fresh clarify scan: no remaining question; plan and tasks follow the answers, no design item was added
- 2026-12-29 — analyze pass 1: 0 CRITICAL, 0 HIGH, 0 MEDIUM, 0 LOW; all 10 criteria have tasks, all 10 tasks trace to criteria, and spec, plan, tasks, contract, data model and quickstart agree. The issue's number of files in every card was decided in P455a Q1
- 2026-12-29 — analyze passed after 1 pass(es); waiting for approval of design revision a74d837afa56d874f30deb3e134398fcbdff8765 (Q4)
- 2026-12-29 — design approved (spec, plan and tasks at a74d837a) by the coordinating session under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/459#issuecomment-8185118340 . Not his personal decision; approved_by names the person who gave that approval. It doesn't cover merging
- 2026-12-29 — scope check before implementation: issue #455, the design approved at a74d837a and the diff agree; only the design, questions and ledger changed so far, and no impact was added
- 2026-12-29 — T001: on the unchanged code 38 of 41 cases in test_direct_upload.py fail, each for its own reason: the commands upload and confirm-access don't exist, a handoff has no list and no commands, a folder with another name is refused, init stores the full path, and the texts still ask for a zip. The other 3 protect behavior that stays: a folder of another project is refused, lint names a missing attachment, and one confirmation for several files follows the existing rule. The zip cases of test_visible_state.py are replaced; ready without empty folders, registered sources and transfer isn't a save moved along. The localPath case in test_review_fixes.py stays, because it checks tests/run-golden.py, which writes the path itself.
- 2026-12-29 — T002 and T003: the list of files, upload check and the check at import are in the helper. The 120 tests of ListOfFiles, test_sparse_handoff, test_live_run_findings, test_visible_state and test_review_fixes pass
- 2026-12-29 — T004: the PC path is stored by init, upload prepare and the import, always without the profile name; a temporary folder is never stored. The AC-008 cases pass except for the assertions on pcCommands, which T006 adds. Public (C:\Users\Public) isn't a person's profile and stays as typed
- 2026-12-29 — T005: confirm-access writes the evidence only after a person's Yes in a terminal; the check of that file moved unchanged into one function that both use. All AC-007 cases for it, test_workbench (56) and test_discovery_answers (80) pass. Two cases of test_research_saves check the digest in cycle.json; since T003 the list reports the changed file first, so these two cases now remove the list and keep testing the digest
- 2026-12-29 — T006: upload prepare and cycle handoff return the finished PowerShell blocks; the blocks were run in a real PowerShell process for a new project (shared and local, with and without sources) and a cycle. test_direct_upload without the text cases (33) passes, and so do test_sparse_handoff (22), test_live_run_findings (27), test_visible_state (14), test_review_fixes (48) and test_research_saves (55)
- 2026-12-29 — T007: Upload the files replaces Save with one zip in commit-modes.md, and the commands with placeholders for the person are gone. Its text cases pass in all three layouts as far as they concern this file; lint-artifacts --skills passes and arch-orchestrator/SKILL.md is unchanged
- 2026-12-29 — T008: onboarding steps 4, 6, 8 and 9 and fallback A4 use the direct upload and the returned blocks. The text cases for the skills pass in all three layouts, test_visible_state (14) and lint-artifacts --skills pass. R8 isn't part of the printed blocks; the text says who records it later
- 2026-12-29 — T009: guide, platform facts, implementation design and changelog describe the direct upload. All 22 text cases (SaveTexts and test_visible_state) pass; lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exited with 0. The only zips left in the texts are the skill packages
- 2026-12-29 — T010: on the final code 5a722166238159b474e1d845a06425b98c4a3cca all 605 Workbench tests passed (14 files, one process per file, at most 4 at once), and lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exited with 0. Windows, Python 3.13; no package was built or installed from this branch
- 2026-12-29 — scope check on the final code: issue #455, the design approved at a74d837a and the diff agree; no requirement or impact was added
- 2026-12-29 — implementation complete
