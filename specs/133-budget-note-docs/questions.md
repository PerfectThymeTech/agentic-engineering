---
feature: 133-budget-note-docs
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question.

## Q1: Where the sentence goes

**Question:** Which document should hold the sentence that each push's result carries the session time left? (FR-002)

Why it matters: The issue leaves the target open, and the acceptance check ("one or two sentences, no other changes") can only be verified against one chosen file.

**Recommended:** Option A: `docs/devices.md` is the page for following and steering sessions from a phone, which is exactly the reader in the issue; `README.md` is an overview and would grow a detail most readers don't need.

| Option | Description |
| --- | --- |
| A | `docs/devices.md`, in the *Answer questions while away from your desk* recipe |
| B | `README.md` |
| Short | Provide a different short answer (<=5 words) |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.
