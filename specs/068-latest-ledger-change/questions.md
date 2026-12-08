---
feature: 068-latest-ledger-change
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A, Q2: yes, Q3: yes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question.

## Q1: JSON status output

**Question:** Should the machine-readable status output (`gates.py status --format json`) also report the latest history entry? (FR-001, FR-004)

Why it matters: It decides whether the change touches only the printed status or also the JSON that scripts could read, and what the tests must check.

**Recommended:** Option A: the issue asks only for a printed `Last change:` line and scopes the change to "only the status output"; nothing in the repository reads the JSON form today, so adding a key there is unrequested scope.

| Option | Description |
| --- | --- |
| A | No: only the printed (markdown) status gets the `Last change:` line; JSON output stays unchanged |
| B | Yes: also add a `last_change` key to the JSON output (empty or absent when there is no history) |
| Short | Provide a different short answer (<=5 words) |

## Q2: Line format and position

**Question:** Exactly how and where should the `Last change:` line appear in the printed status? (FR-001, FR-003)

Why it matters: The tests assert the exact line, and the same text appears in every pull request's status block.

**Recommended:** Option A: plain text that starts with `Last change:` matches the acceptance criterion literally, and placing it right after the gate table keeps it "under the gates" and above the open-questions notice, which is the call to action.

| Option | Description |
| --- | --- |
| A | Plain line after the gate table, separated by a blank line, before any open-questions notice: `Last change: 2026-12-07 — clarify passed after 1 round(s)` |
| B | Same position, with the label in bold: `**Last change:** 2026-12-07 — clarify passed after 1 round(s)` |
| C | Plain line as in A, but at the very end of the output (after any open-questions notice) |
| Short | Provide a different short answer (<=5 words) |

## Q3: Idea assessment ledgers

**Question:** Should idea assessment ledgers (`.specify/assessments/<NNN>-<slug>/gates.md`) show the `Last change:` line too, not only feature ledgers?

Why it matters: Both kinds use the same status command; it decides whether the assessment status block on assessment pull requests changes and whether tests cover both kinds.

**Recommended:** Option A: both kinds share the same history format and status command, and a maintainer checking an assessment from a phone has the same need.

| Option | Description |
| --- | --- |
| A | Yes: every ledger kind shows the line |
| B | No: only feature (SDD) ledgers show the line |
| Short | Provide a different short answer (<=5 words) |
