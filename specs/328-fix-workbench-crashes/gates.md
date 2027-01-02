---
feature: 328-fix-workbench-crashes
issue: 328
awaiting: none
clarify: passed
clarify_rounds: 0
plan: done
tasks: done
analyze: passed
analyze_passes: 4
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 2
converge_gap_passes: 0
review_rounds: 1
updated: 2026-12-26
---

# Gate ledger: 328-fix-workbench-crashes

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

- 2026-12-26 — clarify scan: no open question; issue #328 and the assigned scope settle access, failure behavior and compatibility. No question was asked or answered for a person
- 2026-12-26 — analyze pass 1: two coverage gaps in T003 (import refusal, brief Windows block), both added before any approval; pass 2 found none. Requirements FR-001 to FR-006 each have a test task
- 2026-12-26 — analyze passed after 2 passes; waiting for approval by a named person
- 2026-12-26 — approved for implementation by @marvinbuss (live session form, design in commit 04702ba)
- 2026-12-26 — T001/T002: before the fix 5 of 6 cases failed with the reported AttributeError; the sixth already asked for evidence. All pass after it
- 2026-12-26 — T003/T004: before the fix every refusal test failed with the raw rename error; all pass after it on Windows, and on Linux with the Windows-only retry test skipped
- 2026-12-26 — T005: full Workbench suite 397 tests passed on Windows; skill lint, schema self-check and package check (both layouts) passed; route and question add ran as real commands on a synthetic record
- 2026-12-26 — converged on pass 1: FR-001 to FR-006 and SC-001 to SC-003 are covered by code and tests; no gap. No live Cowork session was used
- 2026-12-26 — review round 1: 0 applied, 0 rejected, 2 escalated
- 2026-12-26 — review round 1 showed that the earlier working copy is lost if only the final rename is refused. Spec FR-003 and SC-002, the edge cases and plan item 3 revised; clarify and every later gate reopened
- 2026-12-26 — clarify scan after the revision: no open question; the exception in FR-003 is the wording decided below
- 2026-12-26 — analyze pass 1 findings, answered on 2026-12-26 after the original approval and not before it: both tests added to T003 (import refusal, brief Windows block) confirmed by the coordinating agent under @marvinbuss's standing instruction to apply recommended options; not his personal answer
- 2026-12-26 — analyze pass 3 on the revised spec, plan and tasks: one wording gap (the killed-command case only holds until the new copy is in place), fixed as recommended under the same standing instruction; pass 4 found none. FR-003 maps to T003, T004, T006 and T007
- 2026-12-26 — revised design approved (plan item 3, T006, T007, the FR-003 exception) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 that it may approve plans when it has a clear recommendation; not his personal answer. approved_by names the person who gave that instruction. Scope: no further states or recovery commands
- 2026-12-26 — T006/T007: before the fix all three new tests failed (final rename refused: the earlier copy was gone); all pass after it on Windows and Linux. Full Workbench suite: 399 tests passed on Windows; skill lint, schema self-check, package check (both layouts), route and question add on a synthetic record passed again
- 2026-12-26 — converged on pass 2: FR-001 to FR-006, SC-001 to SC-003 and plan item 3 are covered by code and tests; no gap. The refusal is simulated; no live Cowork session was used
