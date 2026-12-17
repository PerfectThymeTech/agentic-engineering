---
feature: 178-preserve-sdd-approval
gate: analyze
round: 1
status: open
---

# Open questions: analyze pass 1

[Clarification round 1](spec.md#clarifications) is complete. Reply on
[PR #224](https://github.com/PerfectThymeTech/agentic-engineering/pull/224)
with `@copilot` and one choice per finding. These decisions revise the
design for another analysis pass; they do not approve implementation.

## Q1: Verify this PR's first approval

**Question:** How should this PR obtain a verifiable approval before the new approval process is available? (I1, HIGH)

Why it matters: T001 would stop immediately if the current process records only a login.

**Recommended:** Option A - Use a direct reply naming the question commit for this PR. This meets the same evidence standard without depending on a future notification or making an exception.

[T001, T008 and T010](tasks.md) require the [request and answer](contracts/approval.md#request-and-answer)
before the new notice and recording rules exist. The current
[analyze step](../../tooling/speckit/presets/agentic-sdd/commands/speckit.analyze.wrap.md#L165-L190)
records only the login and a history note. An ordinary “approve” reply
to today's notice would not identify the question commit.

| Option | Description |
| --- | --- |
| A | Add the sequence to the plan and T001 preconditions. After a clean pass, publish the question naming the full design revision, then ask for `@copilot approve <full question commit>`. Verify the reply and record both references in the approval step before any work. |
| B | Require a separate prerequisite change to publish and verify revision-bound notices before this PR can ask for approval. Keep T001 blocked until that is available. |
| Short | Another resolution in ten words or fewer. |

## Q2: Verifiable follow-up tasks

**Question:** How should a fixed follow-up instruction include the check that proves the work is complete? (I2, HIGH)

Why it matters: Copying a requirement gives an expected outcome but may not say how to verify it.

**Recommended:** Option A - Include an exact, already approved check and outcome in a fixed clause, never a free-form addition.

[The append rule](contracts/approval.md#appended-work) prohibits
continuations, while [convergence](../../tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md#L13-L18)
requires the check and expected outcome in every task. T007 and T010
must agree on what can be generated, validated and handed to implementation.

| Option | Description |
| --- | --- |
| A | Update the contract and T007/T010 to append a fixed inline verification clause copied from a uniquely linked approved check and outcome. Reject altered or additional text; require review if no unique match exists. |
| B | Keep the single obligation verbatim. Limit automatic additions to obligations that already contain a complete check and outcome in a defined format. Review the rest. |
| Short | Another resolution in ten words or fewer. |

## Q3: Trace the fields each task must enforce

**Question:** How should the tasks identify the exact fields they must validate? (C1, HIGH)

Why it matters: A reference to an entire record does not show which task checks each constraint.

**Recommended:** Option A - Name the fields once in the data model and cite them from the existing tasks. This makes coverage checkable without changing behavior.

The [data model](data-model.md#inputs) describes some fields only in prose.
The [tasks](tasks.md) cite some individually and others by record, leaving
the exact field-to-task mapping incomplete under the analysis coverage rule:

| Task | Coverage to make explicit |
| --- | --- |
| T002 | Request identity and pass; answer author, authorization, times, command and notice linkage alongside the existing revision and approval references |
| T003 | Artifact mode and bytes alongside the path |
| T005 | Decision, revision, action, earliest gate and differences with locations and rules |
| T007 | Phase, unique task ID, completion state, instruction, continuations and source |

| Option | Description |
| --- | --- |
| A | Add canonical `Record.field` names to the data model and cite them inline in each implementing task. |
| B | Define the same fields in the model and put the explicit field citations in indented verification lines under each implementing task. |
| Short | Another resolution in ten words or fewer. |
