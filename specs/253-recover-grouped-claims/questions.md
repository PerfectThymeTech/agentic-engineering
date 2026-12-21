---
feature: 253-recover-grouped-claims
gate: analyze
round: 2
status: answered
presentation_id: Pffdd2b72
---

# Open questions: analyze round 2

**Presentation Pffdd2b72** (design revision `9776125`). Reply with
`Pffdd2b72 Q13: A` (or `yes`, another option, or `accept Q13: <reason>`).
This is not implementation approval.

### Analysis scan

```json
{"revision": "97761259480c1068d9cac91d5f43d50b083a8a60", "pass": 2, "finding_ids": ["C5"]}
```

Pass 2 confirmed the pass-1 fixes (C1–C4, I1–I3, U1); none reappeared.
Size: 9 tasks, 3 story phases, largest phase 2; no limit exceeded.

## Ready

## Q13: Selection-stage reporting

**Question:** How should selection-stage refusals be reported, given that the contract lists them for every stage but no task reports them in the sweep? (C5, MEDIUM)

Why it matters: When the sweep refuses a person's grouped response before claiming it, they see only the index notice, with no reason code.

**Recommended:** Option A: SC-002 expects each refusal to show its distinct reason.

| Option | Description |
| --- | --- |
| A | In T006, add the selection-stage line to the sweep row when an authorized response is refused; keep existing history and permission rows. |
| B | Limit selection, history and authority codes to preparation and publication in the contract. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C5 (MEDIUM) [contracts/grouped-status.md](contracts/grouped-status.md):18-20, 23, 34; tasks.md:62.
A adds one sweep line per refused response; B keeps today's notice without a code.

## Blocked

None.

### Frozen presentation Pffdd2b72

```json
{
  "presentation": {"gate":"analyze","revision":"97761259480c1068d9cac91d5f43d50b083a8a60","presentation_id":"Pffdd2b72","ready_ids":["Q13"],"prior_ids":["P5250f46e","P5b00fdcb","P484a5108"]}
}
```
## Settled

### Answers Pffdd2b72

Live session structured reply by `marvinbuss` on 2026-12-21 to the form
titled "Analyze round 2 · presentation Pffdd2b72 (design revision 9776125)":
`q13=A`. No risk was accepted. Reconciliation settled Q13 with no reply
issues. Applied to the status contract (stage notes; `history_incomplete`
and `authority_unavailable` limited to preparation and publication) and
task T006.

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

The full presented questions (Q5–Q12, options, findings and locations)
are in this file at commit `33cf0ae`.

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


