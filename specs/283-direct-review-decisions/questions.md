---
feature: 283-direct-review-decisions
gate: converge
round: 3
status: answered
presentation_id: P283c
revision: 2769ca2b9b7b05390977b9f0807d7328f4aa7f3b
---

# Converge pass 3: grouped follow-through (answered)

**P283c**: [@marvinbuss answered Q13: B](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8006715757) on 2026-12-23. T014
carries it out in converge pass 4. The answer decides Q13 only: it isn't
a new implementation approval, and it doesn't lift the #185 hold.

**P283c**: one question from converge pass 3. T013 carried out the other
maintainer decisions in
[comment 8005985722](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8005985722).
The approved design at `2769ca2` is unchanged.

## Q13: Unfinished targets of a partially completed grouped response

**Question:** How should verified unfinished targets of a partially
completed grouped response
([r5037318065](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#discussion_r5037318065),
E5035250832 and E5037242579) reach the agent?

Why it matters: the decision asks to carry only the unfinished targets
with the original author, reason and audit, through the existing claim,
reset and revalidation checks. Those checks can't do that as they stand.
The sweep never replays a claimed response. A reset rotates the index, so
the original response is no longer selectable. Publication
(`check_outputs`) requires one audit reply for every target the response
names, completed ones included. Each option below changes claim policy
differently.

| Option | Description |
| --- | --- |
| A | Let grouped preparation re-select the claimed response after a verified reset for its unfinished targets only (`follow` with that grouped decision), with the original author, reason and audit. Completed targets get no reply. Selection, publication and the claim checks change to accept it |
| B | Keep claim policy. An unfinished grouped target stays pending and is never shown to the agent without the `grouped` payload. The gates summary links it and asks for a fresh grouped or inline decision |
| C | Something else (describe it) |

**Recommended:** B. It adds no new authority, replays nothing and
reuses the existing selection checks. A needs new claim-policy rules
and tests in selection, recovery and publication.

**Answer:** [B](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8006715757). Keep claim policy, leave unfinished targets
pending without replay, and link them for a fresh grouped or inline
decision. Never expose actionable grouped work without verified grouped
metadata.

Answer with one pull request comment that starts with `@copilot`, for
example `@copilot P283c Q13: B`. An answer decides this question only. It
doesn't decide a review thread, authorize a live diagnostic, a dispatch or
a triage run on #185, or lift the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

---


## Implementation approval (answered)

The [maintainer decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8000299247)
for E5034843431 and E5035250857 changed the approved design at `cc7dbe3`,
so the Q11 approval no longer covers it. In the design at `2769ca2`, a
valid, current `apply` decision linked by a trusted reply without a
verified fix stays *needs follow-through* with the same decision
(US1 scenario 4). It is not handled, not a new human decision and not
repeat delivery. Edited, superseded, ambiguous and newly escalated
decisions, the `instructions` rule, the publication checks and the
FR-007 fix are unchanged. The
[contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/2769ca2b9b7b05390977b9f0807d7328f4aa7f3b/specs/283-direct-review-decisions/contracts/decision-rule.md) (step 9 and repeat delivery),
[data model](https://github.com/PerfectThymeTech/agentic-engineering/blob/2769ca2b9b7b05390977b9f0807d7328f4aa7f3b/specs/283-direct-review-decisions/data-model.md) (Finding state and transitions),
[research R4](https://github.com/PerfectThymeTech/agentic-engineering/blob/2769ca2b9b7b05390977b9f0807d7328f4aa7f3b/specs/283-direct-review-decisions/research.md) and
[T002](https://github.com/PerfectThymeTech/agentic-engineering/blob/2769ca2b9b7b05390977b9f0807d7328f4aa7f3b/specs/283-direct-review-decisions/tasks.md) were reconciled. T002 is reopened.
The [spec](https://github.com/PerfectThymeTech/agentic-engineering/blob/2769ca2b9b7b05390977b9f0807d7328f4aa7f3b/specs/283-direct-review-decisions/spec.md) and [plan](https://github.com/PerfectThymeTech/agentic-engineering/blob/2769ca2b9b7b05390977b9f0807d7328f4aa7f3b/specs/283-direct-review-decisions/plan.md) are unchanged.

Analyze pass 3 on that design found no unresolved findings.

### Q12: Implementation approval

**Question:** Do you approve the spec, plan, and tasks at `2769ca2` for implementation?

Why it matters: implementation resumes once you approve. It redoes
T002 (unproven `apply` stays `follow` with its decision, plus the
matrix and `validate_live_decisions` cases and the `docs/process.md`
wording), then the consolidated workflow guard batch and the
entry-point replay handoff.

| Option | Description |
| --- | --- |
| A | Approve: resume implementation |
| B | Request changes (describe them) |

**Answer:** A — [approved by @marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8003670879) on 2026-12-23 for the
design at `2769ca2`.

Answer with a separate pull request comment, for example
`@copilot approve`, or `@copilot request changes: <what to change>`.
Approval doesn't decide any review thread, authorize a live diagnostic,
a lock or a triage run on #185, or lift the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

---

## Implementation approval at `cc7dbe3` (superseded)

Analyze pass 2 on the design at `cc7dbe3` found no unresolved findings,
after the P283b answers were applied. Review the
[spec](https://github.com/PerfectThymeTech/agentic-engineering/blob/cc7dbe3599639207b1ced27901802d1e3dade208/specs/283-direct-review-decisions/spec.md), [plan](https://github.com/PerfectThymeTech/agentic-engineering/blob/cc7dbe3599639207b1ced27901802d1e3dade208/specs/283-direct-review-decisions/plan.md) and
[tasks](https://github.com/PerfectThymeTech/agentic-engineering/blob/cc7dbe3599639207b1ced27901802d1e3dade208/specs/283-direct-review-decisions/tasks.md) at that revision.

### Q11: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: implementation starts automatically once you approve.
It replaces the #215/#241 round-start rule with the direct-link rule
(P283a Q4) and keeps unlinked legacy findings blocking (P283a Q2).

| Option | Description |
| --- | --- |
| A | Approve: start implementation |
| B | Request changes (describe them) |

**Answer:** A — [approved by @marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7992625712) on 2026-12-23 for the
design at `cc7dbe3`.

Answer with a separate pull request comment, for example
`@copilot approve`, or `@copilot request changes: <what to change>`.
Approval doesn't authorize a live diagnostic, a lock or a triage run
on #185, or lift the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

---

### Analyze pass 1 (answered)

**P283b**: [@marvinbuss answered Q6: A, Q7: A, Q8: A, Q9: A, Q10: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421)
on 2026-12-23. Q7 and Q9 are recorded in the
[specification](spec.md#session-2026-12-23) (FR-004, FR-011), Q6 in the
[data model](data-model.md), Q10 in [research R8](research.md), and
Q6, Q8 and Q10 in [tasks](tasks.md). None of them approves
implementation, authorizes a live run or lifts the #185 hold.

**P283b**: five questions from analyze pass 1 on the
[spec, plan and tasks at `07a27f6`](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/tasks.md).
Seven findings (three HIGH, four MEDIUM) are grouped into five choices.
The clarify round P283a is answered and kept below as history.

The agent paused because these findings need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI or the Copilot app)
with **one pull request comment** that starts with `@copilot` and names the
presentation ID, for example:

```text
@copilot P283b Q6: A, Q7: A, Q8: A, Q9: A, Q10: A
```

Answer any or all of them. Items you leave out stay open. `Q7: yes` or
`Q7: recommended` accepts the recommendation. A short answer can be up to
ten words. HIGH findings can't be accepted as a risk. To accept a MEDIUM
finding as a known risk, write `accept Q9: <reason>`.

None of these answers approves implementation, authorizes a live
diagnostic, a lock or a triage run on #185, or lifts the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Implementation approval is asked separately after a clean pass.

### Scan

```json
{"revision": "07a27f6c5d55aea72ba742349304cfac29aca941", "pass": 1, "finding_ids": ["C1", "I1", "G2", "G1", "G3", "U1", "A1"]}
```

| ID | Severity | Location | Summary | Choice |
| --- | --- | --- | --- | --- |
| [C1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/tasks.md#L47-L75) | HIGH | tasks.md:47-75; data-model.md:6-90 | Constrained fields lack exact Entity.field citations; Finding state has no named fields | Q6 |
| [I1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/research.md#L132-L141) | HIGH | research.md:132-141; spec.md:270-276 | R5 changes the reject-in-resolved-thread dispatch rule that FR-011 preserves | Q7 |
| [G2](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/spec.md#L306-L307) | HIGH | spec.md:258-264,306-307; tasks.md:91-150 | SC-003 and FR-009 have no task asserting a visible stop, zero writes and no stranded lock per reader | Q8 |
| [G1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/spec.md#L296-L305) | MEDIUM | spec.md:296-305; tasks.md:119-185 | SC-001 and SC-002 aren't run through the pre-check and snapshot entry points | Q8 |
| [G3](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/spec.md#L308-L310) | MEDIUM | spec.md:308-310; tasks.md:192-208 | SC-004 answer-once-clears-only-that-finding isn't tested | Q8 |
| [U1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/research.md#L143-L160) | MEDIUM | research.md:143-160; spec.md:218-229 | Outcome evidence for triage instructions is planned but not in FR-004 | Q9 |
| [A1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/plan.md) | MEDIUM | plan.md (Source Code); .github/workflows/sdd-review-triage.md:366-367 | Imported review-triager agent instructions aren't planned for the FR-003 link line | Q10 |

### Ready

### Q6: Constrained-field citations

**Question:** How should tasks cite the constrained data-model fields? (C1, HIGH)

Why it matters: several constrained fields in
[`data-model.md`](data-model.md) have no exact `Entity.field` citation in
the task that implements them: `Finding occurrence.pr` (T001's wrong-PR
check), `Finding occurrence.thread` and `.root`, `Decision.url` (T002), and
`Read result.head`, `.threads` and `.timeline` (T003, T007). T002 cites
`Finding state.state`, `.reason` and `.payload`, but the Finding state
table has State, Payload and Meaning columns, not named fields, so those
citations don't resolve. An implementer could miss a constraint such as
the PR binding.

**Recommended:** Option A: Every constrained field then has one resolving citation.

| Option | Description |
| --- | --- |
| A | Name Finding state fields (state, reason, decision, receipt) in data-model.md and cite every constrained field exactly in its implementing task |
| B | Cite only Finding occurrence, Decision and Read result fields; drop Finding state citations |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [C1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/tasks.md#L47-L75),
[functional requirements](spec.md#functional-requirements).

- **Consequence:** A edits data-model.md and tasks.md wording only; no behavior change.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421).

### Q7: Reject in a resolved thread

**Question:** Should a `triage: reject` in a resolved thread still need a linked triage reply? (I1, HIGH)

Why it matters: today a reject in a resolved thread counts as carried out
by the resolution ([`triage_sweep.py` lines 495 and 513](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/tooling/ci/triage_sweep.py#L495-L513), from #109).
FR-004 handles a decision only through a linked trusted reply, so that
finding would become *needs follow-through* and dispatch triage once.
FR-011 keeps the sweep's dispatch rules except those that depended on
round starts, so the two requirements conflict ([R5](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/research.md#L132-L141)).
Note that P283a Q4 already rules that a marker or thread resolution alone is never consent.

**Recommended:** Option A: One rule with no resolution-as-evidence exception; the cost is one short reply.

| Option | Description |
| --- | --- |
| A | Yes. Follow FR-004; triage posts a linked Not applied reply. Amend FR-011 to name this exception |
| B | No. Keep today's exception; amend FR-004 so a resolved thread handles a reject |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [I1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/research.md#L132-L141),
[FR-004 and FR-011](spec.md#functional-requirements).

- **Consequence:** A adds one triage round per such thread; B keeps resolution as outcome evidence for reject only.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421).

### Q8: Test coverage gaps

**Question:** How should the tasks cover SC-001, SC-002 entry points, SC-003 and SC-004? (G2 HIGH, G1 MEDIUM, G3 MEDIUM)

Why it matters:

- **G2 (HIGH):** no task asserts [SC-003](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/spec.md#L306-L307) and FR-009:
  for each reader, an incomplete or unverifiable read stops visibly with
  zero writes or dispatches and leaves no lock behind.
- **G1 (MEDIUM):** T003's agreement test runs only the Python readers.
  The [SC-001 and SC-002](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/spec.md#L296-L305) matrix doesn't go through
  the pre-check (T005), the locked snapshot (T006) or grouped selection
  (T007).
- **G3 (MEDIUM):** [SC-004](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/spec.md#L308-L310)'s "answering once clears
  only that finding" isn't tested in T008.

**Recommended:** Option A: Tests stay with the change they prove, as tasks require.

| Option | Description |
| --- | --- |
| A | Extend T003, T005, T006 and T007 with the matrix, incomplete-read and lock-event cases per entry point, and T008 with the answer-once case |
| B | Add T011 after T008 that runs every case through all five entry points |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [G2, G1, G3](spec.md#measurable-outcomes).

- **Consequence:** A rewords five tasks and reopens nothing else; B adds a separate task after T008.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421).

### Q9: Instructions outcome evidence

**Question:** What outcome evidence handles a `triage: <instructions>` decision? (U1, MEDIUM)

Why it matters: FR-004 lists outcome evidence for a fix, a rejection, an
existing fix and an answer, but not for free-form instructions. The plan
proposes one in [R6](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/research.md#L143-L160), but the spec doesn't state
it, so readers could disagree on whether an acknowledgment is enough.

**Recommended:** Option A: An acknowledgment isn't proof of a change.

| Option | Description |
| --- | --- |
| A | Apply's evidence (Applied in with Evidence line) or a reasoned Not applied; add to FR-004 |
| B | Any linked acknowledgment counts, as today; add to FR-004 |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [U1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/research.md#L143-L160),
[FR-004](spec.md#functional-requirements).

- **Consequence:** A can need a code change's evidence; B keeps acknowledgments but adds no proof.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421).

### Q10: Imported triager instructions

**Question:** How should the imported review-triager instructions learn the FR-003 link line? (A1, MEDIUM)

Why it matters: the triage workflow imports
`.github/agents/review-triager.agent.md`
([`sdd-review-triage.md` lines 366–367](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/.github/workflows/sdd-review-triage.md#L366-L367)).
Its reply-format rules may not mention the FR-003 link line, and the
[plan](plan.md) doesn't list it. The implementing agent can't read or edit
`.github/agents/`. A reply without the link line is rejected at
publication, so the risk is a wasted round, not a wrong outcome.

**Recommended:** Option A: Fails closed without editing a file the agent can't access.

| Option | Description |
| --- | --- |
| A | The workflow prompt supplies decision_line verbatim (T006); publication rejects others (T004) |
| B | A maintainer also updates review-triager.agent.md in this PR (new task) |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [A1](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/plan.md),
[FR-003](spec.md#functional-requirements).

- **Consequence:** A leaves the agent file unchanged and fails closed; B needs a maintainer edit in this PR.

**Answer:** [A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990748421).

### Blocked

None.

### Settled

- Q6–Q10 (P283b, analyze pass 1): settled by the reply above; see each
  **Answer** line.
- Q1–Q5 (P283a, clarify round 1): [@marvinbuss answered Q1: C, Q2: A, Q3: C, Q4: A, Q5: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-7990072788)
  on 2026-12-23. All five are integrated in the
  [specification](spec.md#session-2026-12-23). The full record, with
  options and answer links, is in the
  [answered clarify round](https://github.com/PerfectThymeTech/agentic-engineering/blob/07a27f6c5d55aea72ba742349304cfac29aca941/specs/283-direct-review-decisions/questions.md).

### Frozen presentation: P283b

```json
{
 "presentation": {
  "gate": "analyze",
  "revision": "07a27f6c5d55aea72ba742349304cfac29aca941",
  "presentation_id": "P283b",
  "ready_ids": [
   "Q6",
   "Q7",
   "Q8",
   "Q9",
   "Q10"
  ],
  "prior_ids": [
   "P283a"
  ]
 },
 "choices": [
  {
   "id": "Q6",
   "decision": "Constrained-field citations",
   "presented": {
    "gate": "analyze",
    "revision": "07a27f6c5d55aea72ba742349304cfac29aca941",
    "presentation_id": "P283b",
    "status": "settled"
   }
  },
  {
   "id": "Q7",
   "decision": "Reject in a resolved thread",
   "presented": {
    "gate": "analyze",
    "revision": "07a27f6c5d55aea72ba742349304cfac29aca941",
    "presentation_id": "P283b",
    "status": "settled"
   }
  },
  {
   "id": "Q8",
   "decision": "Test coverage gaps",
   "presented": {
    "gate": "analyze",
    "revision": "07a27f6c5d55aea72ba742349304cfac29aca941",
    "presentation_id": "P283b",
    "status": "settled"
   }
  },
  {
   "id": "Q9",
   "decision": "Instructions outcome evidence",
   "presented": {
    "gate": "analyze",
    "revision": "07a27f6c5d55aea72ba742349304cfac29aca941",
    "presentation_id": "P283b",
    "status": "settled"
   }
  },
  {
   "id": "Q10",
   "decision": "Imported triager instructions",
   "presented": {
    "gate": "analyze",
    "revision": "07a27f6c5d55aea72ba742349304cfac29aca941",
    "presentation_id": "P283b",
    "status": "settled"
   }
  }
 ]
}
```

### Frozen presentation: P283a

```json
{
 "presentation": {
  "gate": "clarify",
  "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
  "presentation_id": "P283a",
  "ready_ids": [
   "Q1",
   "Q2",
   "Q3",
   "Q4",
   "Q5"
  ],
  "prior_ids": []
 },
 "choices": [
  {
   "id": "Q1",
   "decision": "Grouped claim lock checks",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q2",
   "decision": "Legacy direct-link evidence",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q3",
   "decision": "Decision edited after its outcome",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q4",
   "decision": "Replacement trust rule",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  },
  {
   "id": "Q5",
   "decision": "One implementation of the rule",
   "presented": {
    "gate": "clarify",
    "revision": "83a8503f186044e0bfb9b3c9c9d7ca8977dc8781",
    "presentation_id": "P283a",
    "status": "settled"
   }
  }
 ]
}
```
