---
feature: 160-task-evidence
gate: clarify
round: 1
status: answered
---

# Answered questions: clarify round 1

[Answered by @marvinbuss on 2026-12-15](https://github.com/PerfectThymeTech/agentic-engineering/pull/162#issuecomment-7731125132):
**Q1: A**. Keep the profile unchanged and verify its pointer to the shared rule.

## Q1: Guidance for the implementing agent

**Question:** Should the `sdd-developer` profile inherit the evidence rule from the shared instructions or repeat it in the profile itself? (FR-003)

Why it matters: Issue #160 names the profile, but the [single-source rule](../../docs/setup.md#one-source-for-the-agents-rules)
keeps instructions in one place so follow-up sessions without the profile get the same guidance.

**Recommended:** Option A - The profile already directs the agent to the shared
implementation rules. One copy avoids conflicting guidance as the rules evolve.

| Option | Description |
| --- | --- |
| A | Keep the profile unchanged. Put the rule in the shared implementation instructions and verify that the profile points there. |
| B | Require the rule in the profile itself as well, making a documented exception to the single-source rule. |

Both options keep the tasks, analyze and implement preset changes in scope
and leave SDD gates unchanged.
