---
feature: 241-hosted-lock-history
gate: analyze
round: 4
status: answered
presentation_id: P241e
---

# Revised design: approval

**P241e** — analysis of [design 31673cd](https://github.com/PerfectThymeTech/agentic-engineering/tree/31673cd992f5e6c8ae1178c7ce40874cca9cbe90/specs/241-hosted-lock-history)
after the [P241d answers](#clarify-round-3-two-level-hosted-verification-answered).

### Analysis scan

```json
{"revision":"31673cd992f5e6c8ae1178c7ce40874cca9cbe90","pass":4,"finding_ids":[]}
```

## Q12: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: `@copilot approve` resumes the offline implementation
stage for [design 31673cd](https://github.com/PerfectThymeTech/agentic-engineering/tree/31673cd992f5e6c8ae1178c7ce40874cca9cbe90/specs/241-hosted-lock-history).
T001–T007 stay done. Only the reworded [T008](tasks.md#phase-6-cross-cutting-verification)
remains: it records all five hosted stages as unverified in ledger
history, naming #254 / #257 for gates, sweep and pre-check and #258 for
the locked snapshot and publication. Convergence follows. The checklist
is complete (16/16). Approval runs nothing hosted, takes no lock, starts
no triage, changes no trust and does not lift the #185 hold. Earlier
approvals (Q6, Q8) covered previous designs only.

| Option | Description |
| --- | --- |
| A | Approve: finish the offline work and record the five stages as unverified with their owners. |
| B | Request changes: describe what should change. |

**Answer:** [@marvinbuss approved](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7910275447)
the revised offline design `31673cd` on 2026-12-21 (A). This approves
T008's offline record and convergence only: no hosted run, lock, triage,
trust change or release of the #185 hold.

## Clarify round 3: Two-level hosted verification (answered)

**P241d** — two questions on [specification `6409b86`](https://github.com/PerfectThymeTech/agentic-engineering/blob/6409b86f8dd859ac9c066a3ee18620869c4ff737/specs/241-hosted-lock-history/spec.md).
[@marvinbuss’s decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7907034597),
[applied on request](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7909473781),
is recorded as settled in the [specification](spec.md#session-2026-12-21):
read-only diagnostics for gates, sweep and pre-check (workflow owned by
[#254](https://github.com/PerfectThymeTech/agentic-engineering/issues/254))
and controlled integration verification for the locked snapshot and
publication. It replaces the [Q4](#q4-hosted-identity-proof--a) mechanism
for those stages. Q1, Q7 and the [Q9 stop](#q9-hosted-identity-proof) stand.
All gates after clarification are reopened; the earlier Q8 approval
covered only design `5fdc968`. No answer here authorizes a hosted run, a
write to #185, a trust change or lifting any hold.

**P241d** — [@marvinbuss answered Q10: A, Q11: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7909888648)
on 2026-12-21. Both answers are integrated in the
[specification](spec.md#session-2026-12-21). Neither authorizes a hosted
run, a lock, a trust change or lifting any hold.

### Q10: Controlled integration procedure — A

**Question:** Where should the controlled integration procedure for the locked snapshot and publication be written and independently reviewed? (FR-007)

Why it matters: It decides whether this pull request can finish with the
offline work while the locked stages stay unverified, or must first carry
and pass review of a full procedure.

**Recommended:** Option A — Mirrors #254 for diagnostics and keeps
offline delivery separate from hosted verification, as requested.

| Option | Description |
| --- | --- |
| A | This feature states only the acceptance criteria. A separate maintainer-launched work item writes the procedure and has it reviewed independently. T008 records all five stages as unverified and names their owners. |
| B | This feature's contract carries the full procedure, independently reviewed on this pull request before approval. Execution still needs separate authorization. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none. Covers: [FR-007](spec.md#functional-requirements),
[SC-002](spec.md#measurable-outcomes) and
[T008](tasks.md#phase-6-cross-cutting-verification).
Scope: Design and review ownership of the second level only; no execution.
Premises: #254 owns only the diagnostic workflow, and the decision requires
a separate, independently reviewed procedure for the locked stages.
Consequences: with A, merging this pull request closes #241 while recovery
stays unverified and traceable to #254 and the new work item; with B, this
pull request stays in draft until that review passes. Neither choice
unblocks #185.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7909888648).
This feature keeps the offline work and acceptance criteria.
[#258](https://github.com/PerfectThymeTech/agentic-engineering/issues/258)
owns the controlled integration procedure for the locked snapshot and
publication; #254 / [#257](https://github.com/PerfectThymeTech/agentic-engineering/pull/257)
own the diagnostics for gates, sweep and pre-check.

### Q11: Locked-stage proof scope — A

**Question:** Must the locked snapshot and publication prove the #185 incident starts while holding a real lock on #185 itself? (FR-007, SC-002)

Why it matters: [Q1](#q1-incident-recovery-evidence--a) requires every
stage to match the 19 #185 starts by event, actor and UTC time, but taking
a lock on #185 starts a triage round that the
[Q3 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
currently forbids.

**Recommended:** Option A — Preserves Q1 and the rule that another
stage's or pull request's result is not proof.

| Option | Description |
| --- | --- |
| A | Yes. Only a real lock on #185, taken by trusted triage under separate written authorization naming that run, can verify these stages. Until then both remain unverified. |
| B | No. A real lock on a controlled non-incident pull request verifies these stages, and the #185 identities rest on the diagnostics. This relaxes Q1 for two stages. |
| Short | Provide a different short answer (<=5 words). |

You can reply with the option letter (e.g., "A"), accept the recommendation by saying "yes" or "recommended", or provide your own short answer.

Depends on: none (Q1 is settled). Covers:
[FR-007](spec.md#functional-requirements) and
[SC-002](spec.md#measurable-outcomes).
Scope: Acceptance criteria for the two locked stages of the #185 incident only.
Premises: an unlocked replica is not equivalent, and three diagnostic
matches are not five verified readers.
Consequences: with A, #185 cannot be cleared without a separately
authorized triage run on it; with B, Q1 changes for two stages and no
stage observes the #185 identities under a lock.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7909888648).
Only a real lock on #185, taken by trusted triage under separate future
written authorization naming that run, may qualify. Until then the locked
snapshot and publication remain unverified.

### Frozen presentation: P241d (answered)

```json
{
  "presentation": {"gate":"clarify","revision":"6409b86f8dd859ac9c066a3ee18620869c4ff737","presentation_id":"P241d","ready_ids":["Q10","Q11"],"prior_ids":["P241a","P241b","P241c"]},
  "choices": [
    {"id":"Q10","decision":"Controlled integration procedure ownership","presented":{"gate":"clarify","revision":"6409b86f8dd859ac9c066a3ee18620869c4ff737","presentation_id":"P241d","status":"ready"}},
    {"id":"Q11","decision":"Locked-stage proof scope","presented":{"gate":"clarify","revision":"6409b86f8dd859ac9c066a3ee18620869c4ff737","presentation_id":"P241d","status":"ready"}}
  ]
}
```

## T008: Hosted verification (answered)

[Previous record](https://github.com/PerfectThymeTech/agentic-engineering/blob/789f0471ecb67cc2ad8a600345379cd8d8cd923d/specs/241-hosted-lock-history/questions.md)
— implement round 2. Q9 remains a stop, not a pass.

### Q9: Hosted identity proof

**Question:** Where are the separate read-only authorization and fresh, sanitized results from all five hosted readers for #185, or should T008 remain stopped?

[Q7](#q7-verified-incident-reference--stop) and [Q8](#q8-implementation-approval)
cover offline work only. Neither green CI nor `@copilot continue` authorizes
a hosted read. [T008](tasks.md#phase-6-cross-cutting-verification) requires
each reader (gates, sweep, pre-check, locked snapshot and publication) to
verify both original views independently against the same incident reference:
19/19 ordered starts and 7/7 boundaries per view. Counts alone do not prove
[identity or coverage](contracts/incident-reference.md#hosted-identity-proof).

**Answer:** [@marvinbuss chose stop](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7906706153)
on 2026-12-21. T008 remains unchecked. No hosted verification was authorized
or performed, so recovery remains unverified. The #185 gate stays blocked,
the local patch unpublished and review rechecks on hold.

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
