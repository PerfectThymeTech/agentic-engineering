---
feature: 175-gate-spec-findings
gate: analyze
round: 1
status: open
---

# Open questions: analyze round 1

Both clarification rounds are recorded in the [specification](spec.md#clarifications).
Answer in one comment on [PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185),
for example `@copilot Q1: A, Q2: A, Q3: A, Q4: A`, or in a live session.
These decisions correct the design before another analysis pass. They do
not approve implementation.

## Q1: Proving the old green check no longer counts

**Question:** What should let a replacement review start on a previously green revision? (U1, HIGH)

Why it matters: The [scheduling contract](contracts/review.md#scheduling-and-refresh)
requires confirmation but T006–T008 do not specify how to distinguish a
rerun that GitHub accepted from one that actually replaced the required
result. An unrelated failing check can also make the PR look blocked.

**Recommended:** Option A: Wait for the required check itself to fail on the pending request. This avoids relying on how GitHub treats a queued rerun.

| Option | Description |
| --- | --- |
| A | In the contract and T006–T008, match the new attempt to the current required `SDD gates` check for the PR and each active queue target. Require a completed failure for this reservation and no competing success. Test stale and ambiguous results; stop and request a fresh event or queue rebuild if unprovable. |
| B | Also allow an in-progress replacement if T013 demonstrates that GitHub stops counting the old success for that exact check on both PR and queue targets, and the pending request prevents the replacement from passing. Otherwise use A. |
| Short | Another way to prove the transition (≤10 words). |

## Q2: Identity across reviews

**Question:** How should a repeat review identify an unresolved finding from an earlier review? (U2, HIGH)

Why it matters: [The model](data-model.md#transitions) requires explicit
source IDs, but [the v1 format](contracts/review.md#publication) only defines
local keys such as `F1`. T003 and T011 cannot tell a repeated item from
a new occurrence by key or text alone.

**Recommended:** Option A: Put the previous stable ID next to the new local key and verify the link before reusing any identity.

| Option | Description |
| --- | --- |
| A | Add an optional `prior_id` to the model and v1 finding. In T003, T004 and T011 verify one-to-one correspondence with a known open item on the same PR. Reject conflicts, closed or foreign IDs. Keep unreferenced open items; never transfer a dismissal. |
| B | Keep the finding format and add a separate verified local-key to previous-ID map to the review record and receipt. Apply the same checks and replay tests. |
| Short | Another explicit identity link (≤10 words). |

## Q3: Comparing proposed and published findings

**Question:** How should the completion job recover the exact proposal that passed validation? (U3, HIGH)

Why it matters: T004 and [publication steps 3–4](contracts/review.md#publication)
require comparison across two separate jobs. The validator's local file
does not follow it to `start_triage`. Reading only what GitHub published
could certify a partial review.

**Recommended:** Option A: Pass only a compact, immutable record of what the validator expected, without retaining raw agent output.

| Option | Description |
| --- | --- |
| A | Specify an attempt-specific manifest from the trusted pre-publication step with target, reservation, canonical digest, count and proposed mirror keys and digests. In T004 verify its origin and compare to read-back before issuing the receipt. Test missing, mismatched and replayed manifests. |
| B | In T004 prove the existing safe-output artifacts preserve the full validated proposal and its attempt, then independently validate and compare it in the completion job. Issue no receipt if the data or attempt cannot be verified. |
| Short | Another verifiable handoff without new permissions (≤10 words). |

## Q4: Linking tasks to the data model

**Question:** How should implementing tasks cite the exact fields that bind a review to its target and attempt? (C1, HIGH)

Why it matters: The [task list](tasks.md) omits explicit model references
for `Review target.repository ID`, `Review target.PR number`,
`Review attempt.target`, `Publication.attempt`, `Publication.finding list`
and `Finding.source review and local key`. T003 cites `Publication.GitHub review ID`
where the [model](data-model.md) groups the ID and URL. These checks must
be traceable when implementing the reader, not just in later tests.

**Recommended:** Option A: Keep the model and put the missing references where each field is first validated.

| Option | Description |
| --- | --- |
| A | Complete the exact `data-model.md` field citations in T002–T003, T005–T007 and T009–T011, including grouped fields, target identity, evaluation outputs and disposition links. Preserve task IDs and order. |
| B | First split grouped model entries into individual fields, then cite each field from the corresponding implementation task. |
| Short | Another explicit field-to-task mapping (≤10 words). |
