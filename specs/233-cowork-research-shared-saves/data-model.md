# Workbench cycle data

| Record | Fields and invariants |
| --- | --- |
| Destination | Reuse project ID, immutable record ID, canonical group folder reference, current cycle, lock and backend. Current mapping, operator capability and access evidence are session-specific. A previous operator's write attestation is not current access. See the verified shortcut rules below. |
| Research | Authorized `web-public` source (title, public URL, publisher) and linked evidence (claim, consultation date, applicable version or scope, conclusion, unknowns, conflicting references). Unavailable search yields a gap, not a fabricated source. |
| Technical question | Distinguish technical-lead guidance from customer requirements and gate cards. Preserve existing six choices, question ID and answer events. Route customer gaps by owner, not to a second lead. |
| Round | Cycle-local ordered boundaries, limit 5 by default (5-10), question membership and explicit actor/time for each continuation. A pending card survives restart. A stopped cycle cannot silently ask more. Existing unmarked cycles retain their legacy interpretation. |
| Provisional brief | Explicit sparse discovery, actual brief and open owners, no target design, existing independent review evidence and generated pre-meeting pages. The committed status and next session identify the provisional state. |
| Save | Bind reviewed draft, base, destination, one writer, named confirmation and staged inventory. Compare original and proposed bytes per path and distinguish absence from an empty file. Shared progress, not file equality alone, determines which items have never been attempted. Local verification is not cloud verification. |

Round transitions: active to pending question to answered or skipped; explain
retains that question. A boundary waits for Continue or Stop. Continue starts
a fresh budget, not a fresh history. No useful gaps ends the interview.
Review and confirmation remain independent of these transitions.

Publication: private draft, checked handoff, imported work, reviewed summary,
confirmed local commit or explicit partial/conflict. Never auto-promote a
draft, overwrite an unrelated record, or modify historical cycles on upgrade.

## Logical field constraints

- `Destination.recordId`: immutable project record identity;
  `Destination.sharepointRoot`: canonical group-owned folder for shared
  access; `Destination.access`: current session capability, not inherited.
- `Provisional.brief`: nonempty authored context;
  `Provisional.eligibility`: sparse discovery without an actual design.
- `Research.sourceId`: an authorized public reference for included evidence;
  `Research.scope`: applicability and limitations; `Research.consulted`:
  actual access date; `Research.conclusion`: supported, contradicted or
  unresolved, never blanket deployment proof.
- `TechnicalQuestion.audience`: technical lead or customer, separate from
  approval cards; `Round.limit`: integer 5 through 10, default 5;
  `Round.boundaries`: ordered explicit continuation history with actor and time.
- `Save.base` and `Save.destination`: checked original revision and record;
  `Save.inventory`: exact per-path original and proposed state;
  `Save.confirmation`: named person bound to the reviewed snapshot.

## Publication state

The immutable publication, recoverable across process restarts, contains
the original manifest and payload fingerprints, ordered changed paths,
each original digest or explicit absence and expected digest, expected
final manifest, build, record, base and target cycles, work ID, operator,
confirmer and exact summary/snapshot binding. Keep private paths and
markers out of shared payloads. Exclude the mutable lock from the payload
digest; verify it separately. Never hash a manifest recursively into itself.

| Logical field | Constraint |
| --- | --- |
| `Save.binding` | One immutable link between the shared lock and the above frozen publication, including the existing named CP8. A changed binding cannot authorize recovery. |
| `Save.progress` | Stored in `state.lock` while publishing. Ordered verified count from zero through the number of changed payload items, plus either no in-flight item or exactly the next ordinal. Version the shape; reject gaps, regressions, unknown states and out-of-range positions. |
| `Save.phase` | `partial-commit` while writing and `verification-pending` after the payload but before final publication. Both retain owner, cycle, work ID and binding. A failed or uncertain final replacement is detected through the terminal receipt, not by assuming an absent lock means success. |
| `Save.finality` | The final manifest is the last shared write and carries `lastPublication`, bound to the record, work, prior/target cycles, exact named CP8, canonical final-manifest fingerprint (computed with the receipt omitted), and full payload inventory digest. Every entry validates that receipt against the current manifest, history and complete file inventory before reporting committed state or permitting mutation. Exact verification proves the single publication; absent, malformed, mismatched or unreadable evidence stays blocked for owner reconciliation. Never infer completion from a cycle file or cleared lock alone. |
| `Destination.mapping` | Current operation's independently verified link from the selected local mapping to the exact canonical group folder and expected record ID. Never a stored local path, signed link or a reusable permission token. |
| `Destination.verification` | Passing R5 and R6 for the same group record plus current participant's independently checked capabilities. Missing, stale, contradictory or exception-only evidence never qualifies a shortcut. Read authority alone cannot produce a write candidate. |

The following transitions are exhaustive for a confirmed local save:

| State | Evidence required before advancing |
| --- | --- |
| Prepared to partial | Durable immutable publication and shared binding; zero verified, none in flight. |
| Partial to intent | Verified prefix still exact, untouched suffix still original; atomically checkpoint the next ordinal before its write. |
| Intent to verified | Read-back equals expected bytes; atomically increment verified count and clear in-flight. On recovery, never write that item again. |
| All verified to verification pending | Entire changed set verified, no outstanding item, unchanged files and lock intact. Install the pending manifest with prior committed cycle retained. |
| Pending to terminal candidate | Fresh complete comparison, including pending control state and no unexpected files; one final manifest write advances the cycle, clears the publication lock and embeds the bound terminal receipt. |
| Terminal candidate to verified | On the original operation or any later entry, validate the receipt, manifest fingerprint, history, confirmation and complete inventory. Exact match is verified completion without another write or CP8; any mismatch or unavailable evidence is blocked. |
| Ambiguous to blocked | Retain the terminal receipt or other recovery evidence; no ordinary writer, reset or fast-forward. Owner restores a verified complete base or the receipt proves the exact intended result under the contract. |

Old committed records remain readable. A legacy partial publication without
the new evidence stays blocked for recovery with its original build or a
verified owner restore; do not infer an empty journal or upgrade it in place.
