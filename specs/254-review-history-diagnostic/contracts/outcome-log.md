# Contract: Outcome log lines

The run log is the only output (Q7). The diagnostic prints only these
lines to stdout; everything a reader prints is captured and discarded.
Nothing is written to `GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY`, annotations
other than the final `::error::` below, files, artifacts or caches.

## Per stage (exactly one line per stage, five lines per completed run)

```text
review-history-diagnostic stage=<stage> level=<1|2> outcome=<outcome> reason=<reason> revision=<7 hex|unknown> reference=<version> rest=<observed>/<reviewed> starts,<observed>/<reviewed> boundaries graphql=<...> observed=<UTC start>..<UTC end> scope=present-agreement-only
```

- `stage`: `gates`, `sweep`, `precheck`, `snapshot`, `publication`.
- `outcome`: `agree`, `rest-incomplete`, `graphql-inconsistent`,
  `source-skipped`, `observation-changed`, `equivalence-not-established`,
  `stopped`, `unverified`.
- `reason`: one fixed token from the list below, or `none`.
- Counts are integers or `-` when a view wasn't read.

## Run summary (one line) and conclusion

```text
review-history-diagnostic run=<complete|refused|stopped> reason=<reason> requests=<n> elapsed=<s> unblocks=none
```

`refused` or `stopped` also prints `::error::review history diagnostic
<refused|stopped>: <reason>` and exits non-zero. `complete` exits zero
whatever the stage outcomes are.

## Fixed reasons

`none`, `bad input`, `not default branch`, `actor not maintainer`,
`approval missing`, `approval author not maintainer`, `approval malformed`,
`approval mismatch`, `run number mismatch`, `rerun`, `run values missing`,
`approval predates run check failed`, `approval edited`, `approval reused`,
`reference rejected`, `gates ran PR code`, `reader digest mismatch`,
`script extraction failed`, `unexpected script global`, `identity unknown`,
`access differs`, `scope mismatch`, `refused request`, `page cap`,
`stage request cap`, `run request cap`, `stage time cap`, `run time cap`,
`rate limit reserve`, `visibility uncertain`, `head changed`, `drift`,
`partial page`, `duplicate event`, `ambiguous order`, `invalid record`,
`digest mismatch`, `count mismatch`, `not read`, `eligibility at later head`,
`needs controlled integration verification (#258)`.

## Never printed

Raw responses, event or actor IDs, logins (except GitHub's own run
metadata), comment bodies, digests (observed or reviewed), reference
contents, exception text, URLs with queries, tokens or headers.
