# Validation observations

One **target** has one or more **attempts**, each with zero or more
**check observations**. These are projections of existing records, not a
database. Never fill a missing value from another attempt.

| Record | Fields and invariants |
| --- | --- |
| Target | Repository ID, PR number or merge-group ref, event/action, draft flag, readiness event ID where applicable, head SHA, base SHA, checkout kind, tested commit and tree SHA, reviewed policy revision and input digest. A queue head is the group commit, not a member's head. |
| Selection | Tier (`focused` or `full`), reason code, ordered suite IDs and deferred IDs. Digest covers the complete sorted path/status pairs, including old names, and policy and suite identities. Unknown scope selects full; a full run binds inputs by tested tree and suite/policy revision even without a diff. |
| Attempt | Workflow ID and path, run ID, positive attempt number, associated target and optional reserved run ID. Use the latest attempt of the current run for this event. An older run retried later cannot supersede a newer target. Conflicting identities are unavailable. |
| Check | Fixed name, job ID, attempt, environment, actual suite IDs or verified steps, applicability, verified start flag, outcome, freshness, evidence link and remaining work. Optional start/end times and runner allocation support comparison. |

Environments: `local`, `restored`, `pr-head`, `candidate-merge`, `queue`.
Default-branch CI records its push target explicitly, never as a PR result.
Workspace reports have no remote authority. Use `not applicable` for
inapplicable IDs and `unavailable` for missing facts.

## Transitions

- A draft can produce feedback only. Ready → draft → ready creates a new
  obligation even with an identical head. Each changed head, base, merge
  tree, input set, policy or queue target invalidates incompatible results.
- `pending` includes queued and running work. Keep a separate verified
  start flag. A receipt, runner allocation or setup alone never sets it.
- Terminal outcomes: `successful`, `failed`, `cancelled`, `skipped`.
  Unknown, contradictory or unreadable evidence is `unavailable`. Preserve
  a known failure or cancellation even if coverage is incomplete.
- Freshness is independent of outcome: show superseded results as stale,
  not current. A documented exemption is not applicable, not executed
  coverage. Only current successful full execution of all applicable checks
  can leave no required work. A queue target always needs its own execution.
