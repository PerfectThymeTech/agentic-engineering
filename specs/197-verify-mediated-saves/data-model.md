# Data model: mediated publication

This is private operation state, not a migration of existing registers.

| Entity | Binding and invariants |
| --- | --- |
| Target | `Target.identity` binds one authorized private test drive and folder. `Target.inventory` is complete and exclusively owned: empty for onboarding (absence is not proof), or the matching initialized test record for updates. |
| Request | `Request.binding` fixes the unique operation ID, target, record ID, base cycle and inventory revision, pending cycle, work ID, build, operator and exact snapshot across retries. `Request.entries` is the complete ordered set of expected changes. |
| Entry | `Entry.path` is unique and relative; reject absolute, aliased, colliding, escaping or linked paths. `Entry.condition` requires absence for creation or matching prior item identity and version for replacement. `Entry.content` binds length and exact digest. `Entry.group` follows publication order. |
| Decisions | `Decisions.review` binds separate reviewer provenance, reviewed inputs, validated outcome and human dispositions. `Decisions.confirmation` binds named human CP8 to the exact current summary. No caller-written label proves provenance. Onboarding uses explicit new-record authority instead of a fictitious CP8. |
| Observation | `Observation.binding` links fresh connector evidence to operation, target, path, item identity and saved revision from the write result. `Observation.contents` requires original bytes matching the expected entry. Agent text, self-reported hashes and unbound metadata are not authoritative. |
| Progress | `Progress.binding` preserves original request, owner and confirmation. `Progress.prefix` is the verified ordered prefix. `Progress.outstanding` identifies any uncertain write. Reconcile with fresh observations, including final cycle/work markers, before retry. |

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
