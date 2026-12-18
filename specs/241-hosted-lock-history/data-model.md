# Incident evidence model

These are comparison inputs, not new persisted records or runtime sources.

- **Reference:** repository, PR, incident `head` and observation interval,
  original replay or maintainer-verified reconstruction. Trace 19 ordered
  `starts` to original events and seven `boundaries` to starts and original
  replies. A reconstruction needs an attributable maintainer decision
  covering this exact evidence. Missing, ambiguous or conflicting details
  leave it unverified. Keep trace links with the maintainer, not in logs.
- **Start:** original `event` identity, trusted `actor` identity, `action`
  `labeled`, `label` `sdd:review-triage`, UTC `time` and `order` in scope.
  Compare equivalent stable IDs across views, not display names, list
  indexes or timestamps alone. An unprovable mapping is not a match.
- **Boundary:** thread, eligible instruction, trusted `reply` and latest `start`
  at or before that reply. Use an escalation's own reply when applicable.
  Preserve [#215 ordering and eligibility](../215-fix-review-history/data-model.md).
  For fixtures substitute consistent aliases and shift times together so
  ties, ordering and differences survive.
- **Observation:** reader, effective `revision`, live `head`, read interval,
  visible scope, pagination and `coverage` per source, applicable boundaries
  and decisions. Never reuse another stage's result. Changes during a read
  invalidate it; later unrelated events do not redefine the incident set.

Unverified → reference verified → hosted match only after **each** stage
matches 19/19 starts and 7/7 boundaries. Failure at any step keeps the
incident blocked. A hosted match is evidence, not permission to resume.
