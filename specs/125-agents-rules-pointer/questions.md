---
feature: 125-agents-rules-pointer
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

## Q1: Where the pointer goes

**Question:** Which document should hold the one-sentence pointer to the *SDD agents' rules*? (FR-003)

Why it matters: The acceptance criteria allow exactly one link, so the choice decides which readers find it and which file the change touches.

**Recommended:** Option B: `docs/devices.md` is the page for people who follow and answer agents from GitHub Mobile, the exact audience in the issue; its intro already explains how sessions pause and resume, so a pointer to the rules fits there.

| Option | Description |
| --- | --- |
| A | `README.md`, in the *Quick start* or *Documentation* area, where every visitor lands first |
| B | `docs/devices.md`, at the end of its introduction, next to how sessions pause and resume |
| Short | Provide a different short answer (<=5 words) |
