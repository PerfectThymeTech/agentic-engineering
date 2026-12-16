# Data model: mediated publication

This is private operation state, not a migration of existing registers.

| Entity | Binding and invariants |
| --- | --- |
| Target | Single authorized private test drive and folder identity. An absent record is not evidence of emptiness. Onboarding requires complete empty inventory under exclusive ownership; updates require the matching initialized test record. |
| Request | Unique operation ID, target, record ID, base cycle and inventory revision, pending cycle, work ID, build, operator and ordered expected entries. Bind the request to the exact snapshot and keep unchanged across retries. |
| Expected entry | Unique safe relative path, operation (create if absent or replace matching version), prior item identity and version for replacement, length, exact content digest and publication group. Reject absolute, aliased, colliding, escaping or linked paths. |
| Decisions | For a design cycle: separate reviewer provenance, matching reviewed inputs, validated outcome and human dispositions, named human CP8 for the exact current summary. No caller-written label proves provenance. Onboarding uses its own explicit new-record authority, not a fictitious CP8. |
| Observation | Complete fresh connector read associated with this operation and target, item identity, saved revision, path and original bytes. Must match the actual write result and expected inventory. Agent text, self-reported hashes and unbound metadata are not authoritative. |
| Progress | Original request and confirmation binding, original owner, verified ordered prefix and outstanding write, if any. Reconcile with fresh observations, including final cycle/work markers, before retry. |

## Transitions

`requested` → `unsupported` if any prerequisite is absent, otherwise
`pending` → `awaiting-human` when needed → `publishing` → `interrupted`
on any ambiguity. Only a reconciled original request can resume.

All non-manifest entries precede the final manifest. A matching final
manifest, committed cycle, correct work identity, released lock and full
inventory are required together. Unchanged already-published work is a
no-op. The controlled terminal outcome is `rehearsed`, never `verified`.
Only a trusted end-to-end cloud binding could support `verified`; it is
not supplied by this release. File comparisons have no state transition.
