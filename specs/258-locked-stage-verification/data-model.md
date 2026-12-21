# Data model: Controlled verification of the two locked review stages on #185

Design entities for the procedure. No record here holds event IDs, actor
IDs, logins, comment text, reference contents or digests (FR-016); those
exist only inside the run's memory and the reviewed digest file.

**Who implements what (Q12).** Entities marked *runtime* (Own start, Own
release, Gates-run effect, Stage observation, Run authorization, Request
ledger) are implemented and tested by the verification-round feature.
This feature defines them as review scope: task T002 cites each of their
fields as `Entity.field` in the procedure's review packet, so the
independent review (R1–R9) checks every field. Evidence sets and the
Review report are documents of this feature.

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
| gates run | Exactly one FR-009 gates run, by run ID, whose recorded job interval contains the change |
| overlap | No other bot-writing run queued or in progress in that interval |
| multiplicity | At most one add or remove per label and one status-block edit per gates run |
| state | `attributed` (counted, run continues) or `unattributed` (`unexpected write`) |
| unobserved | The linked issue's label sync and the release's gates run (after V4): `not observed` |

Never part of P, H or R; never counted in the request caps. Comments and
review requests are never gates-run effects.

## Stage observation, runtime

Key: stage (`locked snapshot` or `publication`), reader revision, live
head, read interval, run, attempt (always 1).

| Field | Values |
| --- | --- |
| outcome | One of #257's fixed set; Level 2 reasons `own lock unbound`, `release unconfirmed`, `unexpected write`, `competing actor` |
| per view | pages, events, starts `n/19`, boundaries `n/7`, sources read or skipped |
| own start | bound or unbound |
| release | confirmed or unconfirmed |
| unexpected writes | none or a category |
| gates-run effects (run level) | counts of labels added, labels removed and status-block edits in the window; `not observed` for the linked issue and the release's gates run |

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
| phase allowance | V0 3, V1 7, V2 7, V3 10, V4 11 (38 in total; stages share 82) | as listed |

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
