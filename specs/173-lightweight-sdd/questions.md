---
feature: 173-lightweight-sdd
gate: converge
round: 7
status: answered
revision: 5f9b43c2c09bc219522b0746f2773c84a402054a
---

# Open questions: converge round 7

The [maintainer's limited repair exception](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7989759373)
at `5f9b43c` covered seven findings. Two are confirmed defects, but each
fix needs a decision the approved design doesn't make. The agent didn't
choose either answer. Code is unchanged in this batch.

Answer both in one pull request comment, for example
`@copilot Q11: A, Q12: A`. Omitted questions stay open.

## Q11: Binding status of a cited manual or contract (E5009727995, E5009728101)

**Question:** How should validation establish that a `manual` or `contract`
citation is binding before it can select the lightweight track?

Why it matters: [data-model.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/5f9b43c2c09bc219522b0746f2773c84a402054a/specs/173-lightweight-sdd/data-model.md#L14-L16)
requires checking "approval or binding status". `_source_verified` checks
approval only for `spec` citations. Reproduced at `5f9b43c`: an arbitrary
committed `notes.md` cited as `kind: "manual"` with the self-asserted
authority `Binding (self-asserted)` classifies as `lightweight`. The
approved regression `test_binding_versioned_manual_and_contract` expects
`lightweight` for self-asserted manuals and contracts, and Q1 B lists them
as valid sources. Any fix changes approved behavior and its tests.

| Option | Description |
| --- | --- |
| A | Conservative: `manual`/`contract` citations still count as requirement links but always select at least `standard` until a binding record is designed. Changes FR-001's acceptance and the approved test. |
| B | Define a verifiable binding record (for example, an approved ledger or a named human approval for the cited document and revision). This is a design change: reopen clarify and every later gate. |
| C | Keep the current behavior: reviewers verify binding authority, as the validator docstring says. Record it as an accepted risk. |

**Recommended:** A. It fails safe under FR-001 ("Without such proof, retain
the full path") and FR-004 until B is designed separately.

**Answer:** [@marvinbuss selected Q11: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7990002721) at `579cfc78`:
require at least standard for manual or contract evidence without
independent binding proof. Integrated into FR-001; design gates reopened.

## Q12: Persisting the human visual decision (E5009728137)

**Question:** Where should the human visual decision record whether a
diagram (and its index entry) is required?

Why it matters: for interaction work, `_classify` puts `diagram` in neither
`required` nor `omitted` (reproduced at `5f9b43c`), and no scope field or
parsed artifact records the human's choice. A decision that calls for a
diagram can therefore pass `check --through plan` and completion without it
(FR-003, FR-007). The agent must not supply this decision.

| Option | Description |
| --- | --- |
| A | Add a `diagram` choice (`required`/`not required`) to the clarified visual decision in `spec.md`, parsed by the validator. Missing or unknown keeps `diagram` and its index entry required. Design change: reopen clarify and every later gate. |
| B | Interaction work always requires a diagram and index entry. Changes FR-003's "never a blanket diagram" rule; reopen clarify and every later gate. |
| C | Keep the current behavior: reviewers verify the diagram against the visual decision. Record it as an accepted risk. |

**Recommended:** A. It keeps the human's choice and fails closed when it is
missing.

**Answer:** [@marvinbuss selected Q12: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7990002721) at `579cfc78`:
record the human diagram choice in the spec; missing or unknown requires
the diagram and its index entry. The agent does not choose it. Integrated
into FR-003; design gates reopened.

## Not reproduced (no change)

- **E5009728059:** `MergeQueueEntry.headCommit` is the entry's merge group
  commit, not the pull request head. It is empty while the entry is still
  `QUEUED`, before the group exists. The PR head is checked separately
  against `pullRequest.headRefOid`.
- **E5025624126:** `gh api -F` expands `{owner}` and `{repo}` in field
  values. With gh 2.106.0 and an `origin` remote, `GH_DEBUG=api` showed the
  variables `{"name":"agentic-engineering","owner":"PerfectThymeTech"}`.
  The job runs inside the `actions/checkout` working tree.
- **E5025624186:** a staged `reproduction` passes `check` immediately after
  `gates.py log`, before any commit. After the task commit, a staged
  `regression` pairs with it (`test_staged_revision_remains_verifiable_after_each_task_commit`
  passes). An uncommitted reproduction followed by a fix can't be checked,
  because the failing snapshot no longer exists. That is the intended
  fail-closed result for one commit per task.

## Blocked

- **E4975923745:** the fresh final reassessment and full convergence pass
  wait on Q11 and Q12. Either code fix, or a gate reset, changes the final
  inputs.

---

# Previous round: implementation approval · round 6 (analyze)


# Implementation approval · round 6

The [current design](https://github.com/PerfectThymeTech/agentic-engineering/tree/5e796b44ce86a985fb3c509a699a57b3141cedc1/specs/173-lightweight-sdd)
is unchanged from [Q9](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7842350203)
apart from the completed T012–T014 checkboxes. The new chronological
check found that `84627f7` changed the spec after clarification closed.
The earlier reset at `1d400c6` cannot cover that edit. The [full reset](https://github.com/PerfectThymeTech/agentic-engineering/commit/92f0dd83c3439cdb1f5ea16aae0a91a19a5bdc23)
and subsequent checks restore the required order. The earlier approval
cannot substitute for a decision after that reset.

### Analysis scan

```json
{"revision":"5e796b44ce86a985fb3c509a699a57b3141cedc1","pass":6,"finding_ids":[]}
```

## Q10: Implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: Approval authorizes local implementation of the five
remaining tasks, T016–T019 then T015, under the phase limits. It does
not authorize resolving review threads without
verification, changing permissions, rollout or merge. All 16 checklist
items are complete.

| Option | Description |
| --- | --- |
| A | Approve the revised design for local implementation. |
| B | Request changes (describe them) |

**Answer:** [@marvinbuss selected Q10: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7845817260)
for the design above, published at `ec66efd2844f53c0a2c989ccfe83083ba04bafea`.
