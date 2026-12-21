# Contract: one Level 2 verification run

The procedure for one future run. It is **proposed and unverified** and
authorizes nothing. A run needs every approval in
[FR-017](../spec.md#functional-requirements), an implemented and merged
verification-round feature, and a written authorization
([authorization.md](authorization.md)). Caps and deadlines are in
[Cap accounting](../spec.md#cap-accounting-q6).

## Roles

| Role | Who | Does |
| --- | --- | --- |
| Authorizing maintainer | A repository maintainer | Writes the authorization, dispatches the run, watches it, cancels on any stop, performs FR-012 cleanup |
| Workflow bot | The trusted triage workflow's token | The only writer during the run, through the unchanged lock and release steps |
| Agents | None | No agent runs in verification mode; no agent performs cleanup |

## Sequence

| # | Job | Phase | Effect on #185 | On failure |
| --- | --- | --- | --- | --- |
| 1 | Lock | V0 run binding | none | refuse, no write |
| 2 | Lock | V1 authorization and preconditions (FR-004, FR-013) | none | refuse, no write |
| 3 | Lock | V2 pre-read | none | refuse, no write |
| 4 | Lock | Unchanged opening step: own lock start, one SDD gates dispatch and wait | own start; one gates run | release runs |
| 5 | Lock | S1 locked snapshot stage, own-start binding (FR-005, FR-006) | none | stage `stopped`; release runs |
| 6 | Publication reader | V3 hand-off check | none | run stops; release runs |
| 7 | Publication reader | S2 publication stage, own-start re-binding | none | stage `stopped`; release runs |
| 8 | Release | Unchanged label removal, first | own release | cleanup (FR-012) |
| 9 | Release | V4 release confirmation (FR-007) | none | `release unconfirmed`; cleanup |
| 10 | Release | At most one SDD gates rerun or dispatch | one gates run | warning only |

Verification mode skips the agent, activation, threat detection, safe
outputs, held-run approval, CI dispatch, the spec-conformance restart and
the failure comment (FR-009, FR-010). Whether step 7 is the publication
stage is decided by the independent review (R4); otherwise publication
stays unverified (FR-002).

## Stop conditions

Any of these stops the run. The run releases, reports the fixed reason and
is never retried under the same authorization (FR-011).

| Condition | Reported as |
| --- | --- |
| Own start not unique, foreign, tied or cross-view mismatched | `own lock unbound` |
| Release not confirmed | `release unconfirmed` |
| Any change on #185 outside FR-009 (head move, comment, label, review) | `unexpected write` |
| A person or another workflow acts on #185 during the window | `competing actor` |
| Missing or partial records, repeated cursor, drift | #257's fault outcome |
| Request, page, time or rate-limit cap | `stage request cap`, `page cap`, `stage time cap`, `run request cap`, `rate limit reserve` |
| Binding read error or GitHub incident | `visibility uncertain` |
| Attempt above 1, unsupported isolation, scope drift | refused or stopped with that reason |

## Abort and cleanup (FR-012)

1. On any stop, the authorizing maintainer cancels the run if it is still
   active. The release job still runs (`always()`).
2. If V4 didn't confirm the release, the maintainer, with their own
   credentials, removes `sdd:review-triage` from #185 once and confirms by
   read (labels, both views' tail, PR head).
3. The maintainer may rerun the SDD gates check once on the unchanged head.
4. Nothing else: no retry, no new lock, no agent, no publication, no change
   to the reference, digests or set H. A new run needs a new authorization.

## Output

Only the sanitized per-stage log lines of FR-016, plus run-level lines for
own start, release and unexpected writes. No artifacts, caches or outputs
used elsewhere. The maintainer copies these lines into a run report that
needs its own approval (FR-017).
