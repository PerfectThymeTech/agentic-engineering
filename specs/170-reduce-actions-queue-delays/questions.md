---
feature: 170-reduce-actions-queue-delays
gate: analyze
round: 2
status: answered
---

# Answered questions: clarify round 1

Answer in the live SDD session. `yes` or `recommended` accepts the
recommendation.

## Q1: Review pickup time

**Question:** During the ten-minute review wait, how soon after a requested Copilot review becomes visible should the sweep start checking it, excluding external queue delays? (FR-006)

Why it matters: A longer gap can delay feedback if GitHub holds the review
event, and checking less frequently alone does not free a waiting runner.

**Recommended:** Option A - Preserve today's 20-second check interval under
normal service. Remove redundant waits rather than slowing down review.

| Option | Description |
| --- | --- |
| A | Within 20 seconds, preserving current responsiveness. |
| B | Within one minute, allowing more time between checks. |
| C | Within two minutes, favoring fewer checks over fast feedback. |
| Short | Provide another time limit in five words or fewer. |

**Answer:** A (live session, 2026-12-15).

## Analyze pass 1: H1 (HIGH)

**Question:** How should we prevent a delayed recovery check for an older review from cancelling the wait for a newer review on the same PR?

**Answer:** A (live session, 2026-12-15). Separate native and recovery
waits, verify request time against live evidence and test out-of-order
arrivals. Keep publication serialized across both.

## Analyze pass 2: implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

**Answer:** A, approve and start implementation in bounded phases
(@marvinbuss, live session, 2026-12-15).
