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
| Authorizing maintainer | A repository maintainer | Writes the authorization, dispatches the run, watches it, cancels on any stop, performs FR-012 cleanup and the FR-012a post-run check |
| Workflow bot | The trusted triage workflow's token | The only writer during the run, through the unchanged lock and release steps and the FR-009 gates runs they start (same bot identity; FR-009a attributes their writes) |
| Agents | None | No agent runs in verification mode; no agent performs cleanup |

## Sequence

| # | Job | Phase | Effect on #185 | On failure |
| --- | --- | --- | --- | --- |
| 1 | Lock | V0 run binding | none | refuse, no write |
| 2 | Lock | V1 authorization, preconditions (FR-004, FR-013) and the five status lists of runs not completed (FR-009a, Q22) | none | refuse, no write |
| 3 | Lock | V2 pre-read | none | refuse, no write |
| 4 | Lock | Unchanged opening step: own lock start, one SDD gates dispatch and wait | own start; one gates run and its gates-run effects (label sync, status-block refresh) | release runs |
| 5 | Lock | S1 locked snapshot stage, own-start binding (FR-005, FR-006); skipped when the opening is unverified | none | stage `stopped`; release runs |
| 6 | Publication reader | V3 hand-off check and FR-009a attribution of every bot change since V2; runs even when the opening is unverified | none | run stops; release runs |
| 7 | Publication reader | S2 publication stage, own-start re-binding; skipped when the opening is unverified | none | stage `stopped`; release runs |
| 8 | Release | Unchanged label removal, first | own release | cleanup (FR-012) |
| 9 | Release | V4 release confirmation (FR-007) and FR-009a attribution since V3 | none | `release unconfirmed` or `unexpected write`; cleanup if unconfirmed |
| 10 | Release | At most one SDD gates rerun or dispatch | one gates run; its effects after V4 are classified in step 11 | warning only |
| 11 | Maintainer, after the run | Post-run check (FR-012a): after the release job and every related gates run have finished, at most five single-page reads, no write | none | `incomplete` or an unexpected effect blocks approval of the run report |

Verification mode skips the agent, activation, threat detection, safe
outputs, held-run approval, CI dispatch, the spec-conformance restart and
the failure comment (FR-009, FR-010). Whether step 7 is the publication
stage is decided by the independent review (R4); otherwise publication
stays unverified (FR-002).

## Stop conditions

Any of these stops the run. The run releases, reports the fixed reason and
is never retried under the same authorization (FR-011).

An event on #185 after the cut-off that is neither the own start nor the
own release gets exactly one outcome, the first that applies (Q10). The
run window runs from the start of V2 to the end of V4.

| # | Condition | Reported as |
| --- | --- | --- |
| 1 | Before the window and not named in the authorization | refused before any write |
| 2 | By the workflow bot and not a gates-run effect attributed under FR-009a: head move, any comment or notice, any review request, any other label, a description edit outside the `sdd-status` markers, or a phase, `sdd:needs-input` or status-block change that can't be attributed | `unexpected write` |
| 3 | By any other actor inside the window | `competing actor` |

Extra or mismatched `sdd:review-triage` events by the bot stay under the
binding rules below. `observation changed` is reported only when P itself
differs from the reviewed digests.

| Condition | Reported as |
| --- | --- |
| Opening step didn't verify its gates run (still queued or running after 240 s, cancelled, or unreadable) | `opening unverified` for both stages; S1 and S2 don't run (Q21) |
| Own start not unique, foreign, tied or cross-view mismatched | `own lock unbound` |
| Release not confirmed | `release unconfirmed` |
| Missing or partial records, repeated cursor, drift | #257's fault outcome |
| Request, page, time or rate-limit cap | `stage request cap`, `page cap`, `stage time cap`, `run request cap`, `rate limit reserve` |
| Binding read error or GitHub incident | `visibility uncertain` |
| V1 overlap coverage uncertain: a V1 list needs a second page, a bot-writing run appears in two lists or with conflicting statuses, or no reviewed method rules out runs missing every list | refused before any write (`overlap coverage uncertain`, Q24); distinct from an `unexpected write` found after V1 |
| Attempt above 1, unsupported isolation, scope drift | refused or stopped with that reason |

## Abort and cleanup (FR-012)

1. On any stop, the authorizing maintainer cancels the run if it is still
   active. The release job still runs (`always()`).
2. If V4 didn't confirm the release, the maintainer, with their own
   credentials, removes `sdd:review-triage` from #185 once and confirms by
   read (labels, both views' tail, PR head).
3. The maintainer may rerun the SDD gates check once on the unchanged head;
   that rerun is a related gates run.
4. After every run, cleanup or not, the maintainer makes the post-run
   check (step 11) once all related gates runs have finished.
5. Nothing else: no retry, no new lock, no agent, no publication, no change
   to the reference, digests or set H. A new run needs a new authorization.

## Output

Only the sanitized per-stage log lines of FR-016, plus run-level lines for
own start, release, unexpected writes and gates-run effect counts in the
window. No artifacts, caches or outputs used elsewhere. The maintainer
copies these lines into a run report, adds the post-run check's state and
result (FR-012a, FR-016), and asks for its own approval (FR-017), which an
`incomplete` check or any unexpected effect blocks.

The separate future approvals and the open blockers, each with its owner,
are listed in [blockers.md](../blockers.md) (FR-017).
