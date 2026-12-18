---
feature: 179-validation-tiers
gate: analyze
round: 11
status: answered
revision: 470e14205632075edb781767c0eed75e14c65065
presentation_id: P179d
---

# Analysis pass 7 · P179d

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with `P179d Q18: A` for the recommendation or `P179d Q18: B` for the
alternative. This is one decision about both suites, not implementation
approval. Implementation stays paused until a clean rescan and separate approval.

### Analysis scan

```json
{"revision":"470e14205632075edb781767c0eed75e14c65065","pass":7,"finding_ids":["O1"]}
```

## Ready

## Q18: Evidence for indirect observations

**Question:** What must Project prove when a test reads a value after another call or receives results through a caller-owned object? (O1, HIGH)

Why it matters: A copy can stay unchanged while the original object changes.
For example, counting runs can leave the same totals but change a run
record. The handoff reader updates an evidence object without returning it.
Neither a successful return nor a list of earlier writes proves final state.

**Recommended:** Option A. It preserves independent behavioral coverage
without claiming an isolated driver can inspect the subject's private memory.

| Option | Description |
| --- | --- |
| A | Define Project proof by observable behavior at driver-owned boundaries. Check every non-exempt expectation against typed values, live output destinations, captures and real fixture operations. Keep exact in-process semantics mandatory in Harness; never claim hidden state. |
| B | Require independent proof of the exact in-process post-state as well. Keep implementation blocked until a separately trusted observer is designed and demonstrated. |
| Short | Another resolution in ten words or fewer. |

Depends on: none. Covers [FR-005/006 and SC-003](spec.md#functional-requirements),
[the evidence contract](contracts/validation.md#complete-observation-inventory),
T021 and T024. [O1 evidence: full inventory and differential observations](https://github.com/PerfectThymeTech/agentic-engineering/blob/470e14205632075edb781767c0eed75e14c65065/specs/179-validation-tiers/research.md#where-the-observation-point-matters).

Both options keep exactly five Harness-only sites, all original tests and
variants, exact-attempt confirmation, full-only installation and unchanged
permissions. Neither allows a missing Project observation to count as a
pass. Apply the selected rule across reused inputs, nested aliases, output
parameters, captures, fixture callbacks and indirect requests in one
revision, not as additional exceptions.

**Answer:** [@marvinbuss, P179d Q18: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7848561494).
Apply the behavioral equivalence rule to both suites. This directs the O1
remediation, not risk acceptance or implementation approval.

## Blocked

None.

## Settled

The [versioned decisions](https://github.com/PerfectThymeTech/agentic-engineering/blob/470e14205632075edb781767c0eed75e14c65065/specs/179-validation-tiers/spec.md#clarifications)
retain the earlier choices and their sources. [Q16 A and Q17 A](https://github.com/PerfectThymeTech/agentic-engineering/blob/1ed9dfb41cde21131dde5355eb344f0aa872c1e4/specs/179-validation-tiers/questions.md)
settle the original-input site and the opaque queue suffix. They do not
decide how to verify the remaining indirect observations.

<!-- Frozen presentation. Prompt, options, terms and evidence above are part of this record.
{
  "presentation":{"gate":"analyze","revision":"470e14205632075edb781767c0eed75e14c65065","presentation_id":"P179d","ready_ids":["Q18"],"prior_ids":["P179a","P179b","P179c"]},
  "presented":{"Q18":{"gate":"analyze","revision":"470e14205632075edb781767c0eed75e14c65065","presentation_id":"P179d","status":"ready"}},
  "decision":"Evidence equivalence for indirect observations",
  "scope":"FR-005/006, SC-003, T021 and T024 across both suites and every variant",
  "premises":["Exactly five Harness-only sites","Original suites remain mandatory","An earlier copy, private snapshot or return alone cannot establish later object state"],
  "consequences":"One rule for all aliases, output parameters, captures and indirect fixtures; no additional exemption, rollout or implementation approval.",
  "prerequisites":[],
  "findings":[{"revision":"470e14205632075edb781767c0eed75e14c65065","pass":7,"id":"O1","severity":"HIGH","location":"contracts/validation.md: Complete observation inventory; tasks.md: T021","summary":"The design does not establish when driver-owned observations suffice for post-call aliases and in-place outputs. A copy or return alone cannot prove the original later state.","source":"https://github.com/PerfectThymeTech/agentic-engineering/blob/470e14205632075edb781767c0eed75e14c65065/specs/179-validation-tiers/research.md#where-the-observation-point-matters"}]
}
-->
