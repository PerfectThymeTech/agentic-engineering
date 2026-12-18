# Incident verification contract

The [routine reader contract](../../215-fix-review-history/contracts/review-history.md)
remains authoritative. A [reference](../data-model.md) is an expected
result for incident comparison only. Never feed it into a live decision.

| Stage | Check on a fresh observation | On incomplete decisive evidence |
| --- | --- | --- |
| Gates | Count review threads | No actionable counts or IDs |
| Sweep | Evaluate pending work | No dispatch or no-work result |
| Pre-check | Determine triage need | No activation |
| Locked snapshot | Recheck decisions under lock | No agent start; retain cleanup |
| Publication | Revalidate live decisions and handoffs | No publication; retain cleanup |

For separately authorized verification, compare both complete original
views against the same incident reference at every stage. Validate scope,
trusted identity, ordering, UTC times and all boundaries before reporting a
match. Missing actor data, skipped reads, changing evidence or a different
head cannot count as incident success. Keep routine skips for decisions
insensitive to history. Preserve independent review and all other blockers.
Report only #215 diagnostic fields, never raw events, identities or replies.

## Separate assessment only

Require the documented reproducible limitation in FR-004 first. Only a
complete, stable pair with the timeline starts an exact proper ordered
subsequence of GraphQL can qualify. Compare the entire relevant sequence
of original repository issue events one-to-one against GraphQL on every
[start field](../data-model.md), repository and PR. Never fill gaps.

Before any proposed scan, require explicit finite page, request and time
caps within existing permissions, remaining job time and API capacity,
reserving cleanup time. Missing limits, inaccessible history, an unproven
end, rate limits, timeout or exhaustion mean stop, not success. The
82-page observation is not a cap. Even a full match is only evidence for
separate human review; no activation or policy change follows.
