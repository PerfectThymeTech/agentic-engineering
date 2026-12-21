# Hosted lock history: evidence and limits

## Diagnose the original reads first

**Finding:** The first demonstrable difference is in the starts visible
to the two APIs. Only the independent replay identifies which starts
were absent. The cause of the hosted disagreement remains unknown.

The [hosted summaries](spec.md#evidence-at-pr-185-head-e4da6d6a27fd785ac900f8a6c038a26613ab2869)
and [approved replay](../../tooling/tests/fixtures/185-replay-v1.json)
refer to #185 at `e4da6d6a27fd785ac900f8a6c038a26613ab2869`. Counts are
pages / events / starts, not interchangeable histories.

| 2026-12-18 UTC | Effective reader | REST timeline | GraphQL additions | Individual mappings |
| --- | --- | --- | --- | --- |
| Sweep 09:51:08–09:51:15 | `beb46bd` | 7 / 649 / 12 | 1 / 67 / 19 | Unknown |
| Independent replay 10:28:01–10:28:12 | `e4da6d6` | 7 / 649 / 12 | 1 / 67 / 19 | Reconstructed under Q7 |
| Gate rerun 12:30:30–12:30:38 | `2d6a099` | 7 / 650 / 12 | 1 / 67 / 19 | Unknown |

**Reader versions.** The gate ran the merge revision, not its base
`beb46bd`. Its `triage_sweep.py` matches the replay's file byte for byte.
The sweep's file differs, but the REST fetch, label query, cursor traversal,
decision sensitivity and cutoff comparison have identical source in all
three and in default-branch `7f46fc7`. Both the
[sweep](https://github.com/PerfectThymeTech/agentic-engineering/blob/beb46bd6b4ec8da3bca8a0ad9b4337e6518973bf/tooling/ci/triage_sweep.py#L1186-L1214)
and [gate](https://github.com/PerfectThymeTech/agentic-engineering/blob/2d6a09986e4f7c34d326f3c83c6e3df7419d42f2/tooling/ci/triage_sweep.py#L2070-L2098)
stop at the first disagreement, before the final head recheck. The same
reported head does not prove stability through the end of either read.

**Visibility.** Both jobs use `github.token` with pull-request write;
the [sweep](https://github.com/PerfectThymeTech/agentic-engineering/blob/beb46bd6b4ec8da3bca8a0ad9b4337e6518973bf/.github/workflows/sdd-triage-sweep.yml#L322-L383)
requests issue read and the [gate](https://github.com/PerfectThymeTech/agentic-engineering/blob/2d6a09986e4f7c34d326f3c83c6e3df7419d42f2/.github/workflows/sdd-gates.yml#L45-L53)
issue write. The totals show what each returned, not what either token
could see or why. Historical permissions and block lists were not captured.
The [triage pre-check and lock job](../../.github/workflows/sdd-review-triage.md)
declare pull-request read and issue/pull-request write respectively;
neither inherits a visibility result from gates or sweep.

The separate 10:29:19 repository event record supports the reconstruction,
not either hosted view. The [Q7 report](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7897130444)
records 19/19 agreement on later local reads with exhausted REST links
and terminal GraphQL pages. That does not establish hosted recovery.

**Pagination.** `gh api --paginate --slurp` follows REST next links;
the reader receives arrays, not the original Link headers. Neither summary
proves the link chain or terminal header. GraphQL follows `endCursor`
while `hasNextPage` is true. Reaching comparison after one label page
means the reader saw a terminal page, not that all labels were visible.
The original cursor values and REST page contents are unknown.

## Keep incident evidence separate

**Decision:** Use the [revised Q3 reference rule](spec.md#session-2026-12-20).
The two cited event links and one reply anchor the replay but cannot supply
all 19 starts and seven boundaries. The [superseding Q7 decision](questions.md#q7-verified-incident-reference--stop)
accepts only the matching report and `185-replay-v1` for offline use.
Changed evidence requires fresh verification and approval.

**Offline result.** REST lacks L13–L19 in the replay. R01–R02 select
L04 on both sides. R03 is the first affected reply: it and R04–R07 select
L12 versus L19. No instruction is pending in these seven threads in
either view, so totals alone miss the difference. Moving page breaks
independently in the [harness](../../tooling/tests/test_gates.py)
preserved these results and the complete control's seven matches.
This tests the reader on supplied pages, not GitHub's delivery of pages.

**Disposition.** No skipped continuation, incorrect reader selection or
access misconfiguration is demonstrated. A confirmed defect in one of
those areas would warrant a separate, bounded correction under existing
permissions. The omission alone neither identifies a fix nor rules out
restoration. Keep #185 on hold; no fallback or additional scan follows.

## Hosted proof is separate

**Rationale:** In [triage_sweep.py](../../tooling/ci/triage_sweep.py),
`LABELS_QUERY` requests event ID, time and label, not actor; `_label_locks`
returns times. The pre-check and snapshot likewise compare applicable times.
An incident check needs original identity evidence available to each reader
under its existing permissions, not an inference from these summaries.
If unavailable, report unverified. Never add raw identity fields to logs.

**Alternatives:** Counts or invented timestamps cannot reproduce which
instruction belongs to which round. The reported 82-page repository scan
proves neither full coverage nor affordability. A third reader is not a
repair under the current contract.
