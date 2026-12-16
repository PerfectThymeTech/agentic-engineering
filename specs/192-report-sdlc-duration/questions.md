---
feature: 192-report-sdlc-duration
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Send the four choices to the coordinating project for the local session
(`/speckit-agentic-start 192`). Use `Q1: …, Q2: …, Q3: …, Q4: …`.
For each question, give a letter, `yes` or `recommended` to accept the
recommendation, or a different short answer (five words or fewer).
These decisions do not approve implementation.

## Q1: Reading the report

**Question:** How should the report arrange stages, overlapping work and gaps so readers can see where time went at a glance? (FR-001)

Why it matters: An eight-minute queue can be easy to miss among dozens of job events.

**Recommended:** Option A - This matches the requested stage breakdown and
keeps the evidence beside each result without suggesting the rows add up.

| Option | Description |
| --- | --- |
| A | Lead with opening-to-merge time, then a stage table with one row per round, duration or gap, and evidence. Show CI attempts and agent sessions below on the same time scale. |
| B | Use one chronological list interleaving all stages, attempts and sessions, with duration or gap and evidence on each line. |
| C | Group by waiting and running first, then show stages and overlapping intervals within each group with their evidence and gaps. |

## Q2: Merge readiness

**Question:** Which event should start the final wait for merge when checks pass before the pull request enters the merge queue? (FR-005)

Why it matters: Starting at queue entry leaves out the time a mergeable change waited for a maintainer.

**Recommended:** Option A - It includes the maintainer's wait without treating
“ready for review” as “ready to merge”. If historical evidence is insufficient,
report a gap rather than backdating readiness from current status.

| Option | Description |
| --- | --- |
| A | Start when all required checks and review conditions are demonstrably satisfied for the final revision and stay satisfied until queue entry or direct merge. |
| B | Measure only the final successful queue entry to merge, labeled as queue time; leave readiness unknown without a separate readiness event. |
| C | Require an explicit timestamped declaration of merge readiness on the final revision, even if all checks and reviews are visible. |

## Q3: Implementation

**Question:** Which events should bound implementation when work pauses or the final verification adds more tasks? (FR-004)

Why it matters: Approval may precede work by hours, and finishing the initial tasks may not finish the change.

**Recommended:** Option A - This separates pickup delay from the implementation
window and includes follow-up work without calling pauses active effort.
Missing boundaries remain gaps.

| Option | Description |
| --- | --- |
| A | First recorded start of implementation through final successful verification that no tasks remain, including pauses. |
| B | Human approval through that final verification, including pickup delay and pauses. |
| C | Each recorded implementation start or restart through its pause or completion, with verification shown separately. |

## Q4: Partial human answers

**Question:** When a human answers a round of questions in several replies, which reply ends the wait? (FR-003)

Why it matters: A quick first answer can leave the work blocked on a second decision.

**Recommended:** Option A - This measures how long the round remained blocked
without charging later agent processing to the human.

| Option | Description |
| --- | --- |
| A | End at the reply that supplies the last required decision; leave the round incomplete if a decision is missing. |
| B | End at the first valid answer and label the interval as time to first response. |
| C | Measure each question from publication to its own answer, showing overlapping waits without summing them. |
