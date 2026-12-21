# Incident evidence model

These are comparison inputs, not new persisted records or runtime sources.

- **Reference:** repository, PR, incident `head`, `version`, `digest` of
  the exact sanitized input bytes and distinct `observations`. Trace 19
  ordered `starts` and seven `boundaries` privately to authenticated GitHub
  events and replies and the archived replay. Preserve each view's actual
  sequence, omissions and per-reply results, not a merged history.
- **Report:** immutable sanitized `id`, reference version and digest,
  incident head, observation keys, per-observation automated results and
  independent review outcome. The reviewing agent must differ from the
  reconstruction author and inspect both reconstruction and source evidence.
  Keep identity mappings, traces and raw records private, off GitHub and
  out of logs.
- **Approval:** explicit, attributable maintainer sign-off identifying the
  exact passing report. Neither design approval nor a digest alone suffices.
- **Start:** original `event` identity, trusted `actor` identity, `action`
  `labeled`, `label` `sdd:review-triage`, UTC `time` and `order` in scope.
  Compare equivalent stable IDs across views, not display names, list
  indexes or timestamps alone. An unprovable mapping is not a match.
- **Boundary:** thread, instruction, `eligibility`, trusted `reply` and latest `start`
  at or before that reply. Use an escalation's own reply when applicable.
  Preserve [#215 ordering and eligibility](../215-fix-review-history/data-model.md).
  For fixtures substitute consistent aliases and shift times together so
  ties, ordering and differences survive.
- **Observation:** keyed by reader, effective `revision`, live `head` and
  read interval. Record visible scope, pagination and `coverage` per source,
  applicable boundaries
  and decisions. Never reuse another stage's result. Changes during a read
  invalidate it; later unrelated events do not redefine the incident set.

Unverified → privately compared → independently reviewed → approved report
with matching sanitized input → offline reference accepted. Missing, ambiguous
or contradictory evidence stops the transition. Any change to evidence,
reference or report resets verification and approval, even at equal totals.

Hosted stages start unverified. Gates, sweep and pre-check can become
verified only through read-only diagnostics (#254 / #257); the locked
snapshot and publication only through controlled integration under a
real lock on #185 (#258). Each requires its own separate authorization,
and **each** stage must match 19/19 starts and 7/7 boundaries in its own
observation. A controlled run's own lock is a new event, not one of the
19. Failure at any step keeps the incident blocked. A hosted match is
evidence, not permission to resume.
