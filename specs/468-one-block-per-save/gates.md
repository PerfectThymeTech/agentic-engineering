---
feature: 468-one-block-per-save
issue: 468
awaiting: agent
clarify: passed
clarify_rounds: 2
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
updated: 2026-12-29
---

# Gate ledger: 468-one-block-per-save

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

- 2026-12-29 — clarify round 1: 3 question(s) posted (P468a). plan.md and tasks.md are drafts until all are answered
- 2026-12-29 — clarify round 1 answered (P468a Q1: A, Q2: A, Q3: A) in issuecomment-8195596453, with two additions; the coordinating agent decided under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation. Integrated: the private result file is named before the final question, and after No a working copy that still contains only the upload is removed, also when an earlier run imported it; otherwise the message gives the exact discard command
- 2026-12-29 — agent decision Q4 (clarify round 2): ask only about sync and access again when that evidence has expired at an interrupted save or at No - the commit and the discard require valid evidence, which lasts 55 minutes
- 2026-12-29 — agent decision Q5 (clarify round 2): a run without a terminal stops before the import - otherwise a test project would keep a lock and a working copy that nobody can confirm
- 2026-12-29 — agent decision Q6 (clarify round 2): the message about a working copy of another upload gives the exact discard command - same help as after No
- 2026-12-29 — fresh clarify scan after round 2: no remaining question; plan.md and tasks.md follow the answers
- 2026-12-29 — analyze pass 1 at b5c82f30e80d2d51ba71b44a3c1a1134e364999f: 0 CRITICAL, 0 HIGH, 0 MEDIUM, 0 LOW; all 11 criteria have tasks, all 13 tasks trace to criteria, no size limit exceeded, no constitution conflict
- 2026-12-29 — analyze passed after 1 pass; waiting for approval of design revision b5c82f30e80d2d51ba71b44a3c1a1134e364999f (Q7)
- 2026-12-29 — design approved (Q7: A, with agent decisions Q4, Q5 and Q6; spec, plan and tasks at b5c82f30e80d2d51ba71b44a3c1a1134e364999f) by the coordinating agent under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/470#issuecomment-8195847492. Not his personal decision; approved_by names the person who gave that approval. It doesn't cover merging
- 2026-12-29 — scope check before implementation: issue #468 without new comments, the approved design b5c82f30 and the diff are unchanged; no escalation
- 2026-12-29 — T001 red run: 29 tests, all fail because the save command does not exist or an own stopped run is refused
- 2026-12-29 — T002 red run: 31 tests, 14 failures and 22 errors, because the one save block, the savedLine and the new texts do not exist yet
- 2026-12-29 — T005 to T009 are one commit, because the check value, the save command, its cleanup and the printed block are one connected change in workbench.py. test_save_block passes (34 tests); test_direct_upload fails only in the text cases of T010 to T012. Scope compared with the issue and the approved design: unchanged. A write that was announced but never arrived can't be finished, as before (AC-009); the line says so instead of asking for another run.
- 2026-12-29 — T013: full suite on 93075bb7: 16 modules, 736 tests, 1 skipped, no failure; lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only passed
- 2026-12-29 — scope reassessed after implementation: issue #468, the design approved at b5c82f30 and the diff 73c2a18a..55d46b35 agree; no requirement, impact or task was added or removed
- 2026-12-29 — implementation complete: T001 to T013 done
