# Draft watch lifecycle

One `Tracking` comment owns zero or more watch receipts, independent of
`attempts` and `notices`. Derive a lowercase SHA-256 key from an unambiguous
ordered encoding of repository ID, PR number, head SHA, draft round and
attributed cloud run ID. A retry of that run cannot acquire a new budget.
Bind the original hold/commit history fingerprint and agent attempt separately
for stale-event detection; do not let either reset the key.

| Field | Constraint |
| --- | --- |
| `Tracking.watches` | Optional map of distinct watch keys to receipts; absent means empty. |
| `Watch.key` | The 64-character digest above, used as the map key. |
| `Watch.history` | Original 64-character lowercase hex hold/commit history fingerprint. |
| `Watch.attempt` | Positive integer attempt of the attributed author run. |
| `Watch.run_id` | Absent while reserved or unconfirmed; otherwise a unique positive integer receipt for the monitoring run. |
| `Handoff.scripts` | Empty except for verified manual script differences; canonical names or directory fallback per the [notice contract](contracts/recheck.md#notice-and-pr-status). |

| State | Allowed transition |
| --- | --- |
| Absent | Under the PR lock, verify the current activity notice, clear holds and undisputed tracking; persist and verify the reservation. |
| Reserved | Only the reserving invocation can dispatch once. Record the returned positive workflow run ID for that key. Failure or uncertain delivery consumes the reservation without another send. |
| Bound | Only the matching first workflow attempt can monitor. A confirmed idle result permits a fresh locked observation, never promotion by itself. |
| Finished, expired, cancelled or stale | Keep the key consumed. No terminal write by the observer. Ordinary recovery still evaluates current evidence independently. |

Omit the optional watch field when empty so legacy canonical records still
round-trip byte for byte. Validate digests, positive integer IDs, uniqueness,
ownership, edit count and existing size limit. A damaged or oversized record
must not authorize dispatch, reset history or create a replacement. Preserve
earlier keys when the head or session changes.

For a verified script difference, the notice carries a distinct manual reason
and bounded canonical path details, not free-form text. The current head and
round still determine whether a notice may be restored.
