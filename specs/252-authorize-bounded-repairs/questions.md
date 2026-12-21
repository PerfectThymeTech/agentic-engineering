---
feature: 252-authorize-bounded-repairs
gate: analyze
round: 4
status: answered
presentation_id: P7833cd77
revision: c11e912879318cd4e7c525fb6004b468c9fa7d9e
---

# Open questions: analyze round 4

**Presentation ID: `P7833cd77`** · design revision `c11e912` · analysis pass 4

Answer in one reply naming the presentation ID and any ready IDs, for example
`P7833cd77 Q17: A, Q18: A, Q19: A`. `Qn: yes` accepts the recommendation; `accept Qn: <reason>`
accepts a MEDIUM or LOW finding as a known risk. Short answers allow ten words. This list
grants no implementation approval.

### Analysis scan

```json
{"revision": "c11e912879318cd4e7c525fb6004b468c9fa7d9e", "pass": 4, "finding_ids": ["U1", "U2", "D1"]}
```

## Ready

## Q17: Approval receipt forms

**Question:** How should we define which PR comment proves the original implementation approval? (U1, MEDIUM)

Why it matters: Without exact forms and revision binding, preflight can't tell a real approval from an unrelated comment, or can wrongly stop on a valid one.

**Recommended:** Option A: It matches the reply forms the status block and process docs already publish, and binds the receipt to the approved revision by chronology.

| Option | Description |
| --- | --- |
| A | Accept only `@copilot approve` or `@copilot <ID> Qn: A` for the approval question, posted after that prompt for the approved revision reached the PR and before the ledger approval commit |
| B | Accept any write-access comment after the prompt that contains the word approve |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: U1 (MEDIUM, spec.md:222; contracts/repair.md (Prove authority)).
Scope, premises and consequences: The approval receipt doesn't name the accepted reply forms or how a comment binds to the reviewed design revision. Remediation edits spec.md FR-004, contracts/repair.md and data-model.md.

## Q18: Change digest definition

**Question:** How should we define the change digest in the publication record? (U2, MEDIUM)

Why it matters: Reconciliation after an uncertain send can only prove the landed commit is the authorized change if both sides compute the digest the same way.

**Recommended:** Option A: It is reproducible from both the request and the remote commit without trusting the response; B depends on server-side commit details.

| Option | Description |
| --- | --- |
| A | SHA-256 over the sorted list of path and Git blob ID (or deletion) for every file in the send, recomputed from the remote commit's diff against the starting head |
| B | The commit tree ID the send is expected to produce |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: U2 (MEDIUM, spec.md:259; data-model.md:14).
Scope, premises and consequences: The publication record's change digest is undefined, yet reconciliation compares it with the remote delta. Remediation edits spec.md FR-006, contracts/repair.md (Publish once) and data-model.md.

## Q19: T019 dependency

**Question:** How should we resolve the missing T016 prerequisite for T019? (D1, LOW)

Why it matters: A reordered session could build the Blockers row before the classification it displays exists.

**Recommended:** Option A: It records the real ordering without moving work between tasks.

| Option | Description |
| --- | --- |
| A | Change the dependency note to say T019 follows T015 and T016 |
| B | Move the Blockers classification into T019 |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: D1 (LOW, tasks.md (Dependencies and implementation strategy)).
Scope, premises and consequences: T019 uses T016's hold classification, but the dependency note names only T015. Remediation edits tasks.md dependency note.

## Answers

Direct live reply from @marvinbuss on 2026-12-22 in the implementing session to
`P7833cd77`: Q17: A, Q18: A, Q19: A. Applied in [spec.md](spec.md#session-2026-12-22),
[contract](contracts/repair.md), [data model](data-model.md) and [tasks](tasks.md). No
implementation approval.

## Settled

- Q11-Q16: A, @marvinbuss, direct live reply to `Pea6a5d4d` on specification
  `040fbc1`, applied in [spec.md](spec.md#session-2026-12-22). The answered round is in
  `questions.md` at `7df0a9f`.
- Q10 (implementation approval of `23a2690`): superseded by revision 2.

### Frozen clarification round 1

Q1-Q3: A, @marvinbuss, [live reply](spec.md#session-2026-12-21) to
`P7ea67936` on specification `641af4af934de4276d8068f94a84a2f430640171`.
The original options are in `questions.md` at
`1e3c3fdd076b9c2241b096d6a258c606e7e582b2`. Still applies.
