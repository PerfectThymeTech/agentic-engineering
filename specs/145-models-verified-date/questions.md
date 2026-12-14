---
feature: 145-models-verified-date
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A, Q2: B 2026-12-15`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question, or
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known risk.

## Q1: Existing "verified on" sentence

**Question:** The "Models per agent" section already says the IDs were "verified on 2026-12-07 with `gh aw models`", so how should the new note relate to that sentence? (FR-001)

Why it matters: If the note is simply added, the section shows two different "verified" dates, and acceptance criterion 1 is arguably already met today.

**Recommended:** Option A: the existing sentence is already the "when verified" note, so updating its date keeps exactly one date and the smallest possible change.

| Option | Description |
| --- | --- |
| A | Update the date in the existing sentence; no new sentence |
| B | Add a new, separate one-sentence note and remove the date from the existing sentence |
| C | Change nothing: the existing sentence already meets the acceptance criterion |
| Short | Provide a different short answer (<=5 words) |

## Q2: Which date counts as "last verified"

**Question:** Which date should the note give as the day the models were last verified? (FR-002)

Why it matters: "Verified" in that section means the IDs were checked against the account's model list (`gh aw models`); this live check only shows that one model ran a session, and the table's `sdd-developer` row still names `claude-opus-5.5` until #143 merges.

**Recommended:** Option B: only a fresh check of the account's model list confirms every ID in the table; this session can't run it, so a maintainer gives the date.

| Option | Description |
| --- | --- |
| A | 2026-12-14, the date of this live check session |
| B | The date a maintainer last ran `gh aw models` and saw every ID in the table (give it as `B YYYY-MM-DD`) |
| C | Keep 2026-12-07 |
| Short | Provide a different short answer (<=5 words) |
