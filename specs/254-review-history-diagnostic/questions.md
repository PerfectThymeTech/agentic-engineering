---
feature: 254-review-history-diagnostic
gate: analyze
round: 1
status: open
presentation_id: P254d
---

# Open questions: analyze round 1

**Presentation ID: `P254d`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254d Q12: A, Q13: A, Q14: A, Q15: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open. `Q12: yes`
or `Q12: recommended` accepts that recommendation. A short answer allows ten
words. Write `accept Q15: <reason>` to accept the MEDIUM finding behind Q15
as a known risk.

Revision: spec, plan and tasks at commit `cf365e3`, after the
reconciliation with #247's merged contract (`d081219`). Pass 1 found four
findings, all ready; none is blocked. The review size is within limits
(15 tasks, 4 story phases, largest phase 4), so there's no `SIZE` item.
Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "cf365e3", "pass": 1, "finding_ids": ["I1", "I2", "U1", "C1"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| I1 | Inconsistency | HIGH | data-model.md:51-52; contracts/reviewed-digests.md:53; tasks.md:58 | The Boundary record omits the eligibility that FR-004 and #241 require |
| I2 | Inconsistency | MEDIUM | data-model.md:17-30; research.md:98-99; tasks.md:74 | Scope order and head binding differ between FR-002, R4 and Stage binding; no scope test |
| U1 | Underspecification | MEDIUM | spec.md:252-277; contracts/reviewed-digests.md:20-30 | Unstated whether per-view digests encode the complete verified set |
| C1 | Coverage | MEDIUM | tasks.md:58; contracts/reviewed-digests.md:31-34 | T004 has no citation or test for `incident_head` and `report` |

Checked and not raised: drift after the cut-off is settled by Q8 and stays
consistent with #241 (it declines present agreement and never redefines
the incident set); every FR and SC maps to at least one task; no
constitution conflict; no evidence is directed into `tasks.md`; tests come
first within each task.

## Ready

### Group 1 of 1 (Q12–Q15)

## Q12: Boundary eligibility

**Question:** How should boundary eligibility enter the canonical Boundary record? (I1, HIGH)

Why it matters: FR-004 says a boundary-digest match verifies eligibility,
and the [#241 Boundary](../241-hosted-lock-history/data-model.md) includes
eligibility. But the [Boundary record](data-model.md#canonical-records-r5)
holds only thread, instruction, reply and start IDs, so a boundary whose
eligibility changed would still produce `agree`.

**Recommended:** Option A: it matches #241's Boundary directly. Option B
would miss escalations, which use their own reply.

| Option | Description |
| --- | --- |
| A | Add `Boundary.eligible` (bool, per #215's rule) to `data-model.md`, contract step 3 and T004's citations. Add a T004 test: flipping one boundary's eligibility changes the boundary digest. |
| B | Leave the record unchanged and document that boundary eligibility comes from the referenced `Start.eligible`. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements); I1.
Scope, premises and consequences: changes the data model, the digest
contract and T004's wording, so tasks and analyze rerun. The spec already
requires eligibility.

## Q13: Scope order and head binding

**Question:** Which head must a stage's live head equal, and is scope checked first? (I2, MEDIUM)

Why it matters: FR-002 checks scope first. But
[Stage binding](data-model.md#stage-binding-fr-002-r1-r4) lists scope last
and stops on the first unknown field in that order. Research R4 binds the
head to both the approval and the reference, while the data model binds
it to the approval only. The reference now names its incident head
(`e4da6d6`), and #185's live head is still `e4da6d6`. T006 has no test for
a scope mismatch.

**Recommended:** Option A: the reference's eligibility was computed at the
incident head. A later head could change eligibility and turn a real match
into a confusing mismatch.

| Option | Description |
| --- | --- |
| A | Make scope the first Stage binding row. Live head must equal the approval's head and the reference's `incident_head`, otherwise `equivalence not established` (`scope mismatch`) before any read. Align R4, and add that test to T006. |
| B | Make scope first, but require the live head to equal only the approval's head; `incident_head` is binding metadata. Align R4 and add the T006 test. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-002](spec.md#functional-requirements); I2.
Scope, premises and consequences: A stops every run once #185's head moves
until a new reference is accepted. B allows runs at later heads. Either
option changes the data model, R4 and T006.

## Q14: What the reviewed digests encode

**Question:** What should each view's reviewed digests encode? (U1, MEDIUM)

Why it matters: #241's reference keeps each view's incident-time sequence,
omissions included. FR-004 says digests are computed from the reference but
doesn't say which content they hold. If the offline author encoded the
incident-time view, `agree` would mean "the same omissions as during the
incident".

**Recommended:** Option A: present agreement means agreement with the
verified set. The outcome rules and the contract's 19/7 example already
assume it.

| Option | Description |
| --- | --- |
| A | State in FR-004 and the digest contract that each view's digests and counts encode the complete verified incident set (19 starts, 7 boundaries) in that view's own IDs, never an incident-time observation. |
| B | Encode each view's incident-time observation, omissions included. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements); U1.
Scope, premises and consequences: A is a spec clarification, so clarify,
plan, tasks and analyze rerun on the clarified text. B would change what
`agree` means and conflicts with FR-005.

## Q15: Tests for the reconciled digest fields

**Question:** How should T004 cover the reconciled `incident_head` and `report` fields? (C1, MEDIUM)

Why it matters: the [digest contract](contracts/reviewed-digests.md)
rejects a non-hex `incident_head` and an empty `report`, but T004 cites only
the entity and lists no test for either field. That validation could ship
untested.

**Recommended:** Option A: each constrained field gets a cited
implementing task and a negative test.

| Option | Description |
| --- | --- |
| A | In T004, cite `data-model.md` Reviewed digest set.incident_head and Reviewed digest set.report, and add tests: a missing or non-hex `incident_head` and a missing or empty `report` are rejected. |
| B | Rely on T004's existing "extra or missing fields" test. |
| C | Accept as a known risk (reason required). |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [tasks.md T004](tasks.md#phase-2-foundational-blocking-prerequisites); C1.
Scope, premises and consequences: A rewords T004, so analyze reruns.

## Blocked

None.

## Settled

Q11 was answered (A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7913973897)
to presentation `P254c` at spec revision `190c9a0`. Q1–Q7 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153)
to presentation `P254a` at spec revision `790766f`. Q8–Q10 were answered
in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7910254088)
to presentation `P254b` at spec revision `ef78d1f`. All are integrated
under `## Clarifications` in [spec.md](spec.md).

- Q1 (#247 contract dependency): A. Clarify and plan continue; analyze and implementation approval wait until #247's revised contract is human-approved. Covers: [FR-014](spec.md#functional-requirements).
- Q2 (pre-check reader equivalence): A. Run the digest-checked, byte-for-byte extracted trusted script with a read-only client. Covers: [FR-002](spec.md#functional-requirements).
- Q3 (token scopes): A. `GITHUB_TOKEN` with read scopes only; matching effective access needs demonstrated equal read visibility. Covers: [FR-002](spec.md#functional-requirements).
- Q4 (private identity reference): short answer "Compare independently reviewed aggregate digests". The reference stays out of hosted runs; runs compare reviewed aggregate digests. Covers: [FR-004](spec.md#functional-requirements). Q8 and Q9 follow from it.
- Q5 (run approval): B. A dispatch input links the written approval, verified before any read. Covers: [FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements). Q10 follows from it.
- Q6 (caps): A. 20 pages per view; 60 requests and 3 minutes per stage; 200 requests and 10 minutes per run; 50% rate-limit reserve; 2-minute exit reserve. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q7 (outcome location and conclusion): A. Run log only; the conclusion reflects only whether the diagnostic ran safely. Covers: [FR-007](spec.md#functional-requirements).
- Q8 (digest granularity): A. Per view, reviewed start-sequence and boundary-set digests, start and boundary counts and a cut-off; events after the cut-off are drift. Only these, never the private source. Covers: [FR-004](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements).
- Q9 (digest location): A. A versioned default-branch file from its own independently reviewed PR, read only from the trusted checkout. Covers: [FR-004](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements).
- Q10 (approval acceptance): A. A maintainer's comment under the existing rule, naming repository, PR, head SHA and reference version; the approval ID is in the run name and each approval allows one run. The reply adds: prove single use under concurrent attempts, reruns and delayed run visibility, or stop before the diagnostic. Covers: [FR-008](spec.md#functional-requirements), [FR-010](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes). Q11 follows from it.
- Q11 (proof of single use): A. The approval also names the diagnostic workflow file and run number; the job proceeds only when its own workflow and `GITHUB_RUN_NUMBER` match and `GITHUB_RUN_ATTEMPT` is 1. The listing check is an extra refusal, never proof. Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).
