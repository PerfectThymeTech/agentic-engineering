---
feature: 200-gate-dispatch-ids
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply in one comment on [PR #210](https://github.com/PerfectThymeTech/agentic-engineering/pull/210)
with `@copilot Q1: A, Q2: A, Q3: A` to accept all recommendations, or
substitute your choices. You can also answer in a live session.

## Q1: Unconfirmed lock

**Question:** If the PR head is unchanged but triage cannot verify its SDD gates run, should the review agent still start? (FR-004)

Why it matters: Today the agent can start after a dispatch timeout even though an earlier green check may still be visible.

**Recommended:** Option A - Preserve current behavior while making the uncertainty explicit. Neither option treats a receipt as a gate result or automatically retries the same dispatch.

| Option | Description |
| --- | --- |
| A | Continue with a warning and instructions to check active runs and the current PR checks before intervening. |
| B | Skip the agent, perform normal cleanup and ask the maintainer to verify the checks before starting a new round. |

## Q2: Operator summary

**Question:** How should the summary show which run belongs to triage and what the maintainer should do next? (FR-003)

Why it matters: A link alone can look like confirmation that the gate has already reported the lock.

**Recommended:** Option A - Put the verified link or unresolved status first, as requested in #200, and keep the result separate.

| Option | Description |
| --- | --- |
| A | Lead with the linked run and attempt or “Unresolved”; follow with the PR revision and observed outcome or recovery action. |
| B | Use a table with separate columns for PR revision, run and attempt, observed outcome and next action. |

## Q3: Dispatch scope

**Question:** Should triage capture receipts only when it starts a review round or also when it dispatches SDD gates after cleanup? (FR-001)

Why it matters: Only the opening step guesses the run ID today; the optional closing dispatch does not wait for a result.

**Recommended:** Option A - Fix the ambiguous lookup without changing the closing path that overlaps #185.

| Option | Description |
| --- | --- |
| A | Capture the opening dispatch only; leave the closing path unchanged. |
| B | Capture both when they already dispatch, without adding a closing wait or changing when checks are rerun or skipped. |

For each question, reply with a letter, `yes` or `recommended` for the
recommendation, or a different short answer (five words or fewer).
