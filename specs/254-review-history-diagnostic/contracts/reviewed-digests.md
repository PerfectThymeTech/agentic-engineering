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
  "reference_version": "<reference>",
  "cutoff": "YYYY-MM-DDTHH:MM:SSZ",
  "views": {
    "rest":    {"start_digest": "<64 hex>", "boundary_digest": "<64 hex>", "starts": 19, "boundaries": 7},
    "graphql": {"start_digest": "<64 hex>", "boundary_digest": "<64 hex>", "starts": 19, "boundaries": 7}
  }
}
```

Rejected before any history read (run stops): unknown schema or algorithm,
extra or missing fields, `reference_version` not equal to the file stem
and the input, `repository`/`pr` not equal to the run's, non-hex digests,
negative or non-integer counts, an unparseable cut-off.

## `sha256-canonical-v1`

1. Keep records with `utc` ≤ `cutoff`; any record after it is drift.
2. Start records `{"action","actor_id","eligible","event_id","label","order","utc"}`
   in view order, `order` renumbered from 0 after step 1.
3. Boundary records `{"instruction_id","reply_id","start_event_id","thread_id"}`
   sorted by `(thread_id, reply_id)`.
4. Serialize each record with `json.dumps(record, sort_keys=True,
   separators=(",", ":"), ensure_ascii=True)`, join with `\n`, encode as
   UTF-8 and take SHA-256 as lowercase hex. An empty list hashes the empty
   string.

The same function computes the reviewed digests offline and the observed
digests in the run. Digests are compared, never printed. The sanitized
fixture digest from #247 is never accepted as a reviewed digest set.
