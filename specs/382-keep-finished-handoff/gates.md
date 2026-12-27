---
feature: 382-keep-finished-handoff
issue: 382
awaiting: agent
clarify: passed
clarify_rounds: 0
plan: done
tasks: done
analyze: passed
analyze_passes: 1
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: in-progress
converge_passes: 0
converge_gap_passes: 0
review_rounds: 0
updated: 2026-12-27
---

# Gate ledger: 382-keep-finished-handoff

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

- 2026-12-27 — clarify scan: no open question. Issue #382 states the expected behavior, the strict cases and the protections; how to clean up was left to this design. No question was asked or answered for a person
- 2026-12-27 — analyze pass 1: no unresolved finding. AC-001 to AC-008 map to T001 and T002, AC-009 to T003, all of them to T004. Every folder removal in workbench.py is listed in the plan table. A prototype outside the repository passed all nine cases; eight of them fail on the unchanged code, the ninth guards the strict removal in cycle discard
- 2026-12-27 — analyze passed after 1 pass; waiting for approval to implement
- 2026-12-27 — design approved (spec, plan and tasks at be8f222d) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/387#issuecomment-8125340265 . Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-27 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-010","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_a_finished_handoff_survives_a_failed_cleanup","revision":"snapshot:5bef6bf4764d7ba19facc57de3dacf0300cae9d18657beee608c83bc8276846b","expected":"A command whose work is done succeeds with a warning that names the folder when a temporary folder cannot be removed.","actual":"cycle handoff stops with \"could not prepare the private handoff: [Errno 41] Directory not empty\" although the handoff was finished, and nothing appears at the destination.","result":"fail"}
- 2026-12-27 — T001: on the unchanged code eight of the nine cases in test_temporary_folders.py fail, the named one with exactly the reported message; the ninth guards the strict removal in cycle discard
- 2026-12-27 — regression {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-010","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_a_finished_handoff_survives_a_failed_cleanup","revision":"snapshot:4fa054adae4072fe1cb4314f467dd7f1e96aa05fade32f1b02658676e66a2168","expected":"A command whose work is done succeeds with a warning that names the folder when a temporary folder cannot be removed.","actual":"A command whose work is done succeeds with a warning that names the folder when a temporary folder cannot be removed.","result":"pass"}
- 2026-12-27 — T002: all nine cases pass with the unchanged test file
- 2026-12-27 — T003: guidance and changelog tell a failed refresh from a temporary folder that stays; skill lint and package check pass
- 2026-12-27 — scope check after merging the new base a425ecc8 (with the fix for #381): issue #382, the design approved at be8f222d and the full diff against a425ecc8 agree. Only CHANGELOG.md conflicted and keeps both entries. Two in-scope additions, no task or design changed, so no gate reopens: one test for both fixes together in test_sparse_handoff.py (17dbf8cf; it fails if either fix is missing), and 815c975b, where the check whether the folder still exists moved into the guarded block, because it can fail itself on a network-backed mount and then replaced the finished result
- 2026-12-27 — regression {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-010","test":"cowork/architecture-workbench/tests/test_temporary_folders.py::TemporaryFolders::test_a_finished_handoff_survives_a_failed_cleanup","revision":"snapshot:f9fe76edc911b050f015eaa31dddc1a5e2355e59b97a8769c17ccd4a38cf6b49","expected":"A command whose work is done succeeds with a warning that names the folder when a temporary folder cannot be removed.","actual":"A command whose work is done succeeds with a warning that names the folder when a temporary folder cannot be removed.","result":"pass"}
- 2026-12-27 — T004: on the final code 815c975b all 421 Workbench tests passed (10 files, one process per file, 4 workers), and lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exited with 0. Windows, Python 3.13; no package was built or installed
