# Data Model: Checkpoint code review

Nothing is stored. Every value is read from GitHub or Git when needed.

## CompletedReview

The latest Copilot review by `submitted_at` that meets every rule.

| Field | Rule |
| --- | --- |
| `author` | A login in `COPILOT_REVIEWERS` (`triage_sweep.py`) and account type `Bot` |
| `state` | `COMMENTED` or `APPROVED`; never `DISMISSED`, `CHANGES_REQUESTED` or `PENDING` |
| `body` | Doesn't report that Copilot encountered an error and was unable to review |
| `commit_id` | A full commit SHA |

A later review that fails any rule, such as an error, doesn't replace an
earlier `CompletedReview`.

## ChangeRequest

Copilot's latest review by `submitted_at` whose state is `APPROVED` or
`CHANGES_REQUESTED` (comments, errors, `DISMISSED` and `PENDING` are skipped).
If it is `CHANGES_REQUESTED`, the change request is outstanding and the result
is `review required`, whatever `CompletedReview` covers. A dismissed review
has state `DISMISSED`, so a dismissed change request or approval never counts.

While it is outstanding, its `commit_id` is the revision a repair is measured
against (`Repair`).

## Repair

Only while a `ChangeRequest` is outstanding, for either requester.

| Field | Rule |
| --- | --- |
| `reviewed` | The outstanding `ChangeRequest`'s `commit_id`; missing or not a full SHA means unproven |
| `proven` | FR-004's comparison of the live head against `reviewed` and `base` (ancestry included) succeeds and finds a material path |

Unchanged, ledger-only and unproven (missing, rewritten or uncomparable)
revisions are not `proven`.

## Coverage

| Field | Rule |
| --- | --- |
| `head` | The pull request's own head, also in the merge queue |
| `base` | The fetched tip of the base branch |
| `result` | `covered` or `review required`; any missing input, conflict, Git error, unproven ancestry or outstanding `ChangeRequest` is `review required` |
| `reviewed` | `CompletedReview.commit_id`, or empty |
| `reason` | First differing paths, or why the comparison failed |

`covered` needs `reviewed` to be an ancestor of `head`, no outstanding
`ChangeRequest`, and the head's tree to equal the clean merge of `reviewed`
and the merge base of `base` and `head`, except for `LedgerChange`. The spec's
*pending* result is `review required` with a pending request; it still fails.

## LedgerChange

The only difference allowed, and only in the pull request's one owning
`specs/<NNN>-<slug>/gates.md`.

| Field | Rule |
| --- | --- |
| `front_matter` | Same keys in the same order. Values may differ only for `clarify_rounds`, `analyze_passes`, `converge_passes`, `converge_gap_passes`, `review_rounds` and `updated` |
| `body` | Starts with the complete old body; every added line is a History entry (`HISTORY_ENTRY_RE` in `gates.py`) |

An added, deleted, renamed or mode-changed ledger is material.

## RequestBudget

| Field | Rule |
| --- | --- |
| `since` | Latest `ready_for_review` event, or the pull request's creation time |
| `count` | Copilot `review_requested` events after `since` by `github-actions[bot]`, plus 1 for the readiness request if the first Copilot request after `since` is by another account and the pull request has no `convert_to_draft` event |
| `limit` | 3 |

## GatesRefresh

Which SDD gates run a sweep reruns for a ready pull request, at most one.
Times come from the pull request's timeline.

| Field | While a `ChangeRequest` is outstanding | Otherwise |
| --- | --- | --- |
| `since` | The later of its submission and the latest dismissal of a Copilot approval | The later of the latest `CompletedReview` and the latest dismissal of a Copilot change request; none means no rerun |
| `run` | The newest candidate by `created_at`, if its latest attempt started before `since`; else none | The oldest candidate that failed or was cancelled and whose latest attempt started before `since` |

A candidate is a completed run on the current head that a `pull_request` or
`pull_request_review` event started, that belongs to the pull request, and
that ended in `success`, `failure` or `cancelled`. For a fork, belonging must
be proven ([plan item 13](plan.md#revision-4-spec-review-6465362733)); an
unproven run is neither rerun nor taken as the newest. While a change request
is outstanding, a `pull_request_review` run whose actor is Copilot isn't a
candidate either: GitHub usually holds it or runs no job, so it proves nothing.

A dismissal is a `review_dismissed` event whose `dismissed_review` names a
Copilot review and its earlier state.

## RoundChange

Only for a triage round (`--before` and `--after` given).

| Field | Rule |
| --- | --- |
| `before` | The round's starting head; missing means `unproven` |
| `after` | The commit the round pushed; must equal the live head, or `moved` |
| `material` | FR-004's comparison of `after` against `before` and `base` finds a path, or fails |

## FailedAttempt

A Copilot review of the live head that reports an error (`CompletedReview`'s
`body` rule), isn't dismissed, and whose latest earlier Copilot
`review_requested` event is by `github-actions[bot]`. It never counts as
coverage. A person's own request that fails doesn't stop an automatic one.

## RequestOutcome

One of `moved`, `unproven`, `draft`, `bookkeeping`, `pending`, `covered`,
`blocked`, `exhausted`, `attempted`, `requested`, `failed`, checked in that
order (`moved`, `unproven` and `bookkeeping` only with `RoundChange`; `moved`
also when the live head isn't the one CI recovery verified). `blocked` means a
`ChangeRequest` is outstanding and `Repair` isn't `proven`; `attempted` means
`FailedAttempt` holds. Both request, count and post nothing. Before `exhausted`
posts its notice and before `requested`, the evidence is read again and the
order rechecked. `exhausted` posts one notice per `RequestBudget.since`.
