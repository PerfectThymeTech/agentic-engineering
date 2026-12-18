---
feature: 220-conflict-runner-starts
issue: 220
awaiting: none
clarify: passed
clarify_rounds: 1
plan: pending
tasks: pending
analyze: pending
analyze_passes: 0
accepted_risks: 0
approval: pending
approved_by:
implement: pending
converge: pending
converge_passes: 0
converge_gap_passes: 0
review_rounds: 0
updated: 2026-12-18
---

# Gate ledger: 220-conflict-runner-starts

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

- 2026-12-18 — Evidence check: #211 delivered #202. Recorded main 4/4/4 and copilot 3/3/3 modeled starts (original/#202/bounded proposal); no eligible baseline start avoided. 66 focused tests passed. See research.md. No workflow change, trial or activation.
- 2026-12-18 — clarify round 1: 1 question posted (P220a Q1, evidence scope at 02855c9). Stop before implementation; no eligible start avoided.
- 2026-12-18 — clarify round 1: 1 answered, 0 deferred. [@marvinbuss chose P220a Q1: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/236#issuecomment-7826263906) for 02855c9. FR-001 now limits recorded evidence to the two supplied traces; downstream gates remain pending.
- 2026-12-18 — Clarify passed after 1 round; fresh scan found no remaining questions. Investigation concluded per P220a Q1 and SC-001: no avoided start on either recorded trace. Stop before planning or implementation; no live trial or activation.
