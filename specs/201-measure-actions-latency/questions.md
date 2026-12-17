---
feature: 201-measure-actions-latency
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply in one [PR #208 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/208)
starting with `@copilot`, or answer in a live session. To accept all four
recommendations, comment `@copilot Q1: yes, Q2: yes, Q3: yes, Q4: yes`.
Replace any `yes` with an option letter or a short answer (up to five words).

## Q1: Comparison layout

**Question:** What should a maintainer see first when comparing two windows? (FR-009)

Why it matters: A fall in total jobs can hide a longer wait or less incoming work.

**Recommended:** Option A - This keeps the compact comparison from #201 and lets readers check a slow job without reading logs.

| Option | Description |
| --- | --- |
| A | Start with a side-by-side Markdown table of workload, pickup, execution and handoffs, showing sample sizes and gaps. Follow with grouped details and links to outliers. |
| B | Lead with paired rows for each workflow and job, linking outliers inline. Put workload totals and handoffs last. |
| C | Lead with handoff outcomes and delays, then compare runner use and link to the slowest jobs. |

## Q2: Handoff endpoints

**Question:** Which events and follow-up actions should the first report time? (FR-006)

Why it matters: Asking for the next step and completing that step can be minutes apart.

**Recommended:** Option A - This measures how long it takes to initiate the next step without mixing in its execution. Show a gap when the link or timestamp is missing.

| Option | Description |
| --- | --- |
| A | Time an eligible submitted review to the linked triage dispatch, and an eligible paused session ending to the posted continuation request. |
| B | Time only eligible review submission to linked triage dispatch. |
| C | Measure both paths in A and separately time review to published triage outcome and pause to next session start. |

## Q3: Window boundaries

**Question:** If a run is created before the cutoff but a job or retry starts after it, which window should include that work? (FR-001)

Why it matters: Counting only jobs that finished before the cutoff can hide the longest delays.

**Recommended:** Option A - Keep each run together so that a slow pickup cannot move its jobs into the next group. Use inclusive starts and exclusive ends.

| Option | Description |
| --- | --- |
| A | Group jobs and retries by original run creation, and handoffs by triggering event. Include later observations through the stated observation time and flag spillover. |
| B | Count runs, attempts, jobs and handoffs by their own creation or trigger times. Show later finishes with their starting group. |
| C | Group by original run or trigger as in A, but use only evidence through the cutoff. Report unfinished work as outstanding at that point. |

## Q4: Missed versus unresolved work

**Question:** What should prove that a required follow-up was missed rather than delayed or hidden from view? (FR-007)

Why it matters: A held run with no jobs may still be followed by a separate successful dispatch.

**Recommended:** Option A - A missing match alone cannot rule out a later recovery or a gap in accessible history.

| Option | Description |
| --- | --- |
| A | Require an explicit final record that the eligible request went unfulfilled. Otherwise show outstanding or unknown, even after the window ends. |
| B | Also count a miss when complete history proves an eligible obligation remained unfulfilled through a documented deadline. Without a deadline or full coverage, do not infer a miss. |
