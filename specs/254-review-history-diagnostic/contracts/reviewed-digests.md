# Contract: Reviewed digest file and canonicalization

## Location

`tooling/ci/review_history_references/<reference>.json` on the default
branch, added only by its own independently reviewed PR (Q9). The job
reads it from its trusted checkout only. The private identity reference
never enters GitHub.

## Schema (all fields required, no others)

```json
{
  "schema": "review-history-digests/1",
  "algorithm": "sha256-canonical-v1",
  "repository": "<owner>/<name>",
  "pr": 185,
  "incident": "<incident id>",
  "incident_head": "<40 hex>",
  "reference_version": "<reference>",
  "report": "<immutable id of the approved #241 acceptance report>",
  "cutoff": "YYYY-MM-DDTHH:MM:SSZ",
  "views": {
    "rest":    {"start_digest": "<64 hex>", "boundary_digest": "<64 hex>", "boundary_id_digest": "<64 hex>", "starts": 19, "boundaries": 7},
    "graphql": {"start_digest": "<64 hex>", "boundary_digest": "<64 hex>", "boundary_id_digest": "<64 hex>", "starts": 19, "boundaries": 7}
  }
}
```

Rejected before any history read (run stops): unknown schema or algorithm,
extra or missing fields, `reference_version` not equal to the file stem
and the input, `repository`/`pr` not equal to the run's, non-hex digests,
negative or non-integer counts, an unparseable cut-off, a missing or
non-40-hex `incident_head`, or a missing or empty `report`.

Each view's digests and counts encode the **complete verified incident
set** (for #185, 19 starts and 7 boundaries) in that view's own IDs,
never the view as observed at incident time with its omissions (Q14).
`incident_head` is neither an authorization nor a scope gate: the run
validates it and compares it with the live head (which must equal the
approval's head, Q13) only to classify an eligibility-only difference
(Q17, research.md R6). The run doesn't check `incident`; the reviewing
PR verifies it (Q20).

## Provenance (checked by the reviewing PR, not the run)

The digests may only be computed from a reference version accepted under
[#241's offline reference acceptance](../../241-hosted-lock-history/contracts/incident-reference.md#offline-reference-acceptance):
an independently reviewed, maintainer-approved passing report naming that
version, its digest and the incident head. The reviewing PR also verifies
that `incident` names that report's incident. `report` and `incident_head`
name that acceptance. Each view's records use that view's own stable IDs
from the reference's proven cross-view mapping
([#241 evidence model](../../241-hosted-lock-history/data-model.md), Start).
Without an accepted reference or a provable mapping, no digest file is
produced: a missing prerequisite, never a match.

## `sha256-canonical-v1`

1. Keep records with `utc` ≤ `cutoff`; any record after it is drift.
2. Start records `{"action","actor_id","eligible","event_id","label","order","utc"}`
   in view order, `order` renumbered from 0 after step 1.
3. Boundary records `{"eligible","instruction_id","reply_id","start_event_id","thread_id"}`
   sorted by `(thread_id, reply_id)` give `boundary_digest`; the same
   records without `eligible`, in the same order, give
   `boundary_id_digest`.
4. Serialize each record with `json.dumps(record, sort_keys=True,
   separators=(",", ":"), ensure_ascii=True)`, join with `\n`, encode as
   UTF-8 and take SHA-256 as lowercase hex. An empty list hashes the empty
   string.

The same function computes the reviewed digests offline and the observed
digests in the run. In the run, the records come from one reviewed
derivation of the recorded pages, cross-checked against the reader's own
decision before any digest is compared (research.md R5, Q28); a start's
`eligible` is whether the reader's start rule accepts the event.
Digests are compared, never printed. The sanitized
fixture digest from #247 is never accepted as a reviewed digest set.
