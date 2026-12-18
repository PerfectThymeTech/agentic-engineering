# Validation observations

One **target** has one or more **attempts**, each with zero or more
**check observations**. These are projections of existing records, not a
database. Never fill a missing value from another attempt.

| Record | Fields and invariants |
| --- | --- |
| Target | Repository ID, PR number or merge-group ref, event/action, draft flag, readiness event ID where applicable, latest lifecycle key, head SHA, base SHA, checkout kind, tested commit and tree SHA, reviewed policy revision, rollout stage and input digest. A queue head is the group commit, not a member's head. Bind its named PR and lifecycle separately. |
| Queue entry | Entry ID, repository ID, PR number, source repository ID, PR head SHA, base ref, base SHA, live group ref, group SHA and tested tree SHA. The entire ref is significant, but its suffix conveys no revision identity. Exactly one current association per named build. |
| Lifecycle | Latest transition kind and unique timeline ID, or the original opening keyed by immutable PR ID before any transition. Time is a lower bound only. Retain the original ready event ID for its reservation; a reopen does not overwrite it. |
| Selection | Tier (`focused` or `full`), reason code, ordered suite IDs and deferred IDs. Digest covers the complete sorted path/status pairs, including old names, and policy and suite identities. Unknown scope selects full; a full run binds inputs by tested tree and suite/policy revision even without a diff. |
| Attempt | Workflow ID and path, run ID, positive attempt number, associated target and optional reserved run ID. Use the latest attempt of the current run for this event. An older run retried later cannot supersede a newer target. Conflicting identities are unavailable. |
| Check | Fixed name, job ID, attempt, environment, actual suite IDs or verified steps, applicability, verified start flag, outcome, freshness, evidence link and remaining work. Optional start/end times and runner allocation support comparison. |
| Project evidence | One prepared binding per target/run/attempt. Distinct preparation, execution and confirmation job IDs. For each selected suite: fixed suite ID, execution job ID, unique step and observed outcome. Confirmation's verified execution job ID and binding must match those observations. Required outcome and suite coverage are separate. |
| Suite proof | Trusted driver revision, inventory digest, suite ID, prepared binding, run ID, attempt number, execution job ID, step identity, assertion digest and verdict. The inventory digest binds all ordered cases, variants, assertion identities, expectations and proof scope. The assertion digest covers only the driver's actual ordered Project identities and outcomes. Require a unique record for each selected suite. |
| Counterpart | Expectation ID (suite, case, variant, assertion and occurrence), observation route, operation, observation point and predicate. The reviewed inventory binds the full ordered mapping, including required combinations of routes. Actual evidence links the same expectation and point to the execution job and attempt, never to a raw memory address. |

`Suite proof.proof scope` is `harness-only` for the five exact
[Q12, Q14 and Q16 sites](contracts/validation.md#assertion-ownership) in every
variant and `harness-and-project` otherwise. Scope is reviewed policy, not
an observation, a skip or a selectable input. Unknown or changed mappings
invalidate the binding. A retained membership and an emitted gap with the
same value have distinct assertion identities, as do original input and
returned origin. Tier selection never changes assertion ownership.

For every `harness-and-project` expectation, require a nonempty set of
[Q18 observations](contracts/validation.md#complete-observation-inventory).
Sharing a capture does not merge identities. A repeated operation must
not reuse an earlier observation. Only the five `harness-only` sites have
no Project counterpart. Include the counterpart identities in the
inventory and assertion digests so evidence cannot be replayed after a
change to a route, comparison point or predicate.

Environments: `local`, `restored`, `pr-head`, `candidate-merge`, `queue`.
Default-branch CI records its push target explicitly, never as a PR result.
Workspace reports have no remote authority. Use `not applicable` for
inapplicable IDs and `unavailable` for missing facts.

## Transitions

- A draft can produce feedback only. Ready → draft → ready creates a new
  obligation even with an identical head. Each changed head, base, merge
  tree, input set, policy or queue target invalidates incompatible results.
  Re-enqueueing changes the entry even if the PR head is unchanged.
  Every reopen changes the lifecycle key, even on a timestamp tie.
- Installation → active requires a separately reviewed base policy. Missing
  evidence is not a state transition. Upgrades preserve active enforcement.
- Successful native routing permits native execution. Neither a failed
  route with an output nor a successful route without `native` does so.
- A driver starts with a nonempty trusted inventory and no verdict. Only
  exact, once-only coverage of the selected Project assertions with all
  passing yields a successful verdict. Full Harness remains separately
  required in the same attempt. A failure is not erased by later missing
  observations. Missing verdicts, duplicate proof or conflicting identities
  earn no passing coverage. No subject-created field establishes these facts.
- An unmapped or unobservable expectation is `unavailable`, not skipped,
  deferred or exempt. Report its safe identity, missing observation and
  remaining work. Preserve actual failures and independent sibling results.
- `pending` includes queued and running work. Keep a separate verified
  start flag. A receipt, runner allocation or setup alone never sets it.
- Terminal outcomes: `successful`, `failed`, `cancelled`, `skipped`.
  Unknown, contradictory or unreadable evidence is `unavailable`. Preserve
  a known failure or cancellation even if coverage is incomplete.
- Freshness is independent of outcome: show superseded results as stale,
  not current. A documented exemption is not applicable, not executed
  coverage. Only current successful full execution of all applicable checks
  can leave no required work. A queue target always needs its own execution.
