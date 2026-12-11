---
feature: 119-devices-rules-pointer
gate: clarify
round: 2
status: answered
---

# Open questions: clarify round 2

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: B, Q2: yes, Q3: 15 minutes`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question, or
`accept Qn: <reason>` to accept a LOW or MEDIUM analyze finding as a known risk.

## Q1: Rules destination

**Question:** Where should the devices guide link to the agents' rules now that the specified file was removed? (FR-001)

Why it matters: the current specified destination no longer exists, so its relative link would be broken.

**Recommended:** Option A: link to the SDD agents' rules section in `.github/copilot-instructions.md`, where the stacked base now keeps the rules.

| Option | Description |
| --- | --- |
| A | Link to the SDD agents' rules section in `.github/copilot-instructions.md` |
| B | Keep the specified destination and wait for it to be restored |
| Short | Provide a different destination (<=5 words) |

**Answer:** A — link to the SDD agents' rules section in `.github/copilot-instructions.md`.

## Previously answered: placement (round 1)

**Question:** Where in `docs/devices.md` should the pointer to the agents' rules go? (FR-002)

Why it matters: readers on a phone skim the introduction and the recipe titles, so the place decides whether they find it.

**Recommended:** Option A: one sentence at the end of the introduction, before *What each client can do*, so every reader sees it first.

| Option | Description |
| --- | --- |
| A | One sentence at the end of the guide's introduction |
| B | A new short recipe, *Read the agents' rules*, at the end of *Recipes* |
| Short | Provide a different short answer (<=5 words) |

**Answer:** A — one sentence at the end of the introduction, before *What each client can do*.
