---
feature: 413-recover-stuck-cycle
issue: 413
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
implement: pending
converge: pending
converge_passes: 0
converge_gap_passes: 0
review_rounds: 0
updated: 2026-12-28
---

# Gate ledger: 413-recover-stuck-cycle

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

- 2026-12-28 — clarify scan: no open question. Issue #413 states the four expected results and leaves the choice for points 2 and 3 to the plan. Decisions in spec.md: the same step means the same skill, with its limit; the tool sets the creation time; the creation cycle is set in the same way. No question was asked or answered for a person
- 2026-12-28 — analyze pass 1: no unresolved finding. AC-001 to AC-005 map to T001 and T002, AC-001 and AC-006 to T003, all to T004. Five prepared tests fail on the unchanged code with Python 3.13 for the reasons in spec.md. In a throwaway copy with the planned fix, all 18 cases of test_sparse_handoff.py pass, and so do the other nine test files except one case in test_workbench.py, which expects to run inside this repository. The copy is not part of the branch; test_workbench.py is checked again in T004
- 2026-12-28 — analyze passed after 1 pass; waiting for approval to implement
- 2026-12-28 — design approved (spec, plan and tasks at 0f674c43, with one addition) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/issues/413#issuecomment-8149088369 . Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-28 — addition from that approval, now in AC-001 and item 1 of the plan: lint names a settled failure in its existing warnings. Checked by code reading: warnings block nothing, because only problems decide the result. Nothing else in the design changed
- 2026-12-28 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-003","test":"cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_a_failed_review_can_be_retried_in_every_round","revision":"snapshot:b7b95d9a442c0a6376a7b07b8603e7dcf3bc2cf13ac4ceb823a396b68596c35c","expected":"A cycle can be reviewed, handed off and committed after a failed step was retried successfully, an empty standard folder was lost or an item was added with a wrong creation time.","actual":"After a saved failed review, rounds 2 and 3 are refused with \"C001: missing or unsuccessful review handoff\", and the commit is refused by lint.","result":"fail"}
- 2026-12-28 — T001: on the unchanged code the five new tests fail with Python 3.13 on Windows; the other 13 cases of the file pass. A successful retry stays refused, a failed review can't be retried in rounds 2 and 3 or in a transferred draft, four lost empty folders block lint, and a wrong creation time and cycle are kept
- 2026-12-28 — regression {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-003","test":"cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_a_failed_review_can_be_retried_in_every_round","revision":"snapshot:72fa7c1d56b87d50651c1f02ea0e3f1a26cf202f0789972e8acffa8794da03db","expected":"A cycle can be reviewed, handed off and committed after a failed step was retried successfully, an empty standard folder was lost or an item was added with a wrong creation time.","actual":"A cycle can be reviewed, handed off and committed after a failed step was retried successfully, an empty standard folder was lost or an item was added with a wrong creation time.","result":"pass"}
- 2026-12-28 — T002: all 18 cases of test_sparse_handoff.py pass with Python 3.13 on Windows, with the test file unchanged since T001. As a quick check test_1_3 (43), test_review_fixes (48), test_temporary_folders (13) and test_workbench (56) pass as well; the complete run is T004
- 2026-12-28 — T003: read the changed paragraphs against the plan: they match; lint-artifacts.py --skills passes
- 2026-12-28 — full run on 1bdf84ad: 442 of 445 tests passed. The three others report one cause, the SKILL.md of the single package had 20167 characters and the limit is 20000. Plan reviewed as it asks for: its guidance item stays as approved, only the wording of T003 was too long. Both statements (a later success settles a failure, retry before using the skill for something else) are now part of the existing paragraph; the file has 19990 characters and the three tests pass. No requirement, task or design changed, so no gate reopens. T004 repeats the full run
- 2026-12-28 — fresh reproduction with the final test file (55984502 added two cases after T001). For it, tools/workbench.py was set back to the base version 15a0231e in one commit and restored in the next; the restored tree equals 55984502 outside this directory. All five tests of T001 fail again without the fix. The first reproduction (400969de) stays valid, but the gate check can't find its commit: git log -S misses some strings longer than 256 bytes
- 2026-12-28 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-003","test":"cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_a_failed_review_can_be_retried_in_every_round","revision":"snapshot:8692c5afa75496b97ccaab6f0b718053a7351395ed70f415a8d45ea43b97fe8b","expected":"A cycle can be reviewed, handed off and committed after a failed step was retried successfully, an empty standard folder was lost or an item was added with a wrong creation time.","actual":"Rounds 2 and 3 are refused after a saved failed review: C001: missing or unsuccessful review handoff.","result":"fail"}
