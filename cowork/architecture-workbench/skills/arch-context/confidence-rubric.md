# Confidence rubric

Every evidence item has one confidence level (design §11.2). Start from the
source type's default (`source-types.md`), then apply this rubric. When in
doubt, choose the lower level.

| Level | Criteria |
| --- | --- |
| `confirmed` | Stated by the accountable customer stakeholder in writing or in a recorded meeting, and not contradicted |
| `high` | Several consistent sources, or one authoritative source |
| `medium` | A single credible source, or a statement by the internal team |
| `low` | Indirect, inferred, hearsay, or outdated |

## Rules

- **Inferences are `low`.** If you concluded it rather than read it, it's
  `statementType: opinion`, `confidence: low`, `inferred: true`, until a
  person confirms it (§11.4).
- **Contradicted evidence can't be `confirmed`.** While a conflict is open,
  each side keeps the level its own source supports, at most `high`.
- **Age lowers confidence.** Older than 90 days: `freshness: possibly-stale`
  and at most `low`, unless a newer source repeats the statement. This doesn't
  apply to rules in a policy, contract, manual or standard that is in force,
  unless its end or review date has passed or another source contradicts it.
- **Superseded evidence keeps its level** but has `freshness: superseded`, and
  no current artifact may rely on it (review check EV-03).
- **Never present `low` content as confirmed** in a brief, a diagram, or a
  meeting pack (review check EV-02). Diagrams show such elements as
  `assumed` or `unresolved`.
- **User answers in Cowork** are `user-stated` on the question's answer. As
  evidence they're `medium` until the accountable stakeholder confirms them.
