---
feature: 204-reduce-sweep-triggers
gate: clarify
round: 1
status: answered
---

# Answered questions: clarify round 1

[@marvinbuss on PR #227](https://github.com/PerfectThymeTech/agentic-engineering/pull/227#issuecomment-7815564898)
chose **Q1: B, Q2: A** on 2026-12-17 for `4f04551f`. These decisions
authorize planning and analysis, not implementation or merge.

## Q1: Recovery timing

**Question:** For work without a fixed deadline, such as acting on a late review or a human reply, how much later may a replacement event prompt action than the current sweep? (FR-005)

Why it matters: A later event may recover the same work but leave a maintainer waiting longer.

**Recommended:** Option A - Compare each action on the same replay timeline, excluding external runner queue time. This protects individual replies even when average delay improves.

| Option | Description |
| --- | --- |
| A | No additional delay for any such action. |
| B | Allow up to 60 seconds of additional delay per such action. |
| Short | Give another maximum delay in five words or fewer. |

Existing deadlines still apply. No option allows relying on a punctual schedule or a manual rescue.

## Q2: Evidence needed to ship

**Question:** If historical records lack event details, what evidence must the audit show for each trigger before we can change it? (FR-006)

Why it matters: The run counts alone cannot show which check prompted work or how many runners a change would save.

**Recommended:** Option A - Require proof from the existing event rules and matched replays. Show observed counts separately from projected savings and retain any signal whose coverage is uncertain.

| Option | Description |
| --- | --- |
| A | Accept documented coverage plus matched replays showing a saving even if live savings are unknown. |
| B | Also require a traceable live example of the candidate event and its outcome supporting the proposed saving; otherwise retain it. |

Both options require a timely alternative for all eligible work or proof that the filtered event cannot prompt work. Neither treats missing evidence as a zero.
