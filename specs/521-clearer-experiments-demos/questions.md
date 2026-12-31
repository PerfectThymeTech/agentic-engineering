---
feature: 521-clearer-experiments-demos
gate: analyze
round: 4
status: open
---

# Question: approval of the correction after the review

Design revision: `198ca956ca3cd3ef91abe47992c9feca0293fcd8`. Q3 approved the design at `a608feaa`.

## Q4: Implementation approval for the correction

**Question:** Do you approve the plan and tasks at this revision for implementation?

Why it matters: the way back in the approved plan would have broken projects with a stored request.

- **New:** a safe way back; a Yes to switching on still leads to the question whether there is a demo; the person's words survive quotation marks and signs in the command. T007 has the checks.
- **Unchanged:** the spec and everything else in the plan.

| Option | Description |
| --- | --- |
| A | Approve the correction (recommended) |
| B | Request changes (describe them) |

**How to answer:** comment on the pull request `@copilot Q4: A` or `@copilot Q4: B, <changes>`.