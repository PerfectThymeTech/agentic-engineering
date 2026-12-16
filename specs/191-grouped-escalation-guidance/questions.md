---
feature: 191-grouped-escalation-guidance
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Answer in one [PR #194 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/194)
starting with `@copilot`, or in a live session. To accept both recommendations,
comment `@copilot Q1: A, Q2: A`. You can also use `yes` or `recommended`
for either choice.

## Q1: Notice layout

**Question:** How should the notice show which threads can be answered together and which need an inline reply? (FR-003)

Why it matters: A maintainer should see the available action for each thread on a phone without opening the index first.

**Recommended:** Option A - Put the index link and grouped instructions first when usable, then one compact list with the reply options beside each thread. This keeps the choice visible without duplicating the index.

| Option | Description |
| --- | --- |
| A | One list. Label each link “Grouped or inline” or “Inline only” beside its attribution and status. |
| B | Two sections, “Grouped or inline” and “Inline only”. Put the index link and guidance in the first section and omit empty sections. |
| Short | Suggest a different layout in five words or fewer. |

## Q2: Thread attribution

**Question:** Whose name should appear beside each pending thread link? (FR-003)

Why it matters: The reviewer who raised a finding and the account that escalated it can differ, and the current notice shows only a count.

**Recommended:** Option A - Show the original reviewer as plain text. This identifies the source of each finding without sending extra mentions.

| Option | Description |
| --- | --- |
| A | Name the original reviewer; leave the escalation author in the linked conversation. |
| B | Name both the original reviewer and the escalation author, with their roles. |
| C | Name only the escalation author; leave the reviewer in the linked conversation. |
| Short | Specify another attribution in five words or fewer. |
