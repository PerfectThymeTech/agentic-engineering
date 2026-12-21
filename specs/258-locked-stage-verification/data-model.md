# Data model: Controlled verification of the two locked review stages on #185

Design entities for the procedure. No record here holds event IDs, actor
IDs, logins, comment text, reference contents or digests (FR-016); those
exist only inside the run's memory and the reviewed digest file.

## Evidence sets (FR-003)

| Set | Contents | Source | Mutability |
| --- | --- | --- | --- |
| P Pinned incident set | 19 `labeled sdd:review-triage` starts and 7 reply boundaries of `185-replay-v1`, per view | #257's reviewed aggregate digests only | Frozen; a change needs a new reviewed digest version |
| H Historical observations | Sweep run 50268672513 (reader `beb46bd`) and gate rerun 50267688441 (reader `2d6a099`) | #241's records | Immutable; never re-read, re-keyed or repaired |
| R Own lock events | One own start, one own release | Bound at run time (FR-005, FR-007) | Exists per run; never enters P or H |

Rule: every comparison and tally names its set. R is reported on its own
lines and never counts toward `n/19` or `n/7`.

## Own start (R.start)

| Field | Rule |
| --- | --- |
| action, label | `labeled`, `sdd:review-triage` |
| time | After the cut-off; inside the lock step's recorded interval; no other label event in the same second |
| actor | The workflow bot's stable actor ID (never a login) |
| presence | Absent in V2; present with the same identity in REST and GraphQL views of the stage |
| state | `bound` or `unbound` (zero, several, foreign, tied or cross-view-mismatched candidates) |

## Own release (R.release)

| Field | Rule |
| --- | --- |
| action, label | `unlabeled`, `sdd:review-triage` |
| actor | Same bot actor ID as R.start |
| time | After both stage reads |
| confirmation | V4 read shows exactly one such event and the label absent |
| state | `confirmed` or `unconfirmed` (then FR-012 cleanup) |

## Stage observation

Key: stage (`locked snapshot` or `publication`), reader revision, live
head, read interval, run, attempt (always 1).

| Field | Values |
| --- | --- |
| outcome | One of #257's fixed set; Level 2 reasons `own lock unbound`, `release unconfirmed`, `unexpected write`, `competing actor` |
| per view | pages, events, starts `n/19`, boundaries `n/7`, sources read or skipped |
| own start | bound or unbound |
| release | confirmed or unconfirmed |
| unexpected writes | none or a category |

Level 2 evidence for a stage = outcome `agree` in both views AND own start
bound AND release confirmed. Nothing else counts.

## Run authorization

A single-use, unedited maintainer comment ([contract](contracts/authorization.md)).
States: `absent` → `valid` → `consumed` (by the run it names). `edited`,
`ambiguous` or `mismatched` refuse the run. A consumed authorization never
validates another run or attempt.

## Request ledger (per run)

| Counter | Scope | Limit |
| --- | --- | --- |
| verification requests | run | 120, with fixed-phase reserves |
| verification requests | stage | 60 |
| timeline pages | stage and view | 20 |
| phase allowance | V0 3, V1 7, V2 6, V3 5, V4 6 | as listed |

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
