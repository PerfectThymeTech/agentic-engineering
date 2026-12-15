# Internal handoff contract

| Caller | Receiver | Inputs | Result |
| --- | --- | --- | --- |
| Eligible activity sweep | `sdd-continuation-wait.yml` | `pr`, `handoff` | One bounded wait outside the sweep lock |
| Waiter after completion | `sdd-triage-sweep.yml` | `pr`, `handoff`, no review wait | Fresh serialized decision for only that PR |

`pr` is a positive decimal integer. `handoff` is a lowercase SHA-256 hex
digest of the identity in [the data model](../data-model.md), recomputed
from live data, never a grant of authority. An absent handoff retains the
normal sweep interface. A supplied key must never expand to all PRs or
enable review-wait mode. Reject malformed inputs before dispatch or relay.
Pass data through environment variables and argument lists, not shell
interpolation. Dry runs perform no writes.

Only enabled default-branch automation may start a wait. The wait job has
`actions: write` for dispatch, `contents: read` and `pull-requests: read`;
it never receives the maintainer's token. Use an independent concurrency
key, a hard job timeout and 300-second polling deadline. Record a concise
reason for stale, duplicate, timed-out or unverifiable handoffs in Actions.
If a dispatch cannot be confirmed, do not retry blindly. Ordinary sweeps
and manual recovery remain available.
