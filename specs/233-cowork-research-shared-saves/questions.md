---
feature: 233-cowork-research-shared-saves
gate: analyze
round: 2
status: open
revision: afcacdb9f3eeda868b571de04599c79d83d517f3
---

# Revised Cowork design: implementation approval

## Q2: Implementation approval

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

**How to answer:** A maintainer can comment `@copilot approve` on
[PR #240](https://github.com/PerfectThymeTech/agentic-engineering/pull/240)
or explicitly approve the revised Phase 8 design in a live session.
To request changes, describe them instead. This does not authorize live
data access, installation, permissions changes, pilot updates, rollout,
thread closure or merge.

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
