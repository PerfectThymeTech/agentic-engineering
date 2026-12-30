---
feature: 476-azure-baseline
issue: 476
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: in-progress
analyze_passes: 0
accepted_risks: 0
approval: pending
approved_by:
implement: pending
converge: pending
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-30
---

# Gate ledger: 476-azure-baseline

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

- 2026-12-30 — clarify round 1 posted (P476a, Q1-Q5); plan.md and tasks.md are drafts on the recommended answers
- 2026-12-30 — clarify round 1: 5 answered, 0 deferred, P476a by @marvinbuss: https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8204889381
- 2026-12-30 — agent decision Q6: a stage works with only the container subnet, except prd — the issue describes this case, and one or two subnets must work
- 2026-12-30 — agent decision Q7: one narrow own network role for preview places — the ready-made role allows other network services
- 2026-12-30 — agent decision Q8: the check also runs for an upgrade that changes infra/ — a path filter can't tell the difference, and it needs no setting
- 2026-12-30 — agent decision (visual): one flowchart at the top of the guide, left to right — it is the order in which a change travels
- 2026-12-30 — clarify passed after 1 round(s); fresh scan found no remaining questions
