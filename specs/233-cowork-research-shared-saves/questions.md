---
feature: 233-cowork-research-shared-saves
gate: analyze
round: 4
status: answered
revision: 2a31e43
---

# Answered convergence decision: final publication uncertainty

### Original question answered in PR comment 7849936852

The independent recheck found that the final manifest replacement can clear
the shared lock before a subsequent durability or read-back failure is
reported. The exception records a partial result only in the original private
work. A new participant may therefore see an unlocked record without evidence
that final verification failed. The approved plan requires the final manifest
to be the last shared write and disallows an independent completion file.

**Recommended: A.** Reopen the affected design gates and review a protocol
that preserves a shared block through uncertain final publication.

| Option | Effect |
| --- | --- |
| A | Reopen the design gates for a reviewed finality protocol before implementing T013. |
| B | Provide an alternative that satisfies FR-014 and the approved last-write constraint, for review before implementation. |

**Answer:** A, provided by @marvinbuss in PR comment
[7849936852](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7849936852)
on 2026-12-18. Reopen the affected design gates, revise final save
verification and review T014–T016 together; run analysis and stop for fresh
implementation approval. No implementation, live service activity, rollout,
pilot update or merge is authorized by this answer.

---

# Completed analyze pass 3

### Analyze pass 3 answer: T013 verification coverage

**Question:** How should T013 verify the updated manifest schema and shipped
layouts? (A1, MEDIUM)

T013 changes `schemas/project-manifest.schema.json` and the shared
Workbench save contract, but its planned check runs only
`test_research_saves.py`. T012's schema and package verification predates
these changes. The focused test does not explicitly require the schema
self-check or verify that both extracted package layouts carry the same
updated helper and schema build.

**Recommended: A.** Include the schema self-check and both-layout package
and extracted-helper identity checks in T013, using the existing quickstart
commands.

| Option | Effect |
| --- | --- |
| A | Add the applicable schema and both-layout package checks, with expected outcomes, to T013. |
| B | Cite existing focused tests that demonstrably cover these exact schema and package paths, and use them as T013's checks. |
| C | Accept the gap as a known MEDIUM risk with a reason. |
| Short | Provide another resolution in 10 words or fewer. |

**Answer:** A, provided by @marvinbuss in PR comment
[7850259089](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7850259089)
on 2026-12-18. Add the schema self-check and both package-layout checks,
including extracted helper and schema identity with expected outcomes, to
T013; revise the plan and rerun analysis. This does not approve
implementation or authorize live changes or a pilot update.

---

## Analyze pass 4

The revised plan and tasks have no unresolved cross-artifact findings.
T013's focused regression, schema self-check, both-layout package build and
extracted helper/schema identity checks are aligned with the plan, quickstart,
data model and contract. All checklist items are checked.

## Q1: Approve the revised design for implementation?

**Question:** Do you approve the revised specification, plan and tasks,
including T013–T016, for implementation?

Why it matters: Implementation remains blocked until you approve this
reviewed finality design and its validation scope. The previous approval
covered T009–T012 only.

| Option | Description |
| --- | --- |
| A | Approve implementation of the revised design and synthetic verification only. |
| B | Request specific changes; implementation remains blocked. |

Reply on PR #240 with `@copilot Q1: A` to approve or `@copilot Q1: B <changes>`.
No live tenant activity, installation, pilot update, rollout, permission
change, thread closure or merge is included.

# Revised Cowork design: implementation approval

## Historical implementation approval (Q2)

**Question:** Do you approve the revised specification, plan and tasks T009-T012 for implementation?

Why it matters: This replaces the earlier recovery and shortcut rules.
Each write will require durable intent, every participant will see the
verification block, and only independently verified group shortcuts will
qualify. The same save still needs just one named confirmation.

**Recommended:** Option A. Require durable progress, shared verification and verified group shortcuts before the next candidate.

Review the [design revision](https://github.com/PerfectThymeTech/agentic-engineering/commit/afcacdb9f3eeda868b571de04599c79d83d517f3):
[specification](spec.md#clarifications),
[plan](plan.md#revised-publication-and-location-decisions),
[contract](contracts/workbench.md#review-revision) and [tasks](tasks.md#phase-8-review-revision---safe-shared-publication-and-reopening).

| Option | Effect |
| --- | --- |
| A | Approve implementation of T009-T012 and synthetic verification only. |
| B | Request specific design changes; implementation remains blocked. |

**Answer:** A, confirmed in the live session by @marvinbuss on 2026-12-18
for the unchanged design above, presented at `afbd4f0`. Local implementation
and synthetic verification only. No live data access, installation, OneDrive
or pilot updates, permissions changes, rollout, thread closure or merge.

## History: shared destination and round summary

**Original question:** What should a participant see first when opening a project and deciding whether to continue after a technical round?

Why it matters: The participant needs to distinguish the shared record from
a private draft and understand what another round would resolve.

**Recommended:** Option A: Keep the destination and save state visible,
then summarize the evidence and unresolved questions before the decision.
This makes a provisional save understandable without opening another file.

| Option | Description |
| --- | --- |
| A | Destination and access first; then findings, remaining gaps and Stop or Continue. Show the save result separately. |
| B | Brief and open decisions first; show the selected folder and access as a compact secondary line before the next action. |
| C | Compact destination and progress counts in chat; put detailed findings and gaps in a linked brief before Stop or Continue. |

**Answer:** A. In a new session, support pointing to a colleague's existing
location and continuing from the existing context. This decision does not
authorize tenant access or a live update.

---

<!--

# Revised Cowork design: implementation approval

## Historical implementation approval (Q2)

**Question:** Do you approve the revised specification, plan and tasks T009-T012 for implementation?

Why it matters: This replaces the earlier recovery and shortcut rules.
Each write will require durable intent, every participant will see the
verification block, and only independently verified group shortcuts will
qualify. The same save still needs just one named confirmation.

**Recommended:** Option A. Require durable progress, shared verification and verified group shortcuts before the next candidate.

Review the [design revision](https://github.com/PerfectThymeTech/agentic-engineering/commit/afcacdb9f3eeda868b571de04599c79d83d517f3):
[specification](spec.md#clarifications),
[plan](plan.md#revised-publication-and-location-decisions),
[contract](contracts/workbench.md#review-revision) and [tasks](tasks.md#phase-8-review-revision---safe-shared-publication-and-reopening).

| Option | Effect |
| --- | --- |
| A | Approve implementation of T009-T012 and synthetic verification only. |
| B | Request specific design changes; implementation remains blocked. |

**Answer:** A, confirmed in the live session by @marvinbuss on 2026-12-18
for the unchanged design above, presented at `afbd4f0`. Local implementation
and synthetic verification only. No live data access, installation, OneDrive
or pilot updates, permissions changes, rollout, thread closure or merge.

## History: shared destination and round summary

**Original question:** What should a participant see first when opening a project and deciding whether to continue after a technical round?

Why it matters: The participant needs to distinguish the shared record from
a private draft and understand what another round would resolve.

**Recommended:** Option A: Keep the destination and save state visible,
then summarize the evidence and unresolved questions before the decision.
This makes a provisional save understandable without opening another file.

| Option | Description |
| --- | --- |
| A | Destination and access first; then findings, remaining gaps and Stop or Continue. Show the save result separately. |
| B | Brief and open decisions first; show the selected folder and access as a compact secondary line before the next action. |
| C | Compact destination and progress counts in chat; put detailed findings and gaps in a linked brief before Stop or Continue. |

**Answer:** A. In a new session, support pointing to a colleague's existing
location and continuing from the existing context. This decision does not
authorize implementation or publication.

-->

## Original implementation approval (superseded for the revision)

**Original question:** Do you approve the spec, plan, and tasks for implementation?

**Answer:** A, approve implementation. No live uploads, installation,
permission changes, rollout or merge.

## Clarification round 2: review findings

The [maintainer's answer](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7844427168)
selects A on each of the following. The exact questions and answers are
recorded in the [specification](spec.md#clarifications).

| Review thread | Design decision |
| --- | --- |
| [E4978965034](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965034) | Persist each item's intent and verified progress; never replay an ambiguous write. |
| [E4978965095](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965095) | Keep verification pending in shared state, blocking writers until verified completion or owner reconciliation. |
| [E4978965222](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965222) | Accept verified group shortcuts only with canonical identity, matching record and passing ownership and access checks. |

These are design choices only. The previous approval does not cover them.
