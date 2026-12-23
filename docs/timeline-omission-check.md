# Check whether the #185 timeline omits review starts in order

Hosted SDD gates counted 12 review starts in #185's REST timeline and 19 in
its GraphQL label history. Counts can't show whether starts are missing,
reordered or substituted. This check answers one question for
[#241 FR-004](../specs/241-hosted-lock-history/spec.md): is the timeline an
exact, strictly shorter, ordered subsequence of the label history for the
same review starts?

A review start is one addition of the `sdd:review-triage` label to #185 by
GitHub Actions' bot, matched by its account ID. Starts are compared one for
one by repository, pull request, event ID, actor ID, action, label, UTC time
and order. A login, a count or a time alone never identifies anything.

> **Status: the hosted run is blocked (FR-010).** The workflow must not be
> dispatched, and no run's result counts until a separate human decision
> lifts the block. The job condition and the script's checks are code from
> the dispatched ref, and no trusted entry point binds the workflow
> definition and the script to reviewed default-branch code before the job
> token is used, so the workflow stays unchanged and unused.
>
> The run also stays outstanding. Merging the check doesn't run it, amend
> the #185 hold or authorize a read. The steps below are a later maintainer
> action, for after the block is lifted.

The design is in [specs/278-timeline-omission-check](../specs/278-timeline-omission-check/spec.md).
The code is `tooling/ci/timeline_omission.py`, and the workflow is
`.github/workflows/timeline-omission-check.yml`.

## Try it offline

The tests run every comparison, stop and limit against a fake GitHub. They
need no network or credentials:

```sh
python3 -m unittest tooling.tests.test_timeline_omission -v
```

## Run it once on GitHub

Don't follow these steps while the hosted run is blocked (see *Status*
above). They describe the single run for after a separate human decision
lifts the block.

Only a listed maintainer can authorize the run: someone in the
`SDD_MAINTAINERS` variable (or, without it, `.github/CODEOWNERS`) with
`write`, `maintain` or `admin` access. Each authorization allows exactly one
run.

1. **Amend the hold.** Post a comment on #185 that amends the hold for this
   one run. The check needs a link to that comment but doesn't judge its
   wording: the maintainer who writes the authorization confirms it.
2. **Collect the values.**
   - `head`: #185's current head commit,
     `gh pr view 185 --json headRefOid --jq .headRefOid`.
   - `revision`: the default branch's current commit, which the run will
     use, `gh api repos/PerfectThymeTech/agentic-engineering/commits/main --jq .sha`.
   - `run_number`: the number the next run of this workflow will get. Run
     numbers count up by one per workflow, starting at 1. Take the latest
     number from
     `gh run list --workflow timeline-omission-check.yml --limit 1 --json number --jq '.[0].number'`
     and add 1 (use 1 if there are no runs yet). If anyone dispatches the
     workflow before you, your number no longer matches and the run stops.
   - `hold_amendment`: the link to the comment from step 1, in the form
     `https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-<id>`.
3. **Post the authorization** as a new comment on #185, after the hold
   amendment. It must contain exactly one block like this, with each key
   once, one per line:

   ````text
   ```timeline-omission-authorization
   repository: PerfectThymeTech/agentic-engineering
   pull_request: 185
   head: <40-hex head SHA of #185>
   workflow: .github/workflows/timeline-omission-check.yml
   revision: <40-hex default-branch commit>
   run_number: <the next run number>
   hold_amendment: https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-<id>
   ```
   ````

   Don't edit the comment. An edited comment, even for a typo, can't
   authorize a run: post a new one instead.
4. **Dispatch the workflow** from the default branch with the
   authorization comment's ID (the number after `#issuecomment-` in its
   link), either from *Actions → Timeline omission check → Run workflow* or
   with:

   ```sh
   gh workflow run timeline-omission-check.yml --ref main -f authorization=<comment ID>
   ```

   Don't re-run it. Only the first attempt runs, and a run that stopped has
   used up its authorization. Another run needs a new hold amendment and a
   new authorization.

The [authorization contract](../specs/278-timeline-omission-check/contracts/authorization.md)
lists every rule the run checks.

## What the run does

The workflow runs only by hand, from the default branch, on its first
attempt. Its token can only read actions, contents, issues and pull
requests, and it writes nothing: no comments, labels, artifacts or caches.
The run:

1. Checks the branch, the attempt and the repository.
2. Verifies the authorization, before it reads any history.
3. Reads #185's head, which must equal the authorized head.
4. Reads the REST timeline and the GraphQL label history completely, twice,
   checking the head before, between and after the two passes.
5. Requires both passes of each source to be identical, then compares the
   sources.

It stops rather than raise any of these limits:

| Limit | Value |
| --- | --- |
| Pages per read | 10 |
| History requests, including head checks | 40 |
| Requests in total | 60 |
| Time for reading history | 3 minutes |
| Time for the whole job | 5 minutes |
| Remaining allowance kept for each API | 50% |

## Read the result

The run prints exactly one line, to the log and the job summary. It never
prints history, IDs, logins, URLs or tokens. Exit code 0 means classified;
1 means stopped.

| Line | Meaning |
| --- | --- |
| `classification=ordered-omission timeline=<n> history=<m> omission=internal` | The timeline keeps the label history's order but lacks some starts; a kept start follows every missing one. |
| `classification=ordered-omission timeline=<n> history=<m> omission=end` | The timeline lacks only the last starts. |
| `classification=ordered-omission timeline=<n> history=<m> omission=both` | Starts are missing inside and at the end. |
| `classification=agreement timeline=<n> history=<n>` | Both sources have the same starts in the same order. It doesn't explain or cancel the earlier disagreement. |
| `classification=not-ordered-omission timeline=<n> history=<m>` | Anything else: a start the label history lacks, a substituted start, or a difference in any compared property. |

For example, `A C` against `A B C` is an internal omission, `A B` against
`A B C` is an omission at the end, and `A D` against `A B C` isn't an
ordered omission. A reordered timeline such as `C A` has times that go
backwards, so it stops with `ambiguous_order` instead.

A stop has no classification and no counts:

| Line | Why the run stopped |
| --- | --- |
| `stopped=not_default_branch` | It isn't running from the default branch. |
| `stopped=not_first_attempt` | It's a re-run. |
| `stopped=wrong_repository` | It isn't running in the target repository. |
| `stopped=authorization_missing` | No authorization ID, an ID that isn't 1 to 20 digits, or a comment that can't be read. |
| `stopped=authorization_mismatch` | The authorization breaks a rule, or its head isn't #185's live head. |
| `stopped=source_unavailable` | A history or head request failed or returned invalid data. |
| `stopped=incomplete_read` | A read couldn't prove it reached its last page. |
| `stopped=repeated_page` | A page, cursor or event repeated. |
| `stopped=invalid_event` | A start lacks a required field, or one is malformed. |
| `stopped=untrusted_actor` | A start wasn't made by GitHub Actions' bot. |
| `stopped=no_starts` | A source has no review starts. |
| `stopped=ambiguous_order` | Starts in one source share a second or go backwards. |
| `stopped=head_changed` | #185's head changed, or differs from the authorized head. |
| `stopped=passes_differ` | The two passes of one source weren't identical. |
| `stopped=page_limit` | A read would need more than 10 pages. |
| `stopped=request_limit` | The next request would exceed 40 history requests or 60 in total. |
| `stopped=time_limit` | The history or job deadline was reached. |
| `stopped=rate_reserve` | An API's remaining allowance fell below 50%. |
| `stopped=internal_error` | Anything else went wrong. |

## What the result doesn't decide

No outcome changes a gate, updates a pull request, takes a triage lock,
releases or amends the #185 hold, or authorizes another read. In particular,
the result doesn't:

- establish equivalence for the five stages of #241;
- change how existing readers select or trust history;
- show why the sources differ, or that GitHub has a fixed cutoff.

These remain for human review:

- **Whether the omission is reproducible.** One run is one observation at
  one head. Repeating it needs a new hold amendment and authorization.
- **Whether the corrections #241 allows have been ruled out.** The check
  compares the two sources as they are; it doesn't apply or exclude any
  correction.
- **What to do next.** Comparing a third source, or changing the history
  policy, needs a separate decision.
