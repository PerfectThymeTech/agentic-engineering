# Data model: Controlled verification of the two locked review stages on #185

Design entities for the procedure. No record here holds event IDs, actor
IDs, logins, comment text, reference contents or digests (FR-016); those
exist only inside the run's memory and the reviewed digest file.

**Who implements what (Q12).** Entities marked *runtime* (Own start, Own
release, Gates-run effect, Overlap coverage, Stage observation, Run
authorization, Request ledger) are implemented and tested by the verification-round feature.
This feature defines them as review scope: task T002 cites each of their
fields as `Entity.field` in the procedure's review packet, so the
independent review (R1–R9) checks every field. The Post-run check is a
manual step that this feature defines; T002 cites its fields as well.
Evidence sets and the Review report are documents of this feature.

## Evidence sets (FR-003)

| Set | Contents | Source | Mutability |
| --- | --- | --- | --- |
| P Pinned incident set | 19 `labeled sdd:review-triage` starts and 7 reply boundaries of `185-replay-v1`, per view | #257's reviewed aggregate digests only | Frozen; a change needs a new reviewed digest version |
| H Historical observations | Sweep run 50268672513 (reader `beb46bd`) and gate rerun 50267688441 (reader `2d6a099`) | #241's records | Immutable; never re-read, re-keyed or repaired |
| R Own lock events | One own start, one own release | Bound at run time (FR-005, FR-007) | Exists per run; never enters P or H |

Rule: every comparison and tally names its set. R is reported on its own
lines and never counts toward `n/19` or `n/7`.

## Own start (R.start), runtime

| Field | Rule |
| --- | --- |
| action, label | `labeled`, `sdd:review-triage` |
| time | After the cut-off; inside the lock step's recorded interval; no other label event in the same second |
| actor | The workflow bot's stable actor ID (never a login) |
| presence | Absent in V2; present with the same identity in REST and GraphQL views of the stage |
| state | `bound` or `unbound` (zero, several, foreign, tied or cross-view-mismatched candidates) |

## Own release (R.release), runtime

| Field | Rule |
| --- | --- |
| action, label | `unlabeled`, `sdd:review-triage` |
| actor | Same bot actor ID as R.start |
| time | After both stage reads |
| confirmation | V4 read shows exactly one such event and the label absent |
| state | `confirmed` or `unconfirmed` (then FR-012 cleanup) |

## Gates-run effect, runtime (FR-009, FR-009a, Q19)

| Field | Rule |
| --- | --- |
| kind | `label added`, `label removed` (a phase label or `sdd:needs-input`) or `status-block edit` (difference only between the `sdd-status` markers) |
| target | #185, or the linked issue (labels only) |
| gates run | Exactly one related gates run, by run ID, whose recorded job interval (in the window) or run interval (post-run check) contains the change |
| overlap | No other bot-writing run overlaps that interval; candidates are V1's lists of runs not completed (a bot-writing run among them counts as overlapping) and runs created since V1 started; uncertain V1 coverage refuses before the window (Q24), so inside it only a V3 or V4 run list that needs a second page fails attribution (Q22) |
| multiplicity | At most one add or remove per label and target, and one status-block edit, per related gates run |
| state | `attributed` (counted, run continues) or `unattributed` (`unexpected write`) |
| classified by | V3 or V4 for changes in the window; the post-run check for changes after V4 and on the linked issue (Q20, Q23) |

Never part of P, H or R; never counted in the request caps. Comments and
review requests are never gates-run effects.

## Overlap coverage (V1), runtime (FR-009a, Q22)

| Field | Rule |
| --- | --- |
| lists | Five repository-wide lists of runs not completed, one per status, in the order `requested`, `pending`, `waiting`, `queued`, `in_progress`; one page each |
| state | `certain` only if every list fits one page and no bot-writing run appears twice or with conflicting statuses, and an independently reviewed method rules out runs missing every list; otherwise `uncertain` |

Separate lists are never an atomic snapshot. While coverage is
`uncertain`, the run refuses at V1 before any write (`overlap coverage
uncertain`, Q24); it never enters the window with uncertain coverage.
Until the independent review accepts a method, `state` is always
`uncertain`, so every run refuses (FR-017 blocker).

## Post-run check, manual (FR-012a, Q20, Q23)

Made by the authorizing maintainer after the run; not runtime code. The
verification-round feature supplies the checklist.

| Field | Rule |
| --- | --- |
| start | After the release job and every related gates run have finished; read (1) is the only confirmation that counts |
| reads | At most five, one page each: runs created since V1 started; #185's timeline, description edit history and record; the linked issue's timeline |
| state | `complete` (all reads on one page, every related run finished, #185's window matches V3 and V4) or `incomplete` |
| result | Unexpected writes after the window and on the linked issue, each none or a category; counts of attributed effects; other actors' changes as a count |
| report approval | Blocked unless `complete` with no unexpected effect |

## Stage observation, runtime

Key: stage (`locked snapshot` or `publication`), reader revision, live
head, read interval, run, attempt (always 1).

| Field | Values |
| --- | --- |
| outcome | One of #257's fixed set; Level 2 reasons `own lock unbound`, `release unconfirmed`, `unexpected write`, `competing actor`, `opening unverified`; refusal reasons (no stage result) include `overlap coverage uncertain` (Q24) |
| per view | pages, events, starts `n/19`, boundaries `n/7`, sources read or skipped |
| own start | bound or unbound |
| release | confirmed or unconfirmed |
| unexpected writes | none or a category |
| gates-run effects (run level) | counts of labels added, labels removed and status-block edits in the window; effects after V4 and on the linked issue come from the post-run check |

Level 2 evidence for a stage = outcome `agree` in both views AND own start
bound AND release confirmed. Nothing else counts.

## Run authorization, runtime

A single-use, unedited maintainer comment ([contract](contracts/authorization.md))
on a tracking issue of this repository named in the dispatch input, never
on #185 or any pull request (Q11). It names the trusted triage workflow's
next `run_number`; it validates only for the run whose own `run_number`
equals it, with attempt 1.

| Field | Rule |
| --- | --- |
| location | The tracking issue named in the dispatch input; never #185 or a pull request |
| run number | The trusted triage workflow's next `run_number`, written before dispatch |
| effects | Equal to FR-009 item for item, including the gates-run effects |
| state | `absent` → `valid` → `consumed` (by the run it names); `edited`, `ambiguous` or `mismatched` refuse the run |

A consumed authorization never validates another run or attempt.

## Request ledger (per run), runtime

| Counter | Scope | Limit |
| --- | --- | --- |
| verification requests | run | 120, with fixed-phase reserves |
| verification requests | stage | 60 |
| timeline pages | stage and view | 20 |
| phase allowance | V0 3, V1 9, V2 7, V3 10, V4 11 (40 in total; stages share 80) | as listed |

Carried between the run's jobs only through job outputs of the same run
(counts, never identities); never written as artifacts or caches.

## Review report

| Field | Rule |
| --- | --- |
| design revision | Full commit SHA of this directory reviewed |
| #257 revision | Merged commit on the default branch (Q9) |
| reviewers | Review agent and its model family; spec-conformance reviewer; author's model family |
| verdicts | Pass or fail with reasons for each of R1–R9, including the publication-reader verdict under R4 |
| blockers | Each with an owner |
| state | `draft` → `submitted` → `approved` or `returned`; becomes `stale` on any change to the design or a reused #257 part |
