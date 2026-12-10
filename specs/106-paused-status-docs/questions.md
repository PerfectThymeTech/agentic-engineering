---
feature: 106-paused-status-docs
gate: clarify
round: 1
status: answered
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A, Q2: yes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question.

## Q1: Duplicate wording in `docs/process.md`

**Question:** The first paragraph of section 7 in `docs/process.md` already says "the status block shows ⏸️ **Paused** and the task count (for example `12/30 tasks; next T013`)", and that paragraph only ends after the converge text ("...analyzed and approved again before anything else is built."), so should the new sentence still be added word for word at the very end of that paragraph? (FR-002)

Why it matters: It decides whether the page repeats a fact it already states, and exactly where the sentence lands for the acceptance check.

**Recommended:** Option A: The issue's acceptance criterion 2 and its constraints ask for exactly this sentence in exactly this place, and this is a throwaway live test of the pipeline, so following the issue literally keeps the test faithful.

| Option | Description |
| --- | --- |
| A | Add the sentence word for word at the very end of the paragraph, after "...before anything else is built." (accept the repetition) |
| B | Add the sentence word for word right after the existing pause sentence ("...next T013`)."), still inside the first paragraph |
| C | Don't change `docs/process.md`, because it already says this; drop acceptance criterion 2 and task T002 |
| Short | Provide a different short answer (<=5 words) |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

## Q2: Placement in `docs/devices.md`

**Question:** Should the new sentence in `docs/devices.md` be its own paragraph between the *Two kinds of cloud sessions* table and the paragraph that starts "Both kinds can run the full SDD pipeline"? (FR-001)

Why it matters: "Directly after the table" can mean a new paragraph or the start of the existing next paragraph, and the acceptance check needs one exact position.

**Recommended:** Option A: A separate paragraph keeps the existing paragraph's wording untouched, as the issue's constraints require.

| Option | Description |
| --- | --- |
| A | Its own paragraph, separated by blank lines, directly after the table |
| B | Prepended to the start of the existing "Both kinds can run..." paragraph |
| Short | Provide a different short answer (<=5 words) |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.
