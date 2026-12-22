# Contract: `tooling/ci/code_review.py`

Types and rules are in [data-model.md](../data-model.md).

## Command

```text
python3 tooling/ci/code_review.py request --number <PR> [--before <SHA> --after <SHA>]
```

- Triage's `request_review` job passes the round's starting head and pushed
  commit; CI recovery passes neither, but binds its request and the budget
  notice to the head it verified (`verified`), and refuses `moved`. Both run
  in the Actions concurrency group `sdd-code-review-pr-<PR>` (`cancel-in-progress: false`, `queue: max`).

- Needs `GH_TOKEN` (the workflow token), `GITHUB_REPOSITORY` and full Git
  history with file contents. The budget notice mentions the people in
  `SDD_MAINTAINERS`, or else in `.github/CODEOWNERS`, as `notify.py` does.
- Reads the live pull request, reviews and timeline, and prints one line with
  the `RequestOutcome`.
- Re-reads the pull request, timeline, requested reviewers and reviews
  immediately before posting the notice or requesting, and follows the fresh
  outcome; if the head moved, it stops and leaves the new head to the
  coverage check.
- Requests once with the GraphQL mutation in
  [research R4](../research.md#r4-how-to-request). An uncertain response is
  never retried in the same run.
- Exits 0 for every outcome except `failed` (`moved`, `unproven`,
  `bookkeeping`, `blocked` and `attempted` included). The triage step reports `failed`
  as a warning, so it never blocks the rest of the finish job.
- While Copilot's change request is outstanding, prints `blocked` and writes
  nothing unless the head proves a material repair since that request's
  commit (data model `Repair`). CI recovery treats `blocked` like any other
  outcome that requested nothing.
- Prints `attempted` and writes nothing if an automatic request already led
  to a failed review of the live head. Nothing counts as coverage, so SDD
  gates stays red. CI recovery keeps waiting for a review until its deadline,
  then tells the maintainers once. A person's own request, or a new material
  head, gets a review as usual.

SDD gates and CI recovery import the same functions.

## Readiness guard

A `safe-outputs.steps` script in `.github/workflows/sdd-spec-review.md`, after
threat detection and before the outputs are written. It changes only the
detected output file, and only its `add_reviewer` items.

| Live state | `add_reviewer` proposal |
| --- | --- |
| No Copilot request pending and no Copilot review | Kept |
| A Copilot request is pending | Removed |
| Any Copilot review exists, also a failed or dismissed one | Removed |
| Requested reviewers or reviews can't be read | Removed, with a warning |

Without a proposal it reads and changes nothing. Copilot's logins are
`COPILOT_REVIEWERS` in `tooling/ci/triage_sweep.py`. It never fails because of
a GitHub read, so the spec review is still published.

## SDD gates input

`COPILOT_REVIEWS` is the path of a JSON Lines file with every review of the
pull request (all pages). On a ready SDD pull request, a missing variable or
unreadable file fails with "Update the branch from the default branch."

## Messages

SDD gates, not covered:

> Copilot code review required: the last completed review covers `<sha7>`, and
> `<paths>` changed since. Re-request a review from Copilot unless one is
> already running; this check refreshes when it finishes.

With no completed review, the first part is "no completed Copilot review".
With an outstanding change request, it is "a Copilot review requests changes;
it blocks until Copilot approves or a person dismisses it". The
message is the same while a review is running, because SDD gates doesn't read
review requests.

Budget notice, one comment by `github-actions[bot]` per ready cycle, with
`notify.py`'s marker format (kind `code-review-budget`), mentioning the
maintainers:

> Three automatic Copilot reviews ran since this pull request became ready, and
> the current head still needs one. Decide: re-request a review from Copilot, or
> leave the pull request unmerged.
