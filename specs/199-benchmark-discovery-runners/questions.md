---
feature: 199-benchmark-discovery-runners
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Answer on [PR #209](https://github.com/PerfectThymeTech/agentic-engineering/pull/209)
in one comment starting with `@copilot`, or in a live session. Use a letter,
`yes` for the recommendation, or a short alternative (up to five words) per
question. These decisions do **not** authorize live jobs.

## Q1: Live job limit

**Question:** How many pairs of jobs may a maintainer start with one manual request? (FR-001)

Why it matters: Each pair uses two runners and a burst of jobs could itself change queue times.

**Recommended:** Option A - Keep the first comparison small and require a fresh decision for each repeat.

| Option | Description |
| --- | --- |
| A | Exactly one pair (two jobs), each running all three cases. |
| B | Default to one pair; allow up to three pairs (six jobs) on explicit request. |
| C | Default to one pair; allow up to five pairs (ten jobs) on explicit request. |

## Q2: Reading the results

**Question:** How should the comparison table show whether the faster runner also produced reliable results? (FR-006)

Why it matters: A combined average can hide a slow period or missing jobs.

**Recommended:** Option A - Keep one table with adjacent results for each time window so readers can compare delays and failures together.

| Option | Description |
| --- | --- |
| A | Two rows per window, one per runner, with sample counts, pickup and execution statistics, failures, parity and job links. Follow with limitations and the recommendation. |
| B | One row per metric per window with runner columns side by side and a difference column. Put the recommendation first and job links and limitations below. |

## Q3: Minimum evidence

**Question:** How many comparable pairs and distinct time windows must support a recommendation to switch? (FR-007)

Why it matters: With fewer than 20 observations the nearest-rank 95th percentile is just the maximum.

**Recommended:** Option B - Require repeats in two non-overlapping windows and treat smaller samples as exploratory. This is a minimum, not a guarantee of statistical confidence.

| Option | Description |
| --- | --- |
| A | At least 10 pairs in each of two windows; flag the unstable tail estimate. |
| B | At least 20 pairs in each of two windows (at least 80 jobs overall). |
| C | At least 20 pairs in each of three windows (at least 120 jobs overall). |

These are evidence thresholds, not launch targets. Stop at any time and retain the current runner if evidence is insufficient.

## Q4: Meaningful improvement

**Question:** How much sooner must ubuntu-slim start in each comparable window to justify recommending it? (FR-008)

Why it matters: A small median gain can hide a longer wait for the slowest jobs.

**Recommended:** Option B - Require a measurable gain in typical pickup and no worse 95th percentile (p95) in every window. Correct matching results, compatibility and no increase in failure rate remain mandatory for every option.

| Option | Description |
| --- | --- |
| A | Any lower median pickup with no worse p95 pickup. |
| B | Median pickup at least 2 seconds and 10% lower, with no worse p95 pickup. |
| C | Both median and p95 pickup at least 2 seconds and 10% lower. |

## Q5: Read-only permission check

**Question:** Should an authorized live job verify PR access with a real read in addition to running the fixed examples? (FR-003)

Why it matters: Fixed records keep the work identical but cannot prove that the runner can read PRs.

**Recommended:** Option A - Verify access separately without letting changing PR data affect matching results. Offline checks never contact GitHub.

| Option | Description |
| --- | --- |
| A | Make one bounded read per job in the benchmark repository. Record success or failure only, never use the response as discovery input, and identify the check in execution timing. |
| B | Check declared read-only permissions and checkout only. Report actual PR access as unverified and withhold adoption until verified separately. |
