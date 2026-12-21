---
feature: 228-verify-preflight-evidence
gate: analyze
round: 1
status: answered
presentation_id: P228b
revision: 628ee3a4a4183c2a5c3099ad1a63c01645dedc7d
---

# Analysis pass 1 · P228b

[@marvinbuss answered Q3 A and Q4 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897668091)
for `628ee3a` on 2026-12-21. The [original presentation](https://github.com/PerfectThymeTech/agentic-engineering/blob/57f86eb2c505b392acdc26f774beaf24511420fc/specs/228-verify-preflight-evidence/questions.md)
is preserved below. Neither answer approves implementation.

### Analysis scan

```json
{"revision":"628ee3a4a4183c2a5c3099ad1a63c01645dedc7d","pass":1,"finding_ids":["A1","C1"]}
```

## Settled

### Q3: Cloud writer proof boundary — A

**Question:** Where must the identity of the only permitted writer be verified? (A1, HIGH)

Why it matters: A command can check that supplied records agree without proving who called it.

**Recommended:** Option A. Keep the existing cloud publisher responsible for identity. Require evidence that it can verify its own invocation, not just a public run ID.

| Option | Description |
| --- | --- |
| A | Require a verified native host check plus installed consistency checks. |
| B | Require independent caller verification inside the installed command. |
| Short | Your own resolution in ten words or fewer. |

Depends on: none. Covers: [FR-001–003, FR-005–006](spec.md#functional-requirements),
[SC-001–003](spec.md#measurable-outcomes).

[A1 · HIGH · trust boundary](https://github.com/PerfectThymeTech/agentic-engineering/blob/628ee3a4a4183c2a5c3099ad1a63c01645dedc7d/specs/228-verify-preflight-evidence/contracts/ordinary.md#L10-L32):
[T004, T006 and T010](tasks.md) test projections and replay but not the
host's independent ownership check before ordinary work and save.
[Observed run and job records](research.md#ordinary-recovery-decisions-2026-12-21)
can corroborate a launch, not authenticate a caller. For A, specify and
test the host's native source, recheck and refusal procedure alongside
the command. For B, require a documented existing native binding accessible
to the subprocess before designing its positive path. Under either choice,
require evidence of the binding before claiming success; if unavailable,
inspect only. No new access, live experiment or telemetry prerequisite.

### Q4: First failing regression — A

**Question:** Which ordinary recovery failure should the first test expose before any fix? (C1, HIGH)

Why it matters: The original refusal happened before work started, while status still succeeded.

**Recommended:** Option A. It tests the interruption and next-task boundary together.

| Option | Description |
| --- | --- |
| A | Test resuming at the next open task after lost acknowledgement without optional telemetry. |
| B | Test the before-action boundary without optional telemetry before testing recovery. |
| Short | Your own resolution in ten words or fewer. |

Depends on: none. Covers: [FR-001, FR-004–006](spec.md#functional-requirements),
[SC-001, SC-003](spec.md#measurable-outcomes).

[C1 · HIGH · regression coverage](https://github.com/PerfectThymeTech/agentic-engineering/blob/628ee3a4a4183c2a5c3099ad1a63c01645dedc7d/specs/228-verify-preflight-evidence/tasks.md#L17-L30):
T001 can turn green with status alone; the work check waits until T006.
The [merged baseline](gates.md#history) does not expose the historical
selector. Revise T001/T002 to exercise and restore the selected installed
ordinary boundary in the disposable fixture, resequence its prerequisites
and keep both boundaries and status in final coverage. Neither option
reintroduces the old selector or treats a fixture as cloud authority.

### Frozen presentation · P228b

```json
{"gate":"analyze","revision":"628ee3a4a4183c2a5c3099ad1a63c01645dedc7d","presentation_id":"P228b","ready_ids":["Q3","Q4"],"prior_ids":["P228a"]}
```

## Blocked

None.

## Settled

### Clarify round 1 · [P228a](https://github.com/PerfectThymeTech/agentic-engineering/blob/628ee3a4a4183c2a5c3099ad1a63c01645dedc7d/specs/228-verify-preflight-evidence/questions.md)

[@marvinbuss answered on PR #251](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826)
on 2026-12-20 for `022844a`. Both answers are [recorded in the spec](spec.md#clarifications).
Neither authorizes implementation or activation.

**2026-12-21 update:** [Maintainer redesign on `f816f79`](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897262109)
retains Q1 A and supersedes Q2 A only for ordinary checkpoint reliability.
Missing optional telemetry no longer blocks that work. The advanced
evidence gap remains. The original choices below are historical, not
a new prompt or a selection of Q2 B.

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

### Historical context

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

### Frozen presentation · P228a (superseded list)

```json
{"gate":"clarify","revision":"022844ad8ca025814eb493247562b6855e3f761f","presentation_id":"P228a","ready_ids":["Q1","Q2"],"prior_ids":[]}
```

Both choices were ready at publication, with no prior decisions, findings
or replies. The options above are fixed for this presentation.
