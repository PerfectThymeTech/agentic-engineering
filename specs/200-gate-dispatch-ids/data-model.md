# Opening run state

All state belongs to one invocation of the triage lock step.

| Record | Fields and invariants |
| --- | --- |
| Target | Current repository, positive PR number, captured branch and full head SHA, SDD gates path and dispatch event. Require an open, ready, same-repository PR matching that target. |
| Receipt | One submitted target paired with one positive integer run ID and matching GitHub API and browser URLs. Reject booleans, duplicate keys and conflicting identities. |
| Observation | Exact run ID, repository, workflow path, event, branch, SHA, attempt when available, status and conclusion. A second read cannot replace a known attempt or contradict the original identity. |
| Decision | Only a verified completion on the current target enables the snapshot. This is not a gate verdict. |

1. **Captured → requested:** Recheck live target before sending at most
   one opening request. A stale or unreadable target stops before submission.
2. **Requested → identified:** Accept a valid receipt and matching exact-run
   read. Repeated identical observations are idempotent, not new requests.
3. **Identified → completed:** Wait for that ID. Require a matching final
   observation and current PR. Only `completed` with `success` or `failure`
   preserves the existing snapshot eligibility. Neither proves the lock
   displaced a green check. The snapshot still decides whether work exists.
4. **Any state → unresolved:** On uncertainty, mismatch, supersession,
   cancellation or timeout, withhold eligibility and give recovery guidance.
   Never transition from unresolved back to requested. Normal cleanup runs
   for either decision; its existing refresh is a separate operation.
