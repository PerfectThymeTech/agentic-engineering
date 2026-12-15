# Recovery data model

## Constrained fields

| Field | Rule |
| --- | --- |
| `Policy.enabled` | Both switches `on`; unrelated to continuation. Otherwise disabled. |
| `Policy.retries` | Integer 0 or 1, default 1. Zero prohibits automated retry and repair. |
| `Policy.repairs` | Integer 0 through 3, default 3. Zero permits retry only. |
| `Policy.path` | Unique literal project workflow file directly in `.github/workflows`, `.yml` or `.yaml`, no framework workflows. |
| `Policy.target` | Exactly `head` or `merge`. |
| `Policy.required` | Nonempty exact required job to contributor to build/test step lists; no ambiguous, duplicate, empty or pattern names. |
| `Snapshot.owner` | Ready, open, same repository `copilot/*` PR and attributable agent; no competing owner or pending human decision. |
| `Snapshot.gates` | One approved SDD feature, all design gates complete, nonempty all-done tasks, implemented and converged, no open questions. |
| `Evidence.identity` | Current PR event, workflow, provider, required check, suite, run and job IDs match. |
| `Evidence.revision` | Exact current head; for merge, also proven original tested merge with current parents. |
| `Evidence.attempt` | Positive current attempt; a retry requires proof the mapped job was rerun. |
| `Evidence.failure` | Same configured failed job and step, assigned runner, no conflicting cause in both attempts before repair. |
| `Incident.key` | Repository, PR, workflow ID and tested revision, independent of rerun number and summary duplication. |
| `State.binding` | Verified version, repository, PR, comment ID, signature and independent edit count. |
| `State.retries` | At most four automatic reservations per PR, one per incident key. |
| `State.repairs` | At most the configured PR lifetime limit; no automatic resets. |
| `State.reviews` | At most one request per missing reviewer per repaired head, after fresh passing CI. |
| `State.deadline` | 20 minutes without a start or evidence, two hours from start without completion; stop at or beyond the limit. |
| `State.alerts` | One per distinct stop; never drop earlier keys to make room. |

## Inputs

- **Policy**: default-branch file identity, exact workflow paths, tested
  target, required jobs and their contributors and actionable steps.
  Reject malformed or duplicate mappings, empty identifiers, patterns,
  invalid limits and framework workflows. The live workflow ID must resolve
  to the same active file. Policy is not inferred from display names.
- **Snapshot**: repository ID/name, PR number and creation time, base and head
  refs/repositories/SHAs, optional merge and parents, draft/open flags, labels,
  single changed feature, gates, tasks, questions, linked issue, current
  reviews, threads, trusted comments, sessions, triage and pending requests.
  A branch prefix alone is not agent identity. Require the implementing
  agent's exact dynamic path, same repository and branch, linked to this PR
  or otherwise uniquely attributable since its creation. A session's start
  SHA is not necessarily its final head.
- **Check evidence**: required context and provider, check ID, suite ID,
  workflow ID/path, PR event, run ID/number, current attempt, status,
  conclusion, tested revision, job ID/name, runner ID, steps and timestamps.
  Verify all relevant pages, including latest attempts of older rerun runs.
  A pending, contradictory or missing newer observation cannot be discarded.
- **Incident**: repository + PR + workflow ID + tested revision. Aggregate
  and contributor failures share it. Keep the primary job and step set for
  persistence comparisons; attempt and run IDs are evidence, not new budgets.

## Persistent PR state

One versioned, authenticated record bound to repository ID, PR and comment
ID and expected edit count: retry keys (at most four), repair reservations (at most three, including
origin head, failed evidence and prior agent run), current incident,
outstanding request kind/time/receipt, first-seen time, repaired head,
per-head review requests, last stop keys, and current phase. Use canonical
JSON and a dedicated HMAC-SHA256 key restricted to trusted default-branch
recovery. Verify before parsing as authority. Read GitHub's independent
`userContentEdits` history (account for `includesCreatedEdit`). Require the
signed count to equal the observed edit count and all edits to be attributable
to the owner. Sign the next count on each change, then verify the persisted
body and count before acting. Stop on restored, missing, redacted, incomplete
or out-of-order history; never infer a reset from a valid signature alone.
Never store logs, tokens, PR prose or arbitrary API errors. Limit size and
stop before truncating history. Replaying a different PR's record is invalid.

Create the owned status and the `sdd:ci-tracked` guard before the first
action. Bind state to the returned comment ID and confirm it is readable.
An initialization label **or** its historical application without a valid
matching record prevents reinitialization. An unsigned placeholder permits
no work. Duplicate, removed, corrupt or unverifiable state requires operator
reconciliation, never a new budget. Reuse the same comment, not the PR body.

## Transitions

| Observation | Result |
| --- | --- |
| Disabled, fork, draft, no unique feature, unapproved, incomplete or human gate | Ineligible; no work. Never touch the continuation budget. |
| Pending manual instruction, active agent, triage, unresolved review, or in-flight retry | Yield; do not supersede it. Re-read when next observed. |
| First eligible failed work | Reserve one retry if allowed. An equivalent manual retry counts as the attempt, not an automated spend. |
| Passing retry with effective required check green | Record cleared incident; no agent. Never treat this as proof for a later attempt. |
| Same configured job and build/test step failed again | Reserve one repair unless already requested, stalled, over budget or contradicted by infrastructure evidence. |
| New session for repair, then corrective push | Wait for completion and re-convergence; require a changed attributable head. Old evidence cannot clear it. |
| Repaired revision | Re-evaluate CI. Same failure after allowed retry stops. Distinct proven failures remain subject to lifetime limits. |
| Fresh CI passes | Observe active reviews; request each missing review at most once. No findings outstanding and both reviews current → verified. |
| No start/evidence at 20 minutes or no completion at two hours | Stop at next observation; do not interrupt or replay. |
| Uncertain action, unavailable service, permission error, ambiguity, exhausted budget, unchanged repair or scope change | Stop and alert once per stable blocker with evidence and manual remedy. |

Perform a final fresh comparison after reservation and before each side
effect. Reserve once even if the response is lost. A superseded reservation
cannot authorize a different action or refund a possibly spent credit.
Never infer a successful request from a comment alone.
