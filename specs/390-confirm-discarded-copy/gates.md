---
feature: 390-confirm-discarded-copy
issue: 390
awaiting: none
clarify: passed
clarify_rounds: 0
plan: done
tasks: done
analyze: passed
analyze_passes: 1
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

# Gate ledger: 390-confirm-discarded-copy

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

- 2026-12-28 — clarify scan: no open question. Issue #390 states the expected behavior. Including cycle start, import and status, which share the check, is a decision in spec.md; no question was asked or answered for a person
- 2026-12-28 — analyze pass 1: no unresolved finding. AC-001 to AC-003 map to T001 and T002, AC-004 to T002, all to T003. Reproduced on the unchanged code with Python 3.14.10 on Windows and a folder made unreadable by its access list: exit 0, 'the working copy was removed', folder still there. In a prototype outside the repository the three new cases and the other 13 of the file pass with Python 3.13 and 3.14.10; two of the three fail on the unchanged code, the third guards a missing folder. Tried on the unchanged code with one failed check: discard deletes a copy whose commit is partly written; start stops at the lock and changes nothing; status leaves the open cycle out
- 2026-12-28 — analyze passed after 1 pass; waiting for approval to implement
- 2026-12-28 — design approved (spec, plan and tasks at a9649ed6) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/410#issuecomment-8146884342 . Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-28 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-011","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_does_not_report_an_unreadable_copy_as_removed","revision":"snapshot:ddd476de8bd58cbb7206fd6e2071aebe249e9d429bfd3b41a9289b85b47415f7","expected":"A command fails and says that the working copy may still be there when the state of its folder cannot be read.","actual":"cycle discard exits with 0 and reports \"the working copy was removed\" although the folder and its lock are still there.","result":"fail"}
- 2026-12-28 — T001: on the unchanged code two of the three new cases fail, the named one with exit code 0 and "the working copy was removed"; the third guards a working copy that is really missing
- 2026-12-28 — regression {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-011","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_discard_does_not_report_an_unreadable_copy_as_removed","revision":"snapshot:ac6e3d9127dd32c308a5e1e1865b2b4582a22ef02d5b9c5435d6f8995105a13f","expected":"A command fails and says that the working copy may still be there when the state of its folder cannot be read.","actual":"A command fails and says that the working copy may still be there when the state of its folder cannot be read.","result":"pass"}
- 2026-12-28 — T002: all 16 cases of test_temporary_folders.py pass with Python 3.13 and 3.14.10 on Windows, with the test file unchanged since T001. Outside this change: read errors for the cycle files inside a readable working folder can still hide an open cycle (non-goal in spec.md; reported to the coordinator)
