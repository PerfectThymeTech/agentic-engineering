# Contract: `tooling/ci/code_review.py`

Types and rules are in [data-model.md](../data-model.md).

## Command

```text
python3 tooling/ci/code_review.py request --number <PR>
```

- Needs `GH_TOKEN` (the workflow token), `GITHUB_REPOSITORY` and full Git
  history with file contents.
- Reads the live pull request, reviews and timeline, and prints one line with
  the `RequestOutcome`.
- Re-reads the head immediately before requesting; if it moved, it stops and
  leaves the new head to the coverage check.
- Requests once with the GraphQL mutation in
  [research R4](../research.md#r4-how-to-request). An uncertain response is
  never retried in the same run.
- Exits 0 for every outcome except `failed`. The triage step reports `failed`
  as a warning, so it never blocks the rest of the finish job.

SDD gates and CI recovery import the same functions.

## SDD gates input

`COPILOT_REVIEWS` is the path of a JSON Lines file with every review of the
pull request (all pages). On a ready SDD pull request, a missing variable or
unreadable file fails with "Update the branch from the default branch."

## Messages

SDD gates, not covered:

> Copilot code review required: the last completed review covers `<sha7>`, and
> `<paths>` changed since. Re-request a review from Copilot; this check
> refreshes when it finishes.

With no completed review, the first part is "no completed Copilot review".
With a pending request, the last sentence is "A review is already requested;
this check refreshes when it finishes."

Budget notice, one comment by `github-actions[bot]` per ready cycle, with
`notify.py`'s marker format (kind `code-review-budget`), mentioning the
maintainers:

> Three automatic Copilot reviews ran since this pull request became ready, and
> the current head still needs one. Decide: re-request a review from Copilot, or
> leave the pull request unmerged.
