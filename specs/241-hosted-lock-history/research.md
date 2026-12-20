# Hosted lock history: evidence and limits

## Diagnose the original reads first

**Decision:** Compare the selected code, effective access and page traversal
for each observation, not just the PR head. Use the [two job records](spec.md#evidence-at-pr-185-head-e4da6d6a27fd785ac900f8a6c038a26613ab2869)
as separate observations. Both found 12 versus 19 starts, but the gate ran
`2d6a099` and the sweep `beb46bd`; the 650 and 649 timeline totals are
not interchangeable. Neither job identifies the missing events in its log.

**Rationale:** At trusted baseline `332def3`, gates and sweep use
`github.token` with different issue permissions. The triage pre-check
declares pull-request read access, while the lock job declares issue and
pull-request write access. See [gates](../../.github/workflows/sdd-gates.yml),
[sweep](../../.github/workflows/sdd-triage-sweep.yml) and
[triage](../../.github/workflows/sdd-review-triage.md). This is not proof
of historical access or a token-related cause. Compare observed visibility
without exchanging credentials. Missing evidence stays unknown.

**Alternatives:** A clean page end cannot exclude omissions. A different
account's later success cannot verify any hosted observation.

## Keep incident evidence separate

**Decision:** Use the [revised Q3 reference rule](spec.md#session-2026-12-20).
The two cited event links and one reply anchor the replay but cannot supply
all 19 starts and seven boundaries. Automated comparison with authenticated
originals and the archived replay, followed by independent agent review,
is being handled privately. No result or approval is assumed here.

**Rationale:** A maintainer can sign off on one exact sanitized report
without manually inspecting every source record. A digest identifies the
reviewed input, not its accuracy. Self-review or reusing approval after an
evidence change would leave the reconstruction unchecked. Q7 still stops T001.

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
