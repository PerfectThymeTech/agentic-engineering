---
feature: 430-save-with-one-zip
issue: 430
awaiting: agent
clarify: passed
clarify_rounds: 1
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
updated: 2026-12-29
---

# Gate ledger: 430-save-with-one-zip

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

- 2026-12-29 — clarify round 1: 2 question(s) posted (P430a). plan.md and tasks.md are drafts until both are answered
- 2026-12-29 — clarify round 1 answered: Q1: A, Q2: A (https://github.com/PerfectThymeTech/agentic-engineering/pull/433#issuecomment-8173608351), by the coordinating session under @marvinbuss's standing instruction to apply recommended options, not his personal answer. The comment also corrects three points: the zip of a new project is made after onboarding step 8, each kind of zip has a named folder to unpack in, and the person can delete the zip afterwards. All are in spec, plan and tasks (AC-003, AC-006)
- 2026-12-29 — finding while applying the first correction: the helper refuses add and readiness --write in the temporary copy of a shared project (exit 10), because the mapping can't be proven there. So source files and a source list go into the zip and the sources are registered on the PC. Tried for shared, synced test and local test projects, with and without sources and empty folders: 12 of 12 runs reach cycle start
- 2026-12-29 — clarify scan after round 1: no open question
- 2026-12-29 — analyze pass 1: two findings, both fixed before any approval: --no-material-yet was planned for init, but step 6 asks for sources later, so it moves to the readiness step on the PC (MEDIUM); the scope text left out the source list (LOW)
- 2026-12-29 — analyze pass 2: no findings. AC-001: T001 to T005; AC-002: T001 to T005; AC-003: T001, T003, T005; AC-004: T001 to T005; AC-005: T001, T002, T004, T005; AC-006: T001 to T005. No conflict with the constitution
- 2026-12-29 — analyze passed after 2 passes; waiting for approval of the design at 9e03a5fa
- 2026-12-29 — design approved (spec, plan and tasks at 9e03a5fa) by the coordinating session under @marvinbuss's standing approval of 2026-12-26 for plans with a clear recommendation, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/433#issuecomment-8173740448 . Not his personal decision; approved_by names the person who gave that approval. It includes registering the sources on the PC and doesn't cover merging. The comment has one hint for the wording of step 9: say in advance that the first readiness --write of a shared project ends with exit code 1 because of R9
- 2026-12-29 — scope check before implementation: issue #430, the design approved at 9e03a5fa and the diff agree; only the design, questions and ledger changed so far, and no impact was added
