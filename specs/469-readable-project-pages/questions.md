---
feature: 469-readable-project-pages
gate: clarify
round: 1
status: open
---

# Questions: P469a

## Q1: When does the card before the upload appear?

Why it matters: Today the target folder is named above every later card of a
cycle, and a separate card appears only if the cycle had none. After Stop, the
design, the review and the decisions still follow, so the summary on the Stop
card is old when the upload starts.

| Option | Description |
| --- | --- |
| A (recommended) | Always one card directly before the upload, with the summary of that moment. The rule for all earlier cards goes away. After Stop, this is one more click |
| B | Only if there was no Stop or Continue card. One click less, but a person who chose Stop doesn't see the decisions before the upload |

## Q2: When is a mandatory requirement without a part of the solution a finding?

Why it matters: In a first conversation there is no solution yet. The check then
reports nearly every mandatory requirement, and nobody can settle that. All four
findings that were still open in the live test came from this check.

| Option | Description |
| --- | --- |
| A (recommended) | Only once a solution exists: a decision point, a decision record or a component inside the solution |
| B | Always, as today, only with better words |

# How to answer

One comment on the pull request: `P469a Q1: A, Q2: A`.
