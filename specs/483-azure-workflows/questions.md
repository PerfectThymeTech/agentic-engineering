---
feature: 483-azure-workflows
gate: analyze
round: 2
status: answered
---

# Implementation approval

Design revision: `4b2c52373c933da59806021a6d953f2c649bff7e`. The answers to the first list (P483a) are in the
[clarifications](spec.md#clarifications).

## Q8: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation? Approving also confirms these agent decisions: Q6: a round for a pull request that was closed while it waited ends without a report (nobody reads it there); Q7: a run needs only its own GitHub environment, but every Azure environment that exists must accept only `main` (`int` is deployed before `preview-1` exists); visual: the flowchart in the guide stays, and the text above it says what exists now.

Why it matters: Implementation starts once you approve. Nothing is deployed, and everything stays switched off.

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them, or name an agent decision to overturn) |

**Answer:** [Approved on #492](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8212223524),
including the agent decisions, with two small additions: commands in the output of the
container are ignored, and the wording of links to answers. It does not cover the merge.

## Q9: What the check of a stage leaves out

**Answer:** [Yes, with one exception, on #492](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8212504300).
The matching sentences in the plan and the data model are approved with it.

## Q10: Size

**Question:** May workflow and scripts have up to 480 lines instead of 450 (SC-004)? They have 475.

Why it matters: About 11 lines are for a gap that was found during the implementation: a pull
request could make `infra` a link to other files of GitHub's machine, for example the sign-in
of `az`, and its container would get them. 6 lines are for the exception in Q9.

**Answer:** [Yes, on #492](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8212764999). It does not cover the merge.

## Q11: Findings of the first review

**Answer:** [Decided on #492](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8213409344):
the build of the image may use root inside its container; the check of a stage says that a
condition exists, not that it is right; a place that can't be emptied afterwards gives *not
run*; an older commit never replaces a newer round. Spec and plan don't change.
