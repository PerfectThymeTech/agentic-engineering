---
feature: 254-review-history-diagnostic
gate: clarify
round: 2
status: open
presentation_id: P254b
---

# Open questions: clarify round 2

**Presentation ID: `P254b`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254b Q8: A, Q9: yes, Q10: D`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all of Q8–Q10 in one reply. Omitted items stay open.
`Qn: yes` or `Qn: recommended` accepts that recommendation. A short answer
allows five words. Write `defer Qn: <reason>` to defer a low-impact
question.

Revision: spec at commit `ef78d1f` ([spec.md](spec.md)). A fresh scan after
round 1 found three ready questions; none is blocked. Q1–Q7 are settled
(below). Round 1 (`P254a`, spec `790766f`) is recorded in the ledger
history and under `## Clarifications` in the spec.

## Ready

### Group 1 of 1 (Q8–Q10)

## Q8: Aggregate digest granularity

**Question:** Which independently reviewed aggregate digests should each view be compared with, so the hosted run can still tell the FR-005 outcomes apart without seeing identities? ([FR-004](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements))

Why it matters: One digest per view can only say "match" or "mismatch",
which can't separate an incomplete REST timeline from a substituted event
or from new activity.

**Recommended:** Option A: Separate start and boundary digests, plus reviewed
counts and a cut-off, keep omission (fewer starts), substitution (equal
counts, digest mismatch) and drift (events after the cut-off) apart, while
the output stays one fixed outcome per stage.

| Option | Description |
| --- | --- |
| A | Per view, reviewed digests over canonical records up to a reviewed cut-off time: one for the ordered start sequence and one for the boundary set (thread, instruction, reply, start), plus the reviewed start and boundary counts (19 and 7 for #185). Events after the cut-off count as drift. |
| B | One reviewed digest per view over the whole canonical record up to the cut-off, plus the start and boundary counts. |
| C | One reviewed digest per field family (event IDs, actor IDs, action and label, UTC times, order, boundaries) per view, plus counts. |
| Short | Provide a different short answer (5 words) |

Depends on: none (Q4 is settled). Covers: [FR-004](spec.md#functional-requirements),
[FR-005](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
Scope, premises and consequences: the premise is Q4's answer: the private
reference never enters a hosted run, and outputs carry no digests or
identities (FR-007). The digests are SHA-256 over data the repository's API
already exposes. B can't tell omission from substitution when only one
digest differs. C reveals which field family differs, a wider match
surface for the same outcomes.

## Q9: Reviewed digest location

**Question:** Where should the reviewed aggregate digests live so a hosted run reads them only from a trusted source? ([FR-004](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements))

Why it matters: The digests are the comparison target. If a dispatcher or
a PR could change them, a run could "agree" with anything.

**Recommended:** Option A: A reviewed default-branch file is versioned,
independently reviewable and read only from the trusted checkout. Its
digests reveal nothing beyond what the public API and the outcome already
expose.

| Option | Description |
| --- | --- |
| A | A versioned file on the default branch, added through its own independently reviewed PR and bound to the repository, PR, incident and reference version. The job reads it only from its trusted checkout. |
| B | Dispatch inputs, which the job checks against the digests quoted in the linked written approval. |
| C | An encrypted Actions secret holding the digests and their binding; only the reference version is committed. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements),
[FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements).
Scope, premises and consequences: the private reference stays off GitHub
(Q4). B trusts values the dispatcher types, even if checked. C hides the
reviewed target from later reviewers and adds a secret to manage.

## Q10: Approval acceptance and single use

**Question:** Which written approvals should the diagnostic accept, and how should it keep each approval to one run? ([FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements))

Why it matters: Q5 settled that a dispatch input links the approval. Without
a defined approver set and a single-use rule, one approval could start
repeated runs.

**Recommended:** Option A: It reuses the maintainer rule that readiness and CI
recovery already apply, and a read-only check of earlier diagnostic runs
keeps each approval to one run without new infrastructure.

| Option | Description |
| --- | --- |
| A | Accept an issue or PR comment in this repository whose author is a maintainer under the existing rule (listed in `SDD_MAINTAINERS`, else `CODEOWNERS`, and holding admin, maintain or write access), naming the repository, PR, head SHA and reference version. The run name carries the approval's comment ID, and the job refuses if an earlier diagnostic run used it. |
| B | As A, but both approver and actor need admin or maintain access; write isn't enough. |
| C | As A, without the single-use check: one approval may start several runs at the same PR, head and reference version. |
| D | As A, and the approver must be a different person from the actor who starts the run. |
| Short | Provide a different short answer (5 words) |

Depends on: none (Q5 is settled). Covers: [FR-008](spec.md#functional-requirements),
[FR-012](spec.md#functional-requirements).
Scope, premises and consequences: the existing rule is in
`tooling/ci/readiness_github.py` (`read_holds`) and `tooling/ci/notify.py`
(`maintainers`). B narrows who may approve. C weakens "a separate written
approval for each hosted run". D adds separation of duties, so a sole
maintainer couldn't run it alone.

## Blocked

None.

## Settled

All answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153)
to presentation `P254a` at spec revision `790766f`; integrated under
`## Clarifications` in [spec.md](spec.md).

- Q1 (#247 contract dependency): A. Clarify and plan continue; analyze and implementation approval wait until #247's revised contract is human-approved. Covers: [FR-014](spec.md#functional-requirements).
- Q2 (pre-check reader equivalence): A. Run the digest-checked, byte-for-byte extracted trusted script with a read-only client. Covers: [FR-002](spec.md#functional-requirements).
- Q3 (token scopes): A. `GITHUB_TOKEN` with read scopes only; matching effective access needs demonstrated equal read visibility. Covers: [FR-002](spec.md#functional-requirements).
- Q4 (private identity reference): short answer "Compare independently reviewed aggregate digests". The reference stays out of hosted runs; runs compare reviewed aggregate digests. Covers: [FR-004](spec.md#functional-requirements). Q8 and Q9 follow from it.
- Q5 (run approval): B. A dispatch input links the written approval, verified before any read. Covers: [FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements). Q10 follows from it.
- Q6 (caps): A. 20 pages per view; 60 requests and 3 minutes per stage; 200 requests and 10 minutes per run; 50% rate-limit reserve; 2-minute exit reserve. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q7 (outcome location and conclusion): A. Run log only; the conclusion reflects only whether the diagnostic ran safely. Covers: [FR-007](spec.md#functional-requirements).
