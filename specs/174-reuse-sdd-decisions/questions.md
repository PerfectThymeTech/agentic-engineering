---
feature: 174-reuse-sdd-decisions
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

These three decisions are independent. Reply on [PR #222](https://github.com/PerfectThymeTech/agentic-engineering/pull/222)
with `@copilot` and the IDs you want to answer. Use an option letter,
`yes` for the recommendation, or a custom answer of up to five words per ID.
Unanswered items remain open. This is not implementation approval.

## Q1: Binding technical rules

**Question:** Which sources may settle a technical choice without asking a maintainer again? (FR-004)

Why it matters: A team convention or a suggested practice is not necessarily a requirement.

**Recommended:** Option A - Use only binding rules in the constitution or explicitly designated project standards with verifiable human approval. This keeps the boundary clear across sessions.

| Option | Description |
| --- | --- |
| A | Require a designated source in the project, the approved revision and a matching scope. |
| B | Also allow other project documents if a human explicitly approved the exact rule as binding for that scope. |
| Short | Name another source boundary in five words or fewer. |

Both options preserve explicit same-feature answers and require asking about
conflicts or missing evidence. See [FR-004–006](spec.md#functional-requirements).

## Q2: What needs action

**Question:** How should the list show what needs an answer now and which decisions are already settled? (FR-002)

Why it matters: A maintainer scanning on a phone should not mistake context for a request to reconfirm.

**Recommended:** Option A - Put open choices first, followed by settled choices with sources. Show approval on its own only after clean analysis.

| Option | Description |
| --- | --- |
| A | One short list: answerable items first, blocked items with prerequisite IDs next, then a separate section for sourced answers. |
| B | Group open and blocked items by requirement, linking shared decisions by ID. Keep sourced answers in a separate reference section. |
| Short | Describe a different layout in five words or fewer. |

Both layouts keep [final approval](spec.md#functional-requirements) separate.

## Q3: More questions than fit in a round

**Question:** If six independent clarification questions are ready, should a maintainer be able to answer all six in one reply? (FR-003)

Why it matters: The current limits of five clarification questions and ten asynchronous analysis questions can require an extra exchange even when no answer depends on another.

**Recommended:** Option A - Let one reply cover all ready items at the current stage. Keep the limits for display only, so the list stays readable without requiring extra replies.

| Option | Description |
| --- | --- |
| A | Yes. Show all ready IDs in one list and allow answers across display groups of five or ten. |
| B | No. Show all IDs but accept only the current group of five or ten; recheck the rest before offering the next group. |
| Short | Give a different grouping rule in five words or fewer. |

Neither option allows answering a dependent choice before its prerequisites
are settled or skipping a fresh scan. See [FR-003, FR-007–009](spec.md#functional-requirements).
