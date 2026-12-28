---
feature: 411-keep-unreadable-cycle
issue: 411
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
review_rounds: 0
updated: 2026-12-28
---

# Gate ledger: 411-keep-unreadable-cycle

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

- 2026-12-28 — clarify scan: no open question. Issue #411 states the expected behavior and lets the plan choose the smallest place. Including cycle start and import is a decision in spec.md: they replace the copy too. No question was asked or answered for a person
- 2026-12-28 — analyze pass 1: no unresolved finding. AC-001 and AC-002 map to T001 and T002, AC-003 and AC-004 to T002, all to T003. Two prepared cases fail on the unchanged code with Python 3.13 and 3.14.10 and a simulated error: discard exits with 0 and deletes the partly written copy; after a lock release, start exits with 0 and replaces the unfinished copy, with and without --discard. import and status by code reading only. The fix has not been tried: the coordinator decided against a prototype
- 2026-12-28 — analyze passed after 1 pass; waiting for approval to implement
- 2026-12-28 — design approved (spec, plan and tasks at 6db62065) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/issues/411#issuecomment-8147196897 . Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-28 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-011","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_keeps_a_partly_written_commit_it_cannot_read","revision":"snapshot:a1ff19b0ec16f132a3d58bb3fe723395a231ed66f67cf79ca386f0a6da8608b8","expected":"A command deletes or replaces nothing and says which path can't be checked when it cannot tell whether the working copy holds an open cycle.","actual":"cycle discard exits with 0 and reports \"the working copy was removed\": the partly written copy is deleted.","result":"fail"}
- 2026-12-28 — T001: on the unchanged code both new cases fail with Python 3.13 and 3.14.10 on Windows and one simulated failed check; the other 16 cases of the file pass. discard exits with 0 and deletes the partly written copy; after a lock release, start exits with 0 and replaces the unfinished copy
- 2026-12-28 — regression {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-011","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_keeps_a_partly_written_commit_it_cannot_read","revision":"snapshot:593f701e90c20eaea9c05c031f88721b0dff821ecb342de4d1154f0ab24ff43a","expected":"A command deletes or replaces nothing and says which path can't be checked when it cannot tell whether the working copy holds an open cycle.","actual":"A command deletes or replaces nothing and says which path can't be checked when it cannot tell whether the working copy holds an open cycle.","result":"pass"}
- 2026-12-28 — T002: all 18 cases of test_temporary_folders.py pass with Python 3.13 and 3.14.10 on Windows, with the test file unchanged since T001. cycle import is covered by code reading only: it asks the same helper
- 2026-12-28 — correction: plan.md names `cycle stage` and `cycle preflight` as callers that the change doesn't affect, and spec.md adds AC-008 of #382 for `cycle discard`; code, tasks and evidence stay the same, so no gate reopens. Approved by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26, not by him personally: https://github.com/PerfectThymeTech/agentic-engineering/pull/418#issuecomment-8156867810. The case for `cycle import` that AC-002 names was missing and is added in ca67390d; it fails without the fix
- 2026-12-28 — took in #410 at 9e22faab: the check for an open cycle now uses its helpers and its message. A history folder that can't be listed gives the same message as one that can't be checked, instead of a raw Python error, and the two cases of #411 now fail every single look at the cycle files for discard, start, start --discard and import. spec.md and plan.md stay as they are. Decided by the coordinating agent inside AC-001 under @marvinbuss's standing instruction to apply recommended options, in a message to the implementing session on 2026-12-28, not by him personally
- 2026-12-28 — reset: the wording corrections in spec.md and plan.md (241447b2) came after the approval, so every gate from clarify on is open until they are rechecked. This replaces the remark in the entry above that no gate reopens
- 2026-12-28 — clarify rescan: no open question. The corrections name two more commands that the change doesn't affect and one more requirement for cycle discard; behavior and scope record are unchanged
- 2026-12-28 — analyze pass 2: no unresolved finding. AC-001 and AC-002 match the code and its tests, including the listing of the history folder and cycle import; the plan's callers match the code after #410; tasks unchanged
- 2026-12-28 — approval renewed for the corrected spec.md and plan.md: design approved by the coordinating agent in https://github.com/PerfectThymeTech/agentic-engineering/issues/411#issuecomment-8147196897 , corrections in https://github.com/PerfectThymeTech/agentic-engineering/pull/418#issuecomment-8156867810 , both under @marvinbuss's standing instruction of 2026-12-26. Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-28 — reproduction renewed because the test file changed: on the code of #410 (9e22faab), without the fix, both cases of #411 fail and the other 21 cases of the file pass, with Python 3.13 and 3.14.10 on Windows and one simulated failed look at a time. With 3.14, discard, start, start --discard and import exit with 0 and delete or replace the unfinished copy when the first look at the history folder, the cycle's folder or cycle.json fails. With 3.13 they stop with a raw PermissionError
- 2026-12-28 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-011","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_keeps_a_partly_written_commit_it_cannot_read","revision":"snapshot:80e1bbabbcb9cf5121799de4a212c30db41b880db2afaae9e23428cb0dafbc80","expected":"A command deletes or replaces nothing and says which path can't be checked when it cannot tell whether the working copy holds an open cycle.","actual":"With Python 3.14, cycle discard exits with 0 and reports \"the working copy was removed\": one failed look at its cycle files is enough to delete the partly written copy.","result":"fail"}
