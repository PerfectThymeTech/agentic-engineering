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

## Coverage

| Field | Rule |
| --- | --- |
| `head` | The pull request's own head, also in the merge queue |
| `base` | The fetched tip of the base branch |
| `result` | `covered` or `review required`; any missing input, conflict or Git error is `review required` |
| `reviewed` | `CompletedReview.commit_id`, or empty |
| `reason` | First differing paths, or why the comparison failed |

`covered` needs the head's tree to equal the clean merge of `reviewed` and the
merge base of `base` and `head`, except for `LedgerChange`. The spec's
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

## RequestOutcome

One of `draft`, `pending`, `covered`, `exhausted`, `requested`, `failed`,
checked in that order. `exhausted` posts one notice per `RequestBudget.since`.
