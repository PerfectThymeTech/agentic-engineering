---
feature: 180-verify-review-acknowledgments
gate: clarify
round: 2
status: answered
presentation_id: P5c5d4a3c
revision: 52b48c6435ed7e4073fc340e14d41b9b29d2905b
---

# Answered questions: clarify round 2

**P5c5d4a3c** · [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7910301179)
chose A for Q10–Q14 on 2026-12-21. See [clarifications](spec.md#clarifications).
This is not implementation approval.

The [revised spec](https://github.com/PerfectThymeTech/agentic-engineering/blob/52b48c6435ed7e4073fc340e14d41b9b29d2905b/specs/180-verify-review-acknowledgments/spec.md)
splits #180 into a read-only **Delivery 1** against `main` and a deferred
integration that keeps FR-001–FR-010 unchanged. If Q10 is B, Q11–Q14 are moot.

## Original choices

## Q10: Split #180

**Question:** Should #180 build a read-only Delivery 1 against main now and defer the publisher? (FR-011–FR-018)

Why it matters: The earlier design cannot be built until #185 lands; Delivery 1 can.

**Recommended:** Option A: Read-only contracts are testable now and cannot publish an unsupported outcome.

| Option | Description |
| --- | --- |
| A | Split: Delivery 1 now; deferred integration gets a new revision and approval later. |
| B | Keep #180 whole and deferred until #185 lands. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-011–FR-018](spec.md#functional-requirements), [dependencies](spec.md#dependencies-and-later-integration-checks).
Scope, premises and consequences: #185 is open and conflicting, #253 has no
design and #249 is unapproved. A starts Delivery 1 only after fresh analysis
and approval; B restores the design analyzed at `352f56e` for approval later.

## Q11: Where the result appears

**Question:** Where should Delivery 1 show its read-only result? (FR-014–FR-016)

Why it matters: A live workflow step is useful but is a change to a running workflow.

**Recommended:** Option A: Zero live change keeps FR-016 trivially true.

| Option | Description |
| --- | --- |
| A | Offline command and fixtures only; no workflow change. |
| B | Also in the existing sweep job summary. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-014–FR-016](spec.md#functional-requirements), SC-008.
Scope, premises and consequences: Delivery 1 makes no write either way.

## Q12: Ledger-commit restriction

**Question:** Should any ledger-commit restriction ship before #249 settles round accounting? (FR-009, FR-010)

Why it matters: The #216 collision is real, but #249 may change how rounds are counted.

**Recommended:** Option A: Avoids changing counters twice and keeps Delivery 1 read-only.

| Option | Description |
| --- | --- |
| A | Defer all of FR-009 and FR-010 to the integration. |
| B | Now add only a guard refusing standalone operational ledger commits. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-009, FR-010](spec.md#deferred-functional-requirements), SC-004.
Scope, premises and consequences: B changes a live triage push path now and
needs its own tests against #216.

## Q13: Body-only findings

**Question:** How should Delivery 1 report body-only findings before #185 lands? (FR-017)

Why it matters: Body-only findings are not threads and #185 has not fixed their identity.

**Recommended:** Option A: Keeps thread results useful without guessing #185's rules.

| Option | Description |
| --- | --- |
| A | Report each as awaiting integration; never proven. |
| B | Mark the whole PR incomplete while any exists. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-017](spec.md#functional-requirements).
Scope, premises and consequences: B can hide proven thread outcomes.

## Q14: Unclear grouped claims

**Question:** How should Delivery 1 treat a grouped claim whose state is unclear? (FR-011, FR-014)

Why it matters: #253 owns recovery of failed grouped claims; Delivery 1 must not take it over.

**Recommended:** Option A: Reports the problem without retiring or re-presenting the claim.

| Option | Description |
| --- | --- |
| A | Reconfirmation required with a reason code; #253 retires claims. |
| B | Classify inline instructions only; grouped claims wait for #253. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-011, FR-014](spec.md#functional-requirements).
Scope, premises and consequences: B leaves grouped decisions unclassified in Delivery 1.

## Blocked

None.

## Settled

- Q1–Q5: A, [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896778004) on [P57057207](https://github.com/PerfectThymeTech/agentic-engineering/blob/e78b3a234e272f63ddc8dd9b84e7a4b973660889/specs/180-verify-review-acknowledgments/questions.md); recorded in [spec clarifications](spec.md#clarifications). Still binding.
- Q6–Q8: A, [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896962572) on [Pd7a98363](https://github.com/PerfectThymeTech/agentic-engineering/blob/81379161ff4f2e7fd3c115d668d1883dee2ac95a/specs/180-verify-review-acknowledgments/questions.md) at design `ed78d66`; govern the deferred integration only.
- Q9: Implementation approval at `352f56e`, [never answered](https://github.com/PerfectThymeTech/agentic-engineering/blob/05c0f79aa39822a0634d66a15432a964843b9318/specs/180-verify-review-acknowledgments/questions.md); superseded by the scope revision. No approval carried forward.

### Frozen presentation

```json
{
  "presentation": {
    "gate": "clarify", "revision": "52b48c6435ed7e4073fc340e14d41b9b29d2905b",
    "presentation_id": "P5c5d4a3c", "ready_ids": ["Q10", "Q11", "Q12", "Q13", "Q14"],
    "prior_ids": ["P57057207", "Pd7a98363"]
  },
  "presented": {
    "gate": "clarify", "revision": "52b48c6435ed7e4073fc340e14d41b9b29d2905b",
    "presentation_id": "P5c5d4a3c", "status": "ready"
  }
}
```