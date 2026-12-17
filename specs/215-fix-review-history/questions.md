---
feature: 215-fix-review-history
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply on [PR #223](https://github.com/PerfectThymeTech/agentic-engineering/pull/223)
with `@copilot Q1: A` or `@copilot Q1: B`.

## Q1: A history that looks complete

**Question:** When a review history reports that it has reached the end without errors, what proof should gates and triage require before deciding whether a resolved thread still needs work? (FR-004)

Why it matters: In the replay, stopping at 600 events revived five completed instructions, but a different pull request could genuinely end at 600.

**Recommended:** Option A — Confirm coverage of the relevant round starts
independently when they determine the outcome. This catches a silently
short read without treating a particular page count as suspicious.

| Option | Description |
| --- | --- |
| A | Require independent confirmation of the relevant round history. If it is unavailable, report incomplete evidence and block. |
| B | Accept one complete, internally consistent history with an explicit end and stable observation boundary, unless other evidence contradicts it. This cannot detect a silently omitted tail on its own. |

Both choices block on known gaps, contradictions and read errors. Neither
changes merge policy or treats resolution as proof of acknowledgment.
Reply with the option letter, `yes` for the recommendation, or a short alternative.
