# Contract: claim lock sequence

Inputs: the verified REST timeline and a GraphQL read of `LABELED_EVENT` and
`UNLABELED_EVENT` items for the PR, bound to the selected head with the
existing cursor and head guards. Keep only events whose label is the triage lock.

Normalize each event to `(kind, id, at)`:
`kind` ∈ {acquire, release}, `id` = REST `node_id` / GraphQL `id`,
`at` = `_ordered_time(...)`.

`lock_incomplete` when either source has a missing or repeated `id`, a
missing label name, out-of-order or invalid time, two lock events in the
same second, a tenth GraphQL page that still reports more (the read stops
there; an eleventh request is never issued), or a read error.

| Stage | Window | Pass | Otherwise |
| --- | --- | --- | --- |
| selection | Latest lock event per source | Both empty, or both end with the same release | `lock_disagrees` (different), `lock_held` (same acquisition) |
| preparation, publication | `at >= claimed_at` | Both equal `[acquire]` | `lock_disagrees`, `lock_missing` (both empty), `lock_multiple` (more than one acquire), `lock_released` (acquire, release…) |
| recovery | `at >= claimed_at` | Equal, non-empty, starting with acquire, alternating, ending with release | `lock_disagrees`, `lock_missing`, `lock_held` (ends with acquire), `lock_incomplete` (not alternating) |

The sources are compared as whole lists for the window: identical length,
kinds, identities and seconds. Counts outside the window are never compared.
Routine (#215) checks are unchanged and still run first.

At recovery the result only chooses a wait or the reported reason. It
proves nothing about which run owned the pair and never retires a failed
claim ([recovery rules](recovery-rules.md), Q18).
