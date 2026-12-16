---
feature: 193-compare-ruleset-checks
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply through the coordinating session with one choice per question.
Use an option letter, `yes` or `recommended` for the recommendation, or
a short alternative (five words or fewer). These answers clarify the
[specification](spec.md); they do not approve implementation.

## Q1: Terminal report

**Question:** How should the terminal report show a branch that both lacks an expected check and requires an extra one? (FR-005)

Why it matters: A maintainer should see both differences at a glance without mistaking a stronger rule for a coverage gap.

**Recommended:** Option A - Keep the existing preflight layout. Separate lines make each finding and its verification step readable on their own.

| Option | Description |
| --- | --- |
| A | One line per outcome (missing, additional or stricter, unknown, or exact match), naming the branch and affected checks with providers, reason and next step where relevant. |
| B | One branch summary followed by a detail line per affected check, with provider, reason and next step. |
| C | One line for the branch with separately labeled lists of differences and shared verification guidance. |

## Q2: Exit behavior

**Question:** Which confirmed differences should make the preflight exit with status 1? (FR-008)

Why it matters: An organization may intentionally require more checks than the checkout lists.

**Recommended:** Option A - A missing check or unmet provider restriction means expected coverage is absent. Stronger policy alone need not fail setup.

| Option | Description |
| --- | --- |
| A | Fail only for missing coverage, including an unmet provider restriction. Report additional or stricter requirements separately without failing for them. |
| B | Fail for any difference, including additional or stricter requirements alone. |
| C | Report all differences as advisory; none alone causes failure. |

An inconclusive GitHub lookup remains `UNKNOWN`. Other failures still cause exit 1.

## Q3: Empty local baseline

**Question:** What should the preflight conclude if the checked-out default-branch ruleset declares no required checks? (FR-004)

Why it matters: A missing declaration could be a checkout mistake or a deliberate decision to require nothing.

**Recommended:** Option A - Avoid calling the target an exact match or labeling all its checks as extras without an explicit baseline.

| Option | Description |
| --- | --- |
| A | Treat both an absent check rule and an empty list as an unknown baseline; ask the maintainer to verify the checkout. |
| B | Treat an explicit empty list as zero expected checks, but an absent check rule as unknown. |
| C | Treat either as zero expected checks if the ruleset is otherwise valid and applies to the default branch. |

This concerns only the checkout. A complete GitHub result with no required
checks is evidence of an empty effective policy, not a failed lookup.
