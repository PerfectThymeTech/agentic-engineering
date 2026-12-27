---
feature: 381-save-answered-sparse-cycle
issue: 381
awaiting: none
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
converge_passes: 1
converge_gap_passes: 0
review_rounds: 0
updated: 2026-12-27
---

# Gate ledger: 381-save-answered-sparse-cycle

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

- 2026-12-27 — clarify scan: no open question. Issue #381 as corrected on 2026-12-27 and the assigned scope settle the expected behavior, the protections, the opposite direction and the excluded migration; how to refresh was left to this design. No question was asked or answered for a person
- 2026-12-27 — analyze pass 1: two LOW wording gaps in spec.md (the resume step of plan item 6 had no acceptance criterion; the interface fact omitted the command that is accepted again), both fixed before any approval. Pass 2 found none: AC-001 to AC-006 map to T001 and T002, AC-007 to T003, all of them to T004
- 2026-12-27 — analyze passed after 2 passes; waiting for approval to implement
- 2026-12-27 — design approved (spec, plan and tasks at c8287440) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/383#issuecomment-8124023868 . Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-27 — reproduction {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-003","test":"cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_cycle_is_saved_after_answers_end_the_sparse_context","revision":"snapshot:6a1eafdb021fea0c953c4e0dd5d445aa431b745b5a0ba692713138312f410fdf","expected":"A cycle whose answers end the sparse context can be reviewed, handed off and committed with all its answers after the handoff is recorded again.","actual":"Saving stops with \"record the effective mode and sparse flag at the post-discovery handoff\", and assess --handoff is refused although the cycle has no decision point.","result":"fail"}
- 2026-12-27 — T001: on the unchanged code all nine cases of test_sparse_handoff.py fail, the named one with exactly the reported message
- 2026-12-27 — regression {"requirement":"specs/233-cowork-research-shared-saves/spec.md#FR-003","test":"cowork/architecture-workbench/tests/test_sparse_handoff.py::SparseHandoff::test_cycle_is_saved_after_answers_end_the_sparse_context","revision":"snapshot:fc607637de391f4bf23986fa8d8caff93099d72e3ef036c702fe3cc79d42d11b","expected":"A cycle whose answers end the sparse context can be reviewed, handed off and committed with all its answers after the handoff is recorded again.","actual":"A cycle whose answers end the sparse context is reviewed, handed off and committed with all its answers after the handoff is recorded again.","result":"pass"}
- 2026-12-27 — T002: all nine cases pass with the unchanged test file; the build check for a pending cycle is untouched
- 2026-12-27 — T003: skill lint passed; the five guidance files and the changelog describe one order, and no text forbids or omits the refresh
- 2026-12-27 — T004: on the final code all 408 Workbench tests passed (9 files, one process per file, 4 workers), and lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exited with 0. Windows, Python 3.13; no package was built or installed
- 2026-12-27 — scope comparison: issue #381 as corrected, the design approved at c8287440 and the full diff against 3be44b53 match. All seven plan items and AC-001 to AC-007 are implemented, only the planned files changed, and no impact was added; the evidence decision stays lightweight
- 2026-12-27 — converge pass 1: Converged, no remaining work
