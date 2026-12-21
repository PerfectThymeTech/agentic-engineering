---
feature: 252-authorize-bounded-repairs
gate: clarify
round: 2
status: answered
presentation_id: Pea6a5d4d
revision: 040fbc14ae5fbb70a3adc7e7e949c7b7bec152fc
---

# Open questions: clarify round 2

**Presentation ID: `Pea6a5d4d`** · specification revision `040fbc1`

The review of #265 found gaps that need a trust source or a behavior choice. Answer in one pull
request comment or a live reply, naming the presentation ID and any ready IDs, for example
`@copilot Pea6a5d4d Q11: A, Q12: A`. `Q13: yes` accepts the recommendation. Short answers allow
five words. Omitted items stay open. This list grants no implementation approval: plan, tasks,
analysis and a separate approval follow.

The four withheld security threads (E5005987299, E5005987335, E5006420606, E5006420646) and the
CodeQL disposition are not part of this list; they stay with the maintainer.

## Ready

## Q11: Trusted repair tooling

**Question:** Where should the repair verifier and its policy code run from, so a repair can't change its own checks? (FR-009)

Why it matters: If the verifier runs from the PR checkout, an authorized edit to it would decide whether that same edit is valid.

**Recommended:** Option A: It reuses the existing SDD gates pattern of running default-branch scripts and fails closed; C is the rejected status quo.

| Option | Description |
| --- | --- |
| A | A snapshot of the default branch's tooling; stop if it lacks the repair helper (inert until merged) |
| B | The PR's merge base with the default branch |
| C | The PR checkout, with a self-check before publishing |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-009](spec.md#functional-requirements); [E5005760549](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5005760549), [E5007012435](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5007012435).
Scope, premises and consequences: Every repair step that writes or publishes. With A, nothing can use the repair path until this feature is merged.

## Q12: Proof of implementation approval

**Question:** What proves the original implementation approval before a repair may proceed? (FR-004)

Why it matters: The ledger records an approval transition, but reviewers found nothing that proves a person actually approved.

**Recommended:** Option A: It uses the existing comment trust rule; B can't prove a human decision, and C differs from A only in that it offers no confirmation route.

| Option | Description |
| --- | --- |
| A | An unedited PR comment by a person with write access answering the approval question; live-chat approvals must be confirmed on the PR first |
| B | The ledger approval commit and `approved_by` field (current behavior) |
| C | Disable the repair path for features without a verifiable approval comment |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements); [E5005760559](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5005760559), [E5005771147](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5005771147).
Scope, premises and consequences: Changes a human step: maintainers who approved in a live session confirm on the PR before any repair.

## Q13: Durable record of the single send

**Question:** How should the writer durably record a publication attempt so no later session or workspace can reuse the grant? (FR-006)

Why it matters: A local marker is lost with the workspace, so a fresh session could send the same repair twice.

**Recommended:** Option A: It survives the workspace without moving the branch and uses the same posting capability the repair question already needs.

| Option | Description |
| --- | --- |
| A | Post a PR comment as the writer just before the send; if that comment can't be posted, stop |
| B | Commit a ledger record before sending (moves the authorized head, so the grant is void) |
| C | Keep the local marker only (current behavior) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-006](spec.md#functional-requirements); [E5005760599](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5005760599), [E5007012262](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5007012262), [E5005771624](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5005771624).
Scope, premises and consequences: Every send; any earlier record for a decision means it was used. A also bounds resume after an interrupted edit.

## Q14: Defect-bound changes and evidence

**Question:** How should edits and evidence be bound to the defects a maintainer selected? (FR-005)

Why it matters: Today a grant for one defect allows edits to every path in the question and trusts self-reported test results.

**Recommended:** Option A: It fails closed for shared files and takes proof from hosted CI, which the writer can't alter.

| Option | Description |
| --- | --- |
| A | Each defect lists its own paths and failing hosted check; a shared path needs every defect using it selected; only the hosted check on the published head proves a fix |
| B | Per-defect paths, but a shared path is allowed when any defect using it is selected |
| C | Question-wide paths with self-reported results (current behavior) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements); [E5005760515](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5005760515), [E5007012348](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5007012348).
Scope, premises and consequences: Question format, delta check and verification. With A, a shared file can force a combined decision.

## Q15: What counts as an explicit reply

**Question:** Which maintainer comments count as an explicit repair or decline instruction? (FR-003)

Why it matters: Instructions hidden in HTML attributes and link references were accepted, and each parser fix found another hiding place.

**Recommended:** Option A: It removes the whole class of hidden-instruction bypasses; a maintainer can still explain in a separate comment.

| Option | Description |
| --- | --- |
| A | Only a comment whose entire trimmed body is exactly one instruction line |
| B | One visible instruction line among prose, excluding quotes, code, HTML and references (current approach, extended) |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-003](spec.md#functional-requirements); [E5006778069](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5006778069), [E5006778137](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5006778137).
Scope, premises and consequences: Reply grammar in the question text, the decision reader, the status block and the process docs.

## Q16: Which open decisions block a repair

**Question:** Which open decisions should block an otherwise authorized repair? (FR-004)

Why it matters: Blocking on any open decision hides the repair path; ignoring them risks bypassing a decision about the same outcome.

**Recommended:** Option A: questions.md always governs scope, approval or limits; review threads block only when they touch the repair, and uncertainty fails closed.

| Option | Description |
| --- | --- |
| A | Every open questions.md decision, plus escalated review threads on a permitted path or naming a selected defect; others stay visible in Blockers; uncertain counts as blocking |
| B | Any open decision or escalated thread blocks (current behavior) |
| C | Only open questions.md decisions block |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements); [E5006099680](https://github.com/PerfectThymeTech/agentic-engineering/pull/265#discussion_r5006099680).
Scope, premises and consequences: Preflight, convergence step routing and the Blockers row.

## Answers

Direct live reply from @marvinbuss on 2026-12-22 in the implementing session:
`Pea6a5d4d Q11: A, Q12: A, Q13: A, Q14: A, Q15: A, Q16: A`. Applied in
[spec.md](spec.md#session-2026-12-22). The coordinator's earlier relay of the
same choice is context, not the source. No implementation approval.

## Settled

- Q10 (implementation approval of `23a2690`): superseded by this design revision; the original
  answer stays in `questions.md` at `86eae2c` and in the ledger history.
- Q4-Q9: A, @marvinbuss, live replies recorded in [research](research.md#analysis-decisions);
  they inform the re-plan but are rechecked by the next analysis.

### Frozen clarification round 1

Q1-Q3: A, @marvinbuss, [live reply](spec.md#session-2026-12-21) to
`P7ea67936` on specification `641af4af934de4276d8068f94a84a2f430640171`.
The original options are in `questions.md` at
`1e3c3fdd076b9c2241b096d6a258c606e7e582b2`. Still applies.
