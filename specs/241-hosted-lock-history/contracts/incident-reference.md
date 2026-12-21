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

## Offline reference acceptance

This is a private prerequisite, not a request to run the comparison here.

1. Automate comparison of the reconstruction with authenticated original
   GitHub events and replies **and** the archived replay. Keep the sweep
   (649 timeline events) and gate rerun (650) separate by reader revision,
   incident head and interval. Never fill an omission from another view,
   the later local read or totals.
2. Trace all 19 ordered starts on every [start field](../data-model.md)
   and account for each view's actual presence or absence. For all seven
   boundaries verify thread, instruction and reply identities, authority,
   UTC times, tie order and [eligibility](../../215-fix-review-history/data-model.md).
   Recompute the latest applicable start at or before each trusted reply
   per view, including escalations. Compare each result with the archive;
   five differences and two matches alone do not establish which pairs differ.
3. A separate agent independent of the reconstruction author reviews the
   reconstruction, source evidence and automated results. Require a
   [sanitized report](../data-model.md) with an immutable identifier,
   reference version, digest algorithm and digest of the sanitized bytes,
   incident revision, observation keys, coverage and outcomes per observation.
   Keep private trace links, identities and raw records off GitHub and out of logs.
4. Require explicit maintainer approval naming that exact passing report.
   Before offline use, match the supplied sanitized input to its version,
   recomputed digest, incident revision and observation set. Missing,
   conflicting or ambiguous evidence, self-review or uncertain approval
   stops acceptance. Any change to sources, input or report requires fresh
   comparison, independent review and approval. No offline result is hosted proof.

## Hosted identity proof

This feature runs no hosted check. Each stage needs its own proof at its
level; until then it is recorded as unverified with its owner and the
missing proof.

| Stage | Level | Owner | Qualifying proof | Status here |
| --- | --- | --- | --- | --- |
| Gates, sweep, pre-check | Read-only diagnostics | #254 / #257 | Separately authorized run of that stage's pinned trusted reader, after independent review establishes job equivalence, identity binding, isolation from PR state, finite budgets and safe per-stage reporting | Unverified |
| Locked snapshot, publication | Controlled integration | #258 | Independently reviewed #258 procedure and a real lock on #185, taken by trusted triage under separate future written authorization naming that run | Unverified |

At either level each stage compares both complete original views in
memory against the same verified incident reference. Check repository,
PR, head and interval first. For each view, match all 19 ordered starts
one-to-one by original event ID, trusted actor ID, action, label and UTC
time, and verify all seven reply-to-start boundaries. Use equivalent stable
IDs across APIs, never display names or timestamps as identity. A
controlled run accounts for its own lock start and release separately from
the 19 pinned starts; the original observations stay unchanged.

A stage is verified only if both views pass every comparison. Missing or
ambiguous IDs, skipped or partial reads, changed evidence, exceeded limits
or any mismatch leave it unverified. An unlocked replica, simulated lock,
different PR or another stage's result is not proof, and three diagnostic
matches are not five verified readers. Discard the comparison inputs;
report only a fixed coverage category with #215 diagnostics for that
observation. Never log identities, raw events or replies. Preserve routine
skips, independent review and all other blockers. Neither this contract,
#254 nor #258 authorizes a run, a lock or triage on #185, and verification
alone never lifts the hold.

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
