---
feature: 254-review-history-diagnostic
gate: clarify
round: 3
status: answered
presentation_id: P254c
---

# Clarify round 3 (answered)

**Presentation ID: `P254c`**

The agent paused because this decision needs a human. Answer it from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example: `@copilot P254c Q11: A`.
- **In a live agent session**, answer in chat with the same ID.

`Q11: yes` or `Q11: recommended` accepts the recommendation. A short answer
allows five words. Write `defer Q11: <reason>` to defer it.

Revision: spec at commit `190c9a0` ([spec.md](spec.md)). A fresh scan after
round 2 found one ready question; none is blocked. Q1–Q10 are settled
(below). Rounds 1 (`P254a`, spec `790766f`) and 2 (`P254b`, spec `ef78d1f`)
are recorded in the ledger history and under `## Clarifications` in the
spec.

## Answered in this round

Q11 was answered with Option A and is integrated in the spec. The full
question is kept below for reference; nothing is open.

### Group 1 of 1 (Q11)

## Q11: Proof of single use

**Question:** How should a run establish that its approval is used once and by it alone, given that a run listing can't prove no prior or concurrent use? ([FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes))

Why it matters: Q10 refuses an approval that an earlier run used, but it
finds those runs by listing them. A listing can lag, so an empty result
doesn't prove that no other run used the approval or is using it now. The
P254b reply requires a stop in that case, so without another proof every
run would stop before any read.

**Recommended:** Option A: GitHub assigns the run number, so concurrent
dispatches and reruns are told apart without a listing, a lock, a new
secret or a permission change. Q5 and Q10 stay as answered.

| Option | Description |
| --- | --- |
| A | The approval also names the diagnostic workflow file and the run number its run will get (the next number in that workflow's Actions list). The job proceeds only when its own workflow and `GITHUB_RUN_NUMBER` match the approval and `GITHUB_RUN_ATTEMPT` is 1. If another dispatch takes that number first, the maintainer's run stops and needs a new approval. Q10's listing check stays as an extra refusal, never as proof. |
| B | As Q10, plus a run-bound confirmation: after dispatch, the run reads no history and waits up to 5 minutes, checking at most once a minute, for a maintainer reply created after the run started that names its run ID and attempt 1. The wait and its checks count toward the Q6 run caps. |
| C | Treat single use as unprovable within these limits: refuse every attempt after the first, keep Q10's listing check, and stop every run before any history read. The hosted diagnostic can't produce outcomes until a later, separately approved feature adds a mechanism. |
| Short | Provide a different short answer (5 words) |

Depends on: none (Q5 and Q10 are settled). Covers:
[FR-008](spec.md#functional-requirements), [FR-010](spec.md#functional-requirements),
[FR-012](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).
Scope, premises and consequences: GitHub documents `GITHUB_RUN_NUMBER` as
"a unique number for each run of a particular workflow in a repository"
that "does not change if you re-run the workflow run", and
`GITHUB_RUN_ATTEMPT` as beginning at 1 and incrementing with each re-run
([variables reference](https://docs.github.com/en/actions/reference/workflows-and-actions/variables)).
`GITHUB_RUN_ID` is unique per repository. A and B rely on these documented
values, not on a listing, so delayed visibility can't hide prior use;
both refuse reruns. A keeps one approval comment written before dispatch.
B needs a second comment and waits inside the run. C is the fail-closed
reading of the P254b reply: safe, but the diagnostic never yields an
outcome. None adds a lock, a secret or a permission.

## Blocked

None.

## Settled

Q11 was answered (A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7913973897)
to presentation `P254c` at spec revision `190c9a0`. Q1–Q7 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153)
to presentation `P254a` at spec revision `790766f`. Q8–Q10 were answered
in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7910254088)
to presentation `P254b` at spec revision `ef78d1f`. All are integrated
under `## Clarifications` in [spec.md](spec.md).

- Q1 (#247 contract dependency): A. Clarify and plan continue; analyze and implementation approval wait until #247's revised contract is human-approved. Covers: [FR-014](spec.md#functional-requirements).
- Q2 (pre-check reader equivalence): A. Run the digest-checked, byte-for-byte extracted trusted script with a read-only client. Covers: [FR-002](spec.md#functional-requirements).
- Q3 (token scopes): A. `GITHUB_TOKEN` with read scopes only; matching effective access needs demonstrated equal read visibility. Covers: [FR-002](spec.md#functional-requirements).
- Q4 (private identity reference): short answer "Compare independently reviewed aggregate digests". The reference stays out of hosted runs; runs compare reviewed aggregate digests. Covers: [FR-004](spec.md#functional-requirements). Q8 and Q9 follow from it.
- Q5 (run approval): B. A dispatch input links the written approval, verified before any read. Covers: [FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements). Q10 follows from it.
- Q6 (caps): A. 20 pages per view; 60 requests and 3 minutes per stage; 200 requests and 10 minutes per run; 50% rate-limit reserve; 2-minute exit reserve. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q7 (outcome location and conclusion): A. Run log only; the conclusion reflects only whether the diagnostic ran safely. Covers: [FR-007](spec.md#functional-requirements).
- Q8 (digest granularity): A. Per view, reviewed start-sequence and boundary-set digests, start and boundary counts and a cut-off; events after the cut-off are drift. Only these, never the private source. Covers: [FR-004](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements).
- Q9 (digest location): A. A versioned default-branch file from its own independently reviewed PR, read only from the trusted checkout. Covers: [FR-004](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements).
- Q10 (approval acceptance): A. A maintainer's comment under the existing rule, naming repository, PR, head SHA and reference version; the approval ID is in the run name and each approval allows one run. The reply adds: prove single use under concurrent attempts, reruns and delayed run visibility, or stop before the diagnostic. Covers: [FR-008](spec.md#functional-requirements), [FR-010](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes). Q11 follows from it.
- Q11 (proof of single use): A. The approval also names the diagnostic workflow file and run number; the job proceeds only when its own workflow and `GITHUB_RUN_NUMBER` match and `GITHUB_RUN_ATTEMPT` is 1. The listing check is an extra refusal, never proof. Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).
