---
feature: 253-recover-grouped-claims
gate: analyze
round: 1
status: answered
presentation_id: P484a5108
---

# Open questions: analyze round 1

**Presentation P484a5108** (design revision `11b8d0b`). Name your choices
in one reply, for example `P484a5108 Q5: A, Q6: A, Q7: yes`. Omitted
items stay open. `yes` accepts the named recommendation. `accept Qn: <reason>`
accepts a MEDIUM or LOW finding as a known risk. HIGH findings must be fixed.
This list is not implementation approval.

### Analysis scan

```json
{"revision": "11b8d0b55ac6962ca1190d1931dfe962ab10cd79", "pass": 1, "finding_ids": ["C1", "C2", "C3", "C4", "I1", "I2", "I3", "U1"]}
```

## Ready

## Q5: Run evidence field citations

**Question:** How should we make the run-listing fields traceable to the implementing task? (C1, HIGH)

Why it matters: The PR filter and `created_at >= claimed_at` rule decide which runs count; no task cites them.

**Recommended:** Option A: Named fields are checkable, and Q7 needs the conclusion.

| Option | Description |
| --- | --- |
| A | Split the composite RunEvidence row into status, conclusion, run_attempt and created_at fields; cite them in T007. |
| B | Keep the composite row and cite it as one field in T007. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C1 (HIGH) [data-model.md:38](data-model.md#runevidence), tasks.md:73.

## Q6: Recovery outcome citation

**Question:** How should we fix the uncited recovery outcome values and their wait or waiting mismatch? (C2, HIGH)

Why it matters: Implementers could follow the data model's `wait` or the contracts' `waiting`, and no task cites the enumeration.

**Recommended:** Option A: The contracts already agree on `waiting`.

| Option | Description |
| --- | --- |
| A | Use waiting in the data model RecoveryOutcome and cite RecoveryOutcome in T008. |
| B | Use wait in both contracts and cite RecoveryOutcome in T008. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C2 (HIGH) [data-model.md:56](data-model.md#recoveryoutcome), [contracts/recovery-rules.md](contracts/recovery-rules.md):12-18, tasks.md:75.

## Q7: Terminal failure requirement

**Question:** How should recovery treat a grouped run that ended successfully without starting publication? (I1, MEDIUM)

Why it matters: FR-005 and #253 require a confirmed terminal failure, but recovery rule 10 accepts any completed grouped run.

**Recommended:** Option A: It matches FR-005 and the issue without a spec change.

| Option | Description |
| --- | --- |
| A | Require a failed, cancelled, timed-out or startup-failure conclusion in row 10; otherwise run_unverifiable. |
| B | Amend FR-005 to allow any terminal run that never started publication. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: I1 (MEDIUM) [spec.md:153](spec.md#functional-requirements), [contracts/recovery-rules.md](contracts/recovery-rules.md):12-21.
A sends a rare benign case to the manual reset; B reopens clarify, plan and tasks.

## Q8: Selection with unreadable lock history

**Question:** How should selection handle unreadable or ambiguous lock history, which T005 does not mention? (C3, MEDIUM)

Why it matters: The lock-sequence contract applies `lock_incomplete` at every stage, but T005 plans only `lock_disagrees` and `lock_held`.

**Recommended:** Option A: Consistent with the recovery contract and still visible.

| Option | Description |
| --- | --- |
| A | In T005, also leave the index untouched and print the status line on lock_incomplete. |
| B | Treat it as routine history incomplete: block the PR row and fail the sweep job. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C3 (MEDIUM) tasks.md:51, [contracts/lock-sequence.md](contracts/lock-sequence.md):13-19.

## Q9: One-entry control

**Question:** How should we cover SC-001's one-entry control, which no task includes? (C4, MEDIUM)

Why it matters: SC-001 requires intact one- and 30-entry controls; tasks and quickstart cover 30 only.

**Recommended:** Option A: SC-001 names both sizes explicitly.

| Option | Description |
| --- | --- |
| A | Add one- and 30-entry controls to T004 and quickstart scenario 1. |
| B | Rely on the existing two-entry tests. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C4 (MEDIUM) [spec.md:185](spec.md#measurable-outcomes), tasks.md:49, [quickstart.md](quickstart.md):26.

## Q10: Completed round across attempts

**Question:** How should recovery rule 4 judge a successful publication across attempts? (I2, LOW)

Why it matters: Row 4 checks the latest attempt while row 5 checks every attempt.

**Recommended:** Option A: One rule for all attempts avoids a gap.

| Option | Description |
| --- | --- |
| A | Row 4: succeeded in some attempt and never ran without success. |
| B | Keep latest attempt and document that reruns cannot publish grouped work. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: I2 (LOW) [contracts/recovery-rules.md](contracts/recovery-rules.md):12.

## Q11: Waiting next actor

**Question:** Who should the status name as next actor when only the three-hour window remains? (I3, LOW)

Why it matters: `waiting` always names triage, but after the run ends only the sweep's recheck remains.

**Recommended:** Option A: It tells maintainers exactly who acts next.

| Option | Description |
| --- | --- |
| A | Triage while a run is unfinished or the lock held; sweep, with the recheck time, otherwise. |
| B | Name the sweep for every waiting status. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: I3 (LOW) [contracts/grouped-status.md](contracts/grouped-status.md):35.

## Q12: Ownership rationale

**Question:** How should we document why one held acquisition since the claim proves the original round owns the lock? (U1, LOW)

Why it matters: FR-002 requires ownership by the original round, and no artifact explains how the design establishes it.

**Recommended:** Option A: Makes the ownership argument reviewable.

| Option | Description |
| --- | --- |
| A | Add to research R2: per-PR triage concurrency serializes rounds, so the held acquisition is the running round's. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: U1 (LOW) [spec.md:134](spec.md#functional-requirements), [research.md](research.md):51.

## Blocked

None.

## Settled

### Answers P484a5108

Live session structured reply by `marvinbuss` on 2026-12-21 to the form
titled "Analyze round 1 · presentation P484a5108 (design revision 11b8d0b)":
`q5=A, q6=A, q7=A, q8=A, q9=A, q10=A, q11=A, q12=A`. No option C was chosen,
so no risk was accepted. Reconciliation settled all eight with no reply
issues, and every scan finding (C1–C4, I1–I3, U1) had one disposition.
The fixes were applied to data-model.md, the contracts, research.md,
quickstart.md, plan.md and tasks T004, T005, T007 and T008; pass 2
verifies them.

Clarify Q1–Q4 were answered in rounds 1 and 2; see the records below.

### Frozen presentation P484a5108

```json
{
  "presentation": {"gate":"analyze","revision":"11b8d0b55ac6962ca1190d1931dfe962ab10cd79","presentation_id":"P484a5108","ready_ids":["Q5","Q6","Q7","Q8","Q9","Q10","Q11","Q12"],"prior_ids":["P5250f46e","P5b00fdcb"]}
}
```

The questions above, with their options, findings and locations, are the
frozen record for this presentation.
### Answers P5b00fdcb

Live session structured reply by `marvinbuss` on 2026-12-21 to the form
titled "Clarify round 2 · presentation P5b00fdcb (spec revision edc7b60)":
`q3=A, q4=A`. It matches the frozen presentation below (ready Q3 and Q4).
Reconciliation settled both with no reply issues.

- Q3: A. Yes; the fresh index shows the current findings. Covers FR-005, User Story 3.
- Q4: A. Delete the decision index; the next sweep posts a fresh one. Covers FR-004, FR-006, FR-007.

Q1 and Q2 were answered in round 1 and verified unchanged at revision
`edc7b60`. Both are integrated into the spec.
### Answers P5250f46e

Live session reply by `marvinbuss` on 2026-12-21 at 09:53 CET, verbatim:
`P5250f46e Q1: A, Q2: A`. It matches the frozen presentation below
(revision `f38b8dc`, ready Q1 and Q2). Reconciliation settled both with no
reply issues.

- Q1: A. The next eligible routine or targeted sweep. Covers FR-005, FR-006, SC-003.
- Q2: A. One line: stage, reason, next actor and action. Covers FR-003, FR-004, SC-002.

[Issue #253](https://github.com/PerfectThymeTech/agentic-engineering/issues/253)
describes the bug, not a human answer.

### Frozen presentation P5250f46e

```json
{
  "presentation": {"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","ready_ids":["Q1","Q2"],"prior_ids":[]},
  "Q1": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"ready"}},
  "Q2": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"ready"}}
}
```

### Frozen presentation P5b00fdcb

```json
{
  "presentation": {"gate":"clarify","revision":"edc7b60825547cf09bab94a812067b19ea7ba262","presentation_id":"P5b00fdcb","ready_ids":["Q3","Q4"],"prior_ids":["P5250f46e"]},
  "Q1": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"settled"}},
  "Q2": {"presented":{"gate":"clarify","revision":"f38b8dc4d3e5f25c25def7bb35de22a3dd25baff","presentation_id":"P5250f46e","status":"settled"}},
  "Q3": {"presented":{"gate":"clarify","revision":"edc7b60825547cf09bab94a812067b19ea7ba262","presentation_id":"P5b00fdcb","status":"ready"}},
  "Q4": {"presented":{"gate":"clarify","revision":"edc7b60825547cf09bab94a812067b19ea7ba262","presentation_id":"P5b00fdcb","status":"ready"}}
}
```

