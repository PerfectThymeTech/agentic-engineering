---
feature: 253-recover-grouped-claims
gate: analyze
round: 4
status: answered
presentation_id: P9f935044
---

# Open questions: analyze round 4

**Presentation P9f935044** (design revision `82827ab`). Name your choices in
one reply, for example `P9f935044 Q15: A, Q16: A`. Omitted items stay
open. This is not implementation approval.

### Analysis scan

```json
{"revision": "82827abca7813302656bc44a3e34073411fb064f", "pass": 4, "finding_ids": ["C7", "I4"]}
```

Pass 4 confirmed the Q14 change in T004 and T005, but the gap reappeared
for direct callers (C7). Size: 9 tasks, 3 story phases, largest phase 2;
no limit exceeded.

## Ready

## Q15: Existing test companions beyond main()

**Question:** How should tasks cover existing tests that call `grouped_decision` directly or use the `claimed()` helper, which T005 will break? (C7, MEDIUM, reappeared after remediation of C6/Q14)

Why it matters: Q14 named only `main()` tests. Direct callers (test_triage_decisions.py:376-423, 549-594) and the `claimed()` helper also reach T005's selection check, so T005's check would fail.

**Recommended:** Option A: A general rule stops this class of gap recurring task by task.

| Option | Description |
| --- | --- |
| A | Add a shared rule: each task updates every test, helper and fixture it reaches; T005 names direct callers and claimed(). |
| B | Enumerate only T005's affected direct callers and the claimed() helper. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: C7 (MEDIUM) tasks.md:10, 51; tooling/tests/test_triage_decisions.py:376-423, 549-594.

## Q16: T006 refusal scope

**Question:** How should T006 scope coded refusals so inline rounds and existing history and permission errors behave as today? (I4, MEDIUM)

Why it matters: Inline-only publication also runs this validation. Existing tests expect `validate_group` to raise history and permission errors and `main()` to print the review-history message, and some expect grouped refusals to raise `ValueError`.

**Recommended:** Option A: It keeps inline behavior and existing error propagation unchanged.

| Option | Description |
| --- | --- |
| A | Grouped rounds only; keep raised errors; main() prints one grouped line keeping the history message; update affected main() tests. |
| B | Convert inside validate_group too and update the affected direct tests. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: I4 (MEDIUM) tasks.md:62; [contracts/grouped-status.md](contracts/grouped-status.md); tooling/tests/test_triage_decisions.py:394-432, 754-802, 1008-1046.
A is the smallest change; B rewrites more existing tests.

## Blocked

None.

### Frozen presentation P9f935044

```json
{
  "presentation": {"gate":"analyze","revision":"82827abca7813302656bc44a3e34073411fb064f","presentation_id":"P9f935044","ready_ids":["Q15","Q16"],"prior_ids":["P5250f46e","P5b00fdcb","P484a5108","Pffdd2b72","Pc96b2fc6"]}
}
```
## Settled

### Answers P9f935044

Live session structured reply by `marvinbuss` on 2026-12-21 to the form
titled "Analyze round 4 · presentation P9f935044 (design revision 82827ab)":
`q15=A, q16=A`. No risk was accepted. Reconciliation settled both with no
reply issues; Q15 kept its escalation (reappeared after Q14). Applied as a
shared "Existing tests" rule in tasks.md, in T005 (direct callers and
`claimed()`), in T006 (grouped-only scope, raised errors kept, `main()` line,
`main()` test updates) and as status contract notes.

### Frozen presentation Pc96b2fc6

```json
{
  "presentation": {"gate":"analyze","revision":"f51bb8e13270a40f3fa81ed9ca1cdfd4600fd39d","presentation_id":"Pc96b2fc6","ready_ids":["Q14"],"prior_ids":["P5250f46e","P5b00fdcb","P484a5108","Pffdd2b72"]}
}
```

The full presented question (Q14) is in this file at commit `5723101`.

### Answers Pc96b2fc6

Live session structured reply by `marvinbuss` on 2026-12-21 to the form
titled "Analyze round 3 · presentation Pc96b2fc6 (design revision f51bb8e)":
`q14=A`. No risk was accepted. Reconciliation settled Q14 with no reply
issues. Applied to tasks T004 and T005.

### Frozen presentation Pffdd2b72

```json
{
  "presentation": {"gate":"analyze","revision":"97761259480c1068d9cac91d5f43d50b083a8a60","presentation_id":"Pffdd2b72","ready_ids":["Q13"],"prior_ids":["P5250f46e","P5b00fdcb","P484a5108"]}
}
```

The full presented question (Q13) is in this file at commit `9b324aa`.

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




