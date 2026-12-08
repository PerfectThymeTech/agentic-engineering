---
feature: 081-review-guidelines-link
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: B, Q2: yes, Q3: 15 minutes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question, or
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known risk.

## Q1: Row layout and position

**Question:** Where in the README's documentation table should the new "Review guidelines" row go, given that it keeps the existing two-column layout (link first, one-line description second)? (FR-001, FR-003)

Why it matters: The issue asks for the row "next to the other process documents", and its position decides what a reader sees together at a glance; this is the feature's only visual output.

**Recommended:** Option A: Directly after the "Process" row, so the review guidelines sit next to the document that describes the review stage, which matches the issue's scenario.

| Option | Description |
| --- | --- |
| A | Directly after "Process" (second row), one row in the existing two-column style |
| B | Directly before "Constitution" (second to last), grouping the two documents every review checks |
| C | At the end of the table, after "Constitution" |
| Short | Provide a different short answer (<=5 words) |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

## Q2: Row description

**Question:** Which one-line description should the "Review guidelines" row use in its second column? (FR-002)

Why it matters: The description is the row's only content besides the link, and it is what tells a new contributor whether the document is meant for them.

**Recommended:** Option A: It mirrors the opening of `REVIEW.md` (the guidelines apply to every reviewer) and names what they cover, in the style of the other rows.

| Option | Description |
| --- | --- |
| A | `What every reviewer (people, Copilot code review, and the spec-conformance reviewer) checks on a pull request` |
| B | `Review guidelines for people and agents` (the wording already used in the repository layout block) |
| C | `What reviewers check on every pull request: traceability, scope, tests, and the constitution` |
| Short | Provide a different short answer (<=5 words) |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.
