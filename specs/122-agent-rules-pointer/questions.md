---
feature: 122-agent-rules-pointer
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: B`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question.

## Q1: Where the pointer goes

**Question:** Which page should hold the one-link pointer to the *SDD agents' rules* section of `.github/copilot-instructions.md`? (FR-001)

Why it matters: the issue leaves the page open, and the page decides whether a maintainer on GitHub Mobile finds the link where they already follow an agent's work.

**Recommended:** Option A: `docs/devices.md` is the page for following and answering an agent from a phone, and its intro already explains how a session pauses and resumes, so the pointer fits right after it.

| Option | Description |
| --- | --- |
| A | `docs/devices.md`, in the intro, right after the paragraph about how a new session resumes |
| B | `README.md`, next to the line that points to the full cycle in `docs/process.md` |
| Short | Provide a different short answer (<=5 words) |
