---
feature: 128-agents-rules-pointer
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

**Question:** Which document should hold the one- or two-sentence pointer to the *SDD agents' rules*? (FR-001)

Why it matters: it decides which page a maintainer on a phone opens to find the rules, and which single file the change touches.

**Recommended:** Option B: `docs/devices.md` is the page for people following work from GitHub Mobile, and its introduction already explains how a session resumes, so a sentence there answers "why did it pause, what will it do next" where that reader already is.

| Option | Description |
| --- | --- |
| A | `README.md`: add the pointer near the *Documentation* section, where every visitor lands first |
| B | `docs/devices.md`: add the pointer to the introduction, next to how sessions resume from any device |
| Short | Provide a different short answer (<=5 words) |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.
