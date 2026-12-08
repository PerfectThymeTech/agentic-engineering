---
feature: 061-vision-lifecycle-docs
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot Q1: A, Q2: yes, Q3: B`.
- **In a live agent session**, answer in chat when the agent asks.

`yes` or `recommended` accepts the recommended option. You can also answer in
your own words in five words or fewer for short-answer questions. Write
`defer Qn: <reason>` to defer a low-impact clarify question.

## Q1: Product icons source

**Question:** Where should the product icons in the detailed diagram come from? (FR-005)

Why it matters: Icon licensing and offline rendering differ by source, and the repository has no icon assets yet.

**Recommended:** Option A: Reference each product's official, publicly licensed icon pack and store only the files that the license allows in `docs/diagrams/assets/`. This renders everywhere and stays traceable to a source.

| Option | Description |
| --- | --- |
| A | Store licensed official icons in the repository and reference them from the diagram |
| B | Use emoji and text labels only, with no vendor icons |
| C | Hot-link icons from external URLs |
| Short | Provide a different short answer (<=5 words) |

## Q2: Detailed diagram format

**Question:** In which format should the detailed icon diagram be authored? (FR-005)

Why it matters: The format decides whether the diagram is diff-reviewable and editable by agents.

**Recommended:** Option A: An SVG file that embeds the icons, linked from the document, with a text description alongside. SVG is text, reviewable, and renders on GitHub.

| Option | Description |
| --- | --- |
| A | Hand-authored SVG with embedded icons, plus a text description |
| B | A PNG exported from a design tool |
| C | Mermaid with icon images where supported |
| Short | Provide a different short answer (<=5 words) |

## Q3: Document location and name

**Question:** Where should the document live? (FR-007)

Why it matters: It determines which entry points link to it and how it relates to `docs/process.md` and `docs/diagrams/`.

**Recommended:** Option A: `docs/vision.md`, linked from the README documentation table and `docs/process.md`.

| Option | Description |
| --- | --- |
| A | `docs/vision.md`, with diagram assets under `docs/diagrams/` |
| B | A new section in `docs/process.md` |
| C | `docs/lifecycle.md` |
| Short | Provide a different short answer (<=5 words) |

## Q4: Other integrated tools

**Question:** Which other tools and services should the detailed diagram show besides GitHub (issues, Copilot, Actions) and Microsoft Copilot or Cowork? (FR-005, FR-006)

Why it matters: The issue says "other integrated tools" without naming them, so the diagram scope is open.

**Recommended:** Option A: Only tools already used by this repository: Microsoft Teams (meeting transcripts), GitHub Issues and Pull Requests, GitHub Actions, GitHub Mobile, and VS Code or Copilot CLI. This keeps the diagram truthful to what the repository supports.

| Option | Description |
| --- | --- |
| A | Only tools this repository already uses or documents |
| B | Option A plus extension points such as Azure DevOps, Jira, or Slack, marked as optional |
| Short | Provide a different short answer (<=5 words) |
