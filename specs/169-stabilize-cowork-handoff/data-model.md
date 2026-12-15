# Record invariants

Field references below are logical contracts across the existing registers:
`Cycle.identity`, `Cycle.events`, `Review.iteration`, `Review.evidence`,
`Decision.blockers`, `Decision.selection`, `Event.binding`, `Question.state`,
`View.content` and `Writer.ownership`. They do not rename historical fields.

- **Cycle**: project and record identity, base and next cycle, build and role
  versions, start, source inclusion, evidence, review and handoff events.
  Actual timestamps are ordered, never backfilled. Pending work belongs to
  its creating build. Historical cycles are immutable.
- **Review**: ordered iterations 1 through 3, reviewed inputs, tracked
  entity/document fingerprints, finding references, outcome/report bytes and
  matching envelope receipt per verified round. Manual stage retains a floor
  for unverified history; only a new checked round can qualify. Later edits
  must retain evidence for the original correction and its reassessment.
- **Decision**: selection blockers reference decision points; acceptance
  blockers reference proposed records. Follow partial answers to the current
  leaf. Recommendations are advice; previous acceptance remains effective
  until a content-bound authorized successor replaces it.
- **Event**: named actor, time, cycle, card digest, visible answer, subject
  and relevant review digest. Scripted input is explicit, never inferred
  from prose. A real disposition requires a matching real answer.
- **Question**: open to asked, Explain to same pending card, Skip to unknown
  or unapproved checkpoint, reopen to a linked replacement. Retain both
  conflict statements and all answer events; count distinct information asks.
- **Derived content**: managed regions reference current IDs and relative
  links; manual notes stay outside them. Source view type, component status,
  boundaries, ordered flow and render provenance must reconcile.
- **Writer**: transient local exclusion guards persistent holder, cycle,
  work identity and partial marker. Only the matching retry may complete a
  partial publication. Durable manifest publication is final.
