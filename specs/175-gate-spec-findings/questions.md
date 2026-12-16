---
feature: 175-gate-spec-findings
gate: clarify
round: 2
status: open
---

# Open questions: clarify round 2

The [five round 1 answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7776876135)
are recorded in the [specification](spec.md#clarifications). Reply on PR
#185 with one comment starting with `@copilot`. Use a letter per question,
`yes` for its recommendation, or an alternative in five words or fewer.

## Q1: Review after a push

**Question:** When a new commit lands on a ready PR and no review is scheduled for it, should the system start a fresh spec review automatically? (FR-007)

Why it matters: A new commit always blocks merge until reviewed, but starting a paid review on every push can add cost even for bookkeeping changes.

**Recommended:** Option A - Keep the existing automatic reviews when a PR becomes ready and after triage fixes spec findings. For other pushes, tell the maintainer how to request review once the changes are ready.

| Option | Description |
| --- | --- |
| A | Block and prompt the maintainer to request review with `sdd:re-review`. |
| B | Start one review for the latest eligible revision automatically. If that fails, block and show the manual recovery step. |

## Q2: First action on a body-only finding

**Question:** May triage fix a required finding with no inline thread before a person asks it to act? (FR-008)

Why it matters: The check must name the next actor, and the existing triage index normally presents decisions to people after escalation.

**Recommended:** Option A - Let the same rules govern fixes with or without an anchor. Keep human escalation for scope changes, assessment verdict or evidence changes, and the existing round limit.

| Option | Description |
| --- | --- |
| A | Triage acts first on clear, in-scope fixes and sends everything else to a person. |
| B | Always ask a person first through the existing index before triage acts on a body-only item. |

Both options require verified remediation or an authorized person's
explicit dismissal with a reason. Triage cannot dismiss the item on its own.
