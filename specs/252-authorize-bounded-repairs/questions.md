---
feature: 252-authorize-bounded-repairs
gate: analyze
round: 2
status: answered
presentation_id: Pc2755219
revision: 79ba530dbe74c5b9b0e2c5ec8578ff978276787e
---

# Repair design review for #252 · Pc2755219

Answered by @marvinbuss in the [live session](research.md#round-2):
`Pc2755219 Q6: A, Q7: A, Q8: A, Q9: A`. All four fixes are applied in
`tasks.md`; a fresh analysis pass verifies them. No risk was accepted.
This is not implementation approval.

### Analysis scan

```json
{"revision":"79ba530dbe74c5b9b0e2c5ec8578ff978276787e","pass":2,"finding_ids":["C1","G1","U2","I2"]}
```

## Frozen analysis round 2

## Q6: Hostile pull request content

**Question:** How should the tasks test invalid and hostile input where repair code reads or renders pull request content? (C1, CRITICAL)

Why it matters: The constitution requires these tests; otherwise a forged question or crafted text could mislead a maintainer or inject mentions and links into the status.

**Recommended:** Option A - Keeps each test with the code it protects, as the task rules require.

| Option | Description |
| --- | --- |
| A | Add hostile-input checks to T004 (forged or impersonated questions, crafted evidence, run and job names) and T009 (rendered repair fields cannot add mentions, links, HTML, commands or table cells). |
| B | Add one task after T009 that tests hostile input across T004-T009. |
| Short | Give another fix in ten words or fewer. |

Scope: T004 and T009. Premise: T005 and T006 already test hostile replies and ownership; the status block escapes question text today.
Consequence: Decides where hostile-input tests live and what they must reject.
Depends on: none. Covers: [FR-001, FR-002 and FR-008](spec.md#functional-requirements).

C1 (CRITICAL, constitution VI), [T004 and T009](tasks.md#phase-3-user-story-1---decide-what-may-be-repaired-p1):
T004 reads PR comments and run evidence and T009 renders repair records
into the PR body, but neither plans invalid or hostile input tests.

## Q7: Record the change for adopters

**Question:** How should the task list record this change for repositories created from the template? (G1, MEDIUM)

Why it matters: Recent harness features (#103, #165, #170, #199) add a changelog entry, and the versioning policy treats a new or changed human step as a major change.

**Recommended:** Option A - Gives the maintainer an accurate entry for choosing the release bump.

| Option | Description |
| --- | --- |
| A | Extend T011 to add a `CHANGELOG.md` Unreleased entry that names the new maintainer repair decision as a changed human step under `docs/versioning.md`. |
| B | Extend T011 to add a plain `CHANGELOG.md` Unreleased entry and leave the classification to release time. |
| C | Accept as a known risk (MEDIUM). |
| Short | Give another fix in ten words or fewer. |

Scope: T011. Premise: A maintainer still decides the version when tagging a release.
Consequence: Decides whether the entry states the release impact.
Depends on: none. Covers: [FR-008](spec.md#functional-requirements).

G1 (MEDIUM, coverage), [T011](tasks.md#phase-6-integration-and-validation):
no task updates `CHANGELOG.md`, although [the policy](../../docs/versioning.md)
lists a new or changed human gate as a major change.

## Q8: Files T008 changes

**Question:** Which files should T008 change to enforce the repair-to-verification boundary? (U2, MEDIUM)

Why it matters: "The existing ledger checks" names no file, and a change to Spec Kit sources must ship its generated copies in the same commit.

**Recommended:** Option A - The plan keeps convergence gap matching unchanged, so its tests only confirm that.

| Option | Description |
| --- | --- |
| A | Name `tooling/speckit/extensions/agentic/scripts/python/gates.py` with its generated copies, and state that `convergence.py` stays unchanged while its tests pin the behavior. |
| B | Name both `gates.py` and `convergence.py` as change targets, each with generated copies. |
| C | Accept as a known risk (MEDIUM). |
| Short | Give another fix in ten words or fewer. |

Scope: T008. Premise: Plan item 1 preserves convergence.py gap matching.
Consequence: Decides T008's change set and required generated files.
Depends on: none. Covers: [FR-007](spec.md#functional-requirements).

U2 (MEDIUM, underspecification), [T008](tasks.md#phase-5-user-story-3---distinguish-repair-from-completion-p1):
the task names `sdd_gates.py` and "the existing ledger checks" but its
`test_convergence.py` tests may need Spec Kit source changes it doesn't name.

## Q9: Tasks without an expected failure

**Question:** How should the task list describe tasks that have no expected failure? (I2, LOW)

Why it matters: Forcing T001 to fail to match the header would push a failing commit.

**Recommended:** Option A - Keeps the header true for every task.

| Option | Description |
| --- | --- |
| A | Reword the `tasks.md` header: T002-T010 write failing regressions first; T001 adds passing characterization tests; T011 documents and validates. |
| B | Keep the header and state in T001 that its assertions pass on the current code. |
| C | Accept as a known risk (LOW). |
| Short | Give another fix in ten words or fewer. |

Scope: tasks.md header, T001 and T011. Premise: T001's refusals already hold on the baseline.
Consequence: Decides how each task's expected first result is stated.
Depends on: none. Covers: [SC-001](spec.md#measurable-outcomes).

I2 (LOW, inconsistency), [tasks.md header](tasks.md#tasks-authorize-bounded-ci-repairs):
the header requires every task to observe an expected failure, but T001's
assertions pass on today's code and T011 only documents and validates.

## Blocked

None.

## Settled

- Q6: A (C1), Q7: A (G1), Q8: A (U2) and Q9: A (I2), @marvinbuss,
  [live reply](research.md#round-2) on
  `79ba530dbe74c5b9b0e2c5ec8578ff978276787e`; applied to [the tasks](tasks.md).
- Q4: A (U1) and Q5: A (I1), @marvinbuss, [live reply](research.md#analysis-decisions)
  on `9de69a25cf1982c653600fbcf8fa5acb12cd1762`; applied in
  `03d6681eaf469ed99d7d4386b0b1dddedf3cfac5` and `79ba530dbe74c5b9b0e2c5ec8578ff978276787e`.
  This pass found both resolved. The answered round is in `questions.md`
  at `79ba530`.

### Frozen clarification round 1

Q1-Q3: A, @marvinbuss, [live reply](spec.md#session-2026-12-21) to
`P7ea67936` on specification `641af4af934de4276d8068f94a84a2f430640171`.
The original options are in `questions.md` at
`1e3c3fdd076b9c2241b096d6a258c606e7e582b2`. Still applies.

<details>
<summary>Analysis coverage and frozen presentation</summary>

| Requirement | Tasks |
| --- | --- |
| FR-001 | T001, T004, T010 |
| FR-002 | T002, T004, T009, T010 |
| FR-003 | T005, T010 |
| FR-004 | T003, T006, T010 |
| FR-005 | T007, T010 |
| FR-006 | T005, T006, T007, T010 |
| FR-007 | T002, T003, T008, T010 |
| FR-008 | T009, T010, T011 |
| SC-001 | T001, T004, T009, T011 |
| SC-002 | T005, T007, T010, T011 |
| SC-003 | T003, T005-T007, T010, T011 |
| SC-004 | T002, T008, T010, T011 |

All 12 requirements and outcomes mapped. All 12 [logical fields](data-model.md#contract-fields)
are cited, without conflicting constraints. No unmapped tasks or duplicate
requirements. 11 tasks, 3 story phases, largest 2 tasks; no size limit exceeded.

```json
{"gate":"analyze","revision":"79ba530dbe74c5b9b0e2c5ec8578ff978276787e","presentation_id":"Pc2755219","ready_ids":["Q6","Q7","Q8","Q9"],"prior_ids":["P7ea67936","Pcf96016d"]}
```

The four ready sections above are the frozen options and recommendations.
Each uses its heading as the decision label, the shared feature, gate,
revision and presentation ID, status `ready`, and no prior evidence or
prerequisites. Each finding uses the stated location at the scan revision.

</details>
