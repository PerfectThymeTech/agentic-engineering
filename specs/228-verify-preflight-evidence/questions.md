---
feature: 228-verify-preflight-evidence
gate: clarify
round: 1
status: answered
presentation_id: P228a
revision: 022844ad8ca025814eb493247562b6855e3f761f
---

# Clarify round 1 · P228a

[@marvinbuss answered on PR #251](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826)
on 2026-12-20 for `022844a`. Both answers are [recorded in the spec](spec.md#clarifications).
Neither authorizes implementation or activation.

**2026-12-21 update:** [Maintainer redesign on `f816f79`](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897262109)
retains Q1 A and supersedes Q2 A only for ordinary checkpoint reliability.
Missing optional telemetry no longer blocks that work. The advanced
evidence gap remains. The original choices below are historical, not
a new prompt or a selection of Q2 B.

## Settled

### Q1: Required environments — A

**Question:** Which sessions must demonstrate a positive result from the installed command for this prerequisite?

Why it matters: This determines the required acceptance runs and the support list for #244.

**Recommended:** Option A. This targets the reported failure without assuming a local session has cloud run identity.

| Option | Description |
| --- | --- |
| A | Copilot cloud agent first; report local sessions as unsupported until separately proven. |
| B | Require both Copilot cloud agent and local Copilot sessions before handoff. |

Depends on: none. Covers: [FR-001, FR-002, FR-008](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
Scope: Native proof for #228. The reported stop was in the cloud.
The merged candidate simulates both local and cloud sessions.

### Q2: Missing native capacity contract — A

**Question:** If no existing source can prove session capacity, how far should this change proceed?

Why it matters: This determines whether a partial diagnostic change can be planned; neither choice clears #244 without native proof.

**Recommended:** Option A. This keeps the positive installed result an acceptance condition instead of repeating the offline demonstration.

| Option | Description |
| --- | --- |
| A | Keep #228 open for native proof. Stop before implementation if planning cannot verify a source. |
| B | Re-scope this increment to installed diagnostics and safe refusal; require a separate tracked prerequisite for positive proof before #244. |

Depends on: none. Covers: [FR-002, FR-004, FR-005, FR-008](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
Scope: Any required environment without verifiable capacity. No source
binding active session readings to the writer and attempt has been verified.
No approved fallback with independently verifiable usage and remaining
allowance has been identified.

## Blocked

None.

## Context

[GitHub's SDK metrics](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/usage-and-billing)
describe context and accumulated usage for a connected session. That does
not establish which session the installed command is observing, how fresh
the readings are, or whether enough time, context and credit remain for
the proposed action. If you know an existing GitHub-native source, please
link its contract, not credentials or session data. A workflow ceiling
or completed run total is insufficient.

[The merged investigation](../176-batch-sdd-pushes/research.md#checkpoint-only-revision-pr-221-at-007dc7f)
and [#244](https://github.com/PerfectThymeTech/agentic-engineering/issues/244)
separate evidence from rollout. No answer retries #221.

### Frozen presentation

```json
{"gate":"clarify","revision":"022844ad8ca025814eb493247562b6855e3f761f","presentation_id":"P228a","ready_ids":["Q1","Q2"],"prior_ids":[]}
```

Both choices were ready at publication, with no prior decisions, findings
or replies. The options above are fixed for this presentation.
