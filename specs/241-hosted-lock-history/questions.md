---
feature: 241-hosted-lock-history
gate: implement
round: 2
status: open
---

# T008: Hosted verification

## Q9: Hosted identity proof

**Question:** Where are the separate read-only authorization and fresh, sanitized results from all five hosted readers for #185, or should T008 remain stopped?

[Q7](#q7-verified-incident-reference--stop) and [Q8](#q8-implementation-approval)
cover offline work only. Neither green CI nor `@copilot continue` authorizes
a hosted read. [T008](tasks.md#phase-6-cross-cutting-verification) requires
each reader (gates, sweep, pre-check, locked snapshot and publication) to
verify both original views independently against the same incident reference:
19/19 ordered starts and 7/7 boundaries per view. Counts alone do not prove
[identity or coverage](contracts/incident-reference.md#hosted-identity-proof).

Reply on [PR #247](https://github.com/PerfectThymeTech/agentic-engineering/pull/247)
with `@copilot Q9: <authorization reference and sanitized results location>`
or `@copilot Q9: stop` if unavailable. Share only safe coverage results and
diagnostics, never identities, raw records or private trace links. Do not
trigger triage for evidence. Neither answer lifts the #185 hold.

## Revised design: approval (answered, analyze round 3)

### Analysis scan

```json
{"revision":"5fdc96811f261d22e519c51a27ea6617dc5fa044","pass":3,"finding_ids":[]}
```

### Q8: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: `@copilot approve` starts the offline implementation stage
for [design 5fdc968](https://github.com/PerfectThymeTech/agentic-engineering/tree/5fdc96811f261d22e519c51a27ea6617dc5fa044/specs/241-hosted-lock-history).
The checklist is complete (16/16). **Q7 still stops T001 before fixture
creation** until a maintainer separately approves the independent agent's
exact passing report and the matching sanitized input is available.
Design approval is not report approval or permission for hosted verification.
The private comparison is not being repeated or certified here. #185 stays on hold.

| Option | Description |
| --- | --- |
| A | Approve the revised offline design, subject to Q7. |
| B | Request changes: describe what should change. |

**Answer:** [@marvinbuss approved](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7897054566)
the revised offline design `5fdc968` on 2026-12-20 (A). This approval
did not itself release T001 or approve an independent report.

## Settled decisions

[@marvinbuss’s 2026-12-20 revision](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7896903367)
supersedes only the inspection method in [P241b Q3](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7850230380).
See the [revised procedure](spec.md#session-2026-12-20). Q6 applies only
to the earlier design. [Previous decision record](https://github.com/PerfectThymeTech/agentic-engineering/blob/a0a241b56c31f2f39b079dee61443575c97813fe/specs/241-hosted-lock-history/questions.md).

### Q7: Verified incident reference — stop

**Question:** Where can we access a sanitized copy of the original #185 replay or a maintainer-verified reconstruction covering all 19 starts and seven reply boundaries?

[T001](tasks.md#phase-1-setup--failing-reproducer) requires the
[incident reference](data-model.md#incident-evidence-model) before writing
the regression. The two cited acquisitions, one reply and aggregate counts
cannot establish the other events or which five boundaries differed.

**Answer:** [@marvinbuss chose stop](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7887751481)
on 2026-12-20 in response to [Q7](https://github.com/PerfectThymeTech/agentic-engineering/blob/1b821ef099232ce3767af7338c8a9b305b63867e/specs/241-hosted-lock-history/questions.md#q7-verified-incident-reference).
Implementation stopped before fixture creation.

**Superseding decision:** [@marvinbuss approved the exact report and input](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7897130444)
on 2026-12-20 and [requested continuation](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7897143632).
The stop is lifted only for offline use of `185-replay-v1` matching both
[verified digests and observation keys](gates.md#history). Stop again if
the evidence changes or cannot be verified. Hosted verification is not
authorized and #185 remains on hold.

## Prior approval (answered)

[Original Q6 record](https://github.com/PerfectThymeTech/agentic-engineering/blob/735feb55eae58db4d33a669d7eff8558a6f533c6/specs/241-hosted-lock-history/questions.md)
— analyze round 2, approved offline scope only.

### Analysis scan

```json
{"revision":"1260d0088181775ac5d170d9bcc990c79268c561","pass":2,"finding_ids":[]}
```

### Q6: Implementation approval — A

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: [#241](https://github.com/PerfectThymeTech/agentic-engineering/issues/241)
is tracking only. Explicit approval of [design 1260d00](https://github.com/PerfectThymeTech/agentic-engineering/tree/1260d0088181775ac5d170d9bcc990c79268c561/specs/241-hosted-lock-history)
starts implementation automatically, beginning with T001. Without a
verified incident reference, work stops before creating the replay.
The checklist is complete (16/16).

| Option | Description |
| --- | --- |
| A | Approve: start the proposed offline investigation. |
| B | Request changes: describe what should change. |

[@marvinbuss approved](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7887627112)
the offline investigation on 2026-12-20 for design `1260d00`.
Hosted observation still requires separate authorization. Approval does
not change runtime trust, authorize dispatch, publication or merge, or
lift the #185 hold.

<details>
<summary>Archived decisions Q1–Q5 (answered; no reply needed)</summary>

## Analysis pass 1

**P241c** — [@marvinbuss answered Q4: A, Q5: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7887528598)
on 2026-12-20 for design `c70f374`. Neither answer authorizes
implementation, hosted activity, a trust change or lifting the #185 hold.

### Analysis scan

```json
{"revision":"c70f3740e51afc54a75f631bff7bf5ba64619b5a","pass":1,"finding_ids":["U1","C1"]}
```

## Settled

### Q4: Hosted identity proof — A

**Question:** How should the plan establish who acquired each lock without exposing identities in logs? (U1, HIGH)

Why it matters: The [current label queries](research.md#keep-incident-evidence-separate) omit actors, and diagnostic summaries cannot prove identity.

**Recommended:** Option A — Checks identity at the source without retaining raw history.

| Option | Description |
| --- | --- |
| A | Specify a separately authorized in-memory check in each actual reader using original event and actor IDs. Report only safe match results. |
| B | Require independently reviewed evidence from each actual reader before T008. Define the evidence checklist and keep T008 blocked if unavailable. |

Depends on: Q1. Covers: [FR-007](spec.md#functional-requirements),
[SC-002](spec.md#measurable-outcomes).
[U1, HIGH — T008](https://github.com/PerfectThymeTech/agentic-engineering/blob/c70f3740e51afc54a75f631bff7bf5ba64619b5a/specs/241-hosted-lock-history/tasks.md#L79-L84)
requires actor proof not available from the current query or reports and
lacks a defined evidence handoff. Update the hosted verification design,
contract and T008 to specify the proof and how to reject missing evidence.
Neither option changes routine reads, permissions or diagnostic limits.

### Q5: Offline reference validation — A

**Question:** Where should the replay verify that the reference covers the right revision and every expected start and boundary? (C1, HIGH)

Why it matters: A reference from the wrong head or with missing entries could make the offline comparison misleading.

**Recommended:** Option A — Keeps validation and comparison together in the task that restores green.

| Option | Description |
| --- | --- |
| A | Add explicit reference field checks and negative cases to T002 before comparing replies. |
| B | Add a dedicated reference validator task with negative cases as a prerequisite to T002. |

Depends on: Q3. Covers: [SC-001/002](spec.md#measurable-outcomes) and
[Reference fields](data-model.md#incident-evidence-model) (lines 5–10).
[C1, HIGH — T002](https://github.com/PerfectThymeTech/agentic-engineering/blob/c70f3740e51afc54a75f631bff7bf5ba64619b5a/specs/241-hosted-lock-history/tasks.md#L24-L31)
does not explicitly bind the comparison to `Reference.head`, `Reference.starts`
and `Reference.boundaries`. Only the failing test T001 cites these fields.
Either fix must link the implementing task to the model and reject incomplete
or wrong-head input. This applies only to offline comparison.

## Earlier decisions

The [two clarification rounds](https://github.com/PerfectThymeTech/agentic-engineering/blob/f070e8f260ed4d86fe3faadd9daa53515b23c9d4/specs/241-hosted-lock-history/questions.md)
remain binding. Q1 sets the recovery threshold, Q2 limits assessment entry
and Q3 governs the incident reference. None settles how to verify those
requirements in the plan and tasks.

**P241b** — [@marvinbuss answered Q3: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7850230380)
on 2026-12-18. [Recorded in the specification](spec.md#session-2026-12-18).
This decision concerns the incident reference only, not the separate hold on #185.

### Q3: Incident reference — A

**Question:** If the original replay record is unavailable, what may establish the expected 19 starts and seven boundaries for #185? (FR-007)

Why it matters: The hosted logs give counts, not the individual comparisons needed to check all five readers.

**Recommended:** Option A — Preserves exact comparisons without depending on retention of a particular replay file.

| Option | Description |
| --- | --- |
| A | Allow a maintainer-verified reconstruction from original events and replies with traceable evidence for every start and boundary. Block if any detail is uncertain. |
| B | Require the original replay record. Without it, leave recovery unverified. |

Depends on: Q1. Covers: [FR-007](spec.md#functional-requirements),
[SC-001/002](spec.md#measurable-outcomes) and [evidence availability](spec.md#assumptions).
This decides what may serve as the sanitized incident reference, not a
runtime evidence source. Neither choice replaces verification on the
five hosted readers, permits inference or authorizes resumption.

**P241a** — [@marvinbuss answered Q1: A, Q2: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7849885476)
on 2026-12-18. [Recorded in the specification](spec.md#session-2026-12-18).
Neither answer changes
trust, authorizes work or lifts the [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

### Q1: Incident recovery evidence — A

**Question:** What must all five hosted readers show before a maintainer considers resuming #185? (FR-007)

Why it matters: Some starts could still be missing even if every affected decision is correct.

**Recommended:** Option A — Detects residual omissions without changing routine checks.

| Option | Description |
| --- | --- |
| A | Match all seven boundaries and all 19 incident starts by event, actor and UTC time. |
| B | Match all seven boundaries under the current contract and disclose any other omissions. |

Depends on: none. Covers: [FR-002, FR-003, FR-007](spec.md#functional-requirements)
and [SC-001, SC-002](spec.md#measurable-outcomes).
Scope: Incident verification only, not routine checks. The replay involves
seven sensitive boundaries and 19 reported starts. Local agreement does not
prove hosted recovery. This choice determines whether a missing start that
affects no decision still prevents declaring recovery.

### Q2: Restoration feasibility — A

**Question:** What evidence should a maintainer require before considering a separate assessment of another source? (FR-004)

Why it matters: A hosted omission could remain reproducible without an explanation from the provider.

**Recommended:** Option A — Allows review of a demonstrated limitation without speculating about its cause or changing trust.

| Option | Description |
| --- | --- |
| A | Document a reproducible hosted omission and why no permitted correction restores the feed, even if the underlying cause is unknown. |
| B | Also require confirmation of the underlying cause. |

Depends on: none. Covers: [FR-001, FR-004–006](spec.md#functional-requirements).
Scope: Entry to a separate assessment only. Compare versions, visibility
and pagination first. The cause is unknown. This choice determines whether
the assessment must wait for a confirmed cause; all corroboration requirements
and separate approval still apply.

## Frozen presentation: P241c (answered)

```json
{
  "presentation": {"gate":"analyze","revision":"c70f3740e51afc54a75f631bff7bf5ba64619b5a","presentation_id":"P241c","ready_ids":["Q4","Q5"],"prior_ids":["P241a","P241b"]},
  "choices": [
    {"id":"Q4","decision":"Hosted identity proof","presented":{"gate":"analyze","revision":"c70f3740e51afc54a75f631bff7bf5ba64619b5a","presentation_id":"P241c","status":"ready"}},
    {"id":"Q5","decision":"Offline reference validation","presented":{"gate":"analyze","revision":"c70f3740e51afc54a75f631bff7bf5ba64619b5a","presentation_id":"P241c","status":"ready"}}
  ]
}
```

## Frozen presentation: P241b (answered)

The [round 2 specification](https://github.com/PerfectThymeTech/agentic-engineering/blob/c3f77136a934a782fa9934a2f8a6b52e7dc06696/specs/241-hosted-lock-history/spec.md)
incorporates both round 1 answers. Q3 was presented without prior evidence or findings.

```json
{
  "presentation": {"gate":"clarify","revision":"c3f77136a934a782fa9934a2f8a6b52e7dc06696","presentation_id":"P241b","ready_ids":["Q3"],"prior_ids":["P241a"]},
  "choices": [
    {"id":"Q3","decision":"Incident reference provenance","presented":{"gate":"clarify","revision":"c3f77136a934a782fa9934a2f8a6b52e7dc06696","presentation_id":"P241b","status":"ready"}}
  ]
}
```

## Frozen presentation: P241a (answered)

The [round 1 options](https://github.com/PerfectThymeTech/agentic-engineering/blob/5072ee2a5bf8d964e8ce1d5d7e031351a73523b8/specs/241-hosted-lock-history/questions.md)
were presented against specification `947a46c` with no prior evidence, findings or prerequisites.

```json
{
  "presentation": {"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","ready_ids":["Q1","Q2"],"prior_ids":[]},
  "choices": [
    {"id":"Q1","decision":"Incident recovery evidence","presented":{"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","status":"ready"}},
    {"id":"Q2","decision":"Restoration infeasibility threshold","presented":{"gate":"clarify","revision":"947a46cbec9d63a7df6bf7f4d4612095ab768503","presentation_id":"P241a","status":"ready"}}
  ]
}
```

</details>
