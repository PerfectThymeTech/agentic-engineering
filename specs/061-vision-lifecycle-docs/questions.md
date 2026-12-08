---
feature: 061-vision-lifecycle-docs
gate: clarify
round: 2
status: open
---

# Open questions: clarify round 2

The revised spec (FR-012 to FR-015) needs two decisions before planning. Answer in one pull request comment that starts with `@copilot`, for example `@copilot Q1: A, Q2: A`. `yes` accepts the recommended options.

## Q1: Product naming

**Question:** Should the diagrams and document name the product "Cowork" alone, or keep "Microsoft Copilot or Cowork"? (FR-005, FR-012, FR-014)

Why it matters: The loops name Cowork as the connection point, and mixed naming makes the diagram ambiguous.

**Recommended:** Option A: Use "Cowork" in the loops and note once in the text that Microsoft Copilot can fill the same role. This keeps the diagrams uncluttered and the issue's wording intact.

| Option | Description |
| --- | --- |
| A | "Cowork" in diagrams; the text notes Microsoft Copilot can fill the same role |
| B | "Microsoft Copilot or Cowork" everywhere |
| Short | Provide a different short answer (<=5 words) |

## Q2: Feedback channel to agents

**Question:** How does Cowork communicate feedback and insights to the agents in the development cycle? (FR-012, FR-014)

Why it matters: The diagram needs one concrete channel on the return arrow, and the repository's process only has issues and pull request comments.

**Recommended:** Option A: Through GitHub issue and pull request comments (new or updated issues), which agents already read.

| Option | Description |
| --- | --- |
| A | GitHub issue and pull request comments, including new or updated issues |
| B | Only new issues; feedback never goes into existing pull requests |
| Short | Provide a different short answer (<=5 words) |
