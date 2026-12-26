---
feature: 328-fix-workbench-crashes
issue: 328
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
