---
feature: 228-verify-preflight-evidence
gate: implement
round: 1
status: answered
revision: b645421582f1f732e4f97494109f14af5f77cafa
---

# Implementation blocker · T010 (answered)

The design is reopened. The fresh analysis and a separate implementation
approval will replace this record. Nothing here approves implementation.

## Settled

### Q6: Native publisher identity

**Question:** Which existing GitHub-native source lets the publisher verify its own Copilot task and session against the current run, attempt and job?

**Answer** ([@marvinbuss on `f4b9ab5`](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7909383776)):
no source cited. Reopen the affected design gates. Separate the completed
ordinary recovery implementation and inspection-only behavior from live
host integration. Track verified native publisher identity as a separate
prerequisite for activation. Preserve all mandatory checks, keep activation
disabled, run fresh analysis and request implementation approval separately.

Recorded in the [spec](spec.md#session-2026-12-21) (FR-010, SC-006) and
the [activation prerequisites](research.md#activation-prerequisites).
This is a scope decision, not evidence that a native binding exists.
The [open Q6](https://github.com/PerfectThymeTech/agentic-engineering/blob/f4b9ab5b19facaee265e29f009a35690eecce6a8/specs/228-verify-preflight-evidence/questions.md)
and the [answered Q5](https://github.com/PerfectThymeTech/agentic-engineering/blob/b645421582f1f732e4f97494109f14af5f77cafa/specs/228-verify-preflight-evidence/questions.md)
remain historical. The earlier [approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7906705973)
covered `0b6f065` only.
