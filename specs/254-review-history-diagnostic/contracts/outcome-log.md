# Contract: Outcome log lines

The run log is the only output (Q7). The diagnostic prints only these
lines to stdout; everything a reader prints is captured and discarded.
Nothing is written to `GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY`, annotations
other than the final `::error::` below, files, artifacts or caches.

## Per stage (exactly one line per stage, five lines in every run)

```text
review-history-diagnostic stage=<stage> level=<1|2> outcome=<outcome> reason=<reason> revision=<7 hex|unknown> reference=<version>|- rest=<observed>/<reviewed> starts,<observed>/<reviewed> boundaries graphql=<...> observed=<UTC start>..<UTC end>|- scope=present-agreement-only
```

- `stage`: `gates`, `sweep`, `precheck`, `snapshot`, `publication`.
- `outcome`: the spec's outcome name (FR-005) with spaces replaced by
  hyphens: `agree`, `rest-incomplete`, `graphql-inconsistent`,
  `source-skipped`, `observation-changed`, `equivalence-not-established`,
  `stopped`, `unverified` (Q37).
- `reason`: one fixed token from the list below, or `none`. Reasons are
  printed exactly as listed and parsed only against that list.
- Counts are integers, or `-` when a view wasn't read or the stage didn't
  run. `observed` is `-` when the stage didn't run. `reference` is `-`
  whenever the reference input or digest file is rejected (Q44).

## Line shapes by run (Q27)

Every run prints the five stage lines, then the run line:

| Run | Level 1 lines | Level 2 lines | Run line | Exit |
| --- | --- | --- | --- | --- |
| Every stage reached an outcome, including a stage-local stop (stage cap, rate-limit reserve) | each stage's outcome | `unverified` | `run=complete` | 0 |
| Refused at authorization, or the reference is rejected | `outcome=stopped reason=<refusal reason>`, counts `-`, `observed=-` | `unverified` | `run=refused` | non-zero |
| Run cap or exit reserve reached mid-run | finished stages keep their outcome; the rest `outcome=stopped reason=<run reason>` | `unverified` | `run=stopped` | non-zero |
| The diagnostic itself errs | finished stages keep their outcome; the rest `outcome=stopped reason=diagnostic error` | `unverified` | `run=stopped` | non-zero |

Level 2 lines always read `outcome=unverified reason=needs controlled
integration verification (#258)`, counts `-`, `observed=-` (SC-004).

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
`access differs`, `reader decision differs`, `scope mismatch`,
`refused request`, `page cap`, `stage request cap`, `run request cap`,
`stage time cap`, `run time cap`, `rate limit reserve`,
`visibility uncertain`, `head changed`, `input changed`, `drift`,
`partial page`, `duplicate event`, `ambiguous order`, `invalid record`,
`digest mismatch`, `count mismatch`, `not read`, `eligibility at later head`,
`fault source unknown`,
`diagnostic error`, `needs controlled integration verification (#258)`.

`input changed`: the digest file or a dispatch input changed during the
stage (R6). `reader decision differs`: the derived records disagree with
the reader's own decision (Q28). `fault source unknown`: with outcome
`equivalence-not-established` only; the reader failed closed and the
stage's records leave a possible throw site in both views, so neither
view's fault outcome is proven (research.md R5, E5034153418).
`diagnostic error`: an unexpected
exception, whose text is never printed.
## Never printed

Raw responses, event or actor IDs, logins (except GitHub's own run
metadata), comment bodies, digests (observed or reviewed), reference
contents, exception text, URLs with queries, tokens or headers.
