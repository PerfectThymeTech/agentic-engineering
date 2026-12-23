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
2. Reads both APIs' remaining allowances with one `GET /rate_limit`. It
   counts toward the 60 requests in total but isn't a history request.
3. Verifies the authorization, before it reads any history.
4. Reads #185's head, which must equal the authorized head.
5. Reads the REST timeline and the GraphQL label history completely, twice,
   in this order, sampling #185's head over REST around every read:

   ```text
   head₀ → timeline → head₁ → label history → head₂ → timeline → head₃ → label history → head₄
   ```

6. Requires both passes of each source to be identical, then compares the
   sources.

**Head stability is sampled, not continuous.** Every sample, head₀ to
head₄, must equal the authorized head, and so must the head each GraphQL
page reports. A sample that differs, is missing or can't be read stops the
run with `head_changed` or `source_unavailable`. But a change and return
between two samples can go undetected, and a REST timeline page carries no
revision of its own, so the timeline's pages can't show which head they
were read at.

**Repeated pages.** Within one read, a nonempty page with the same content
as an earlier page of the same read stops the run with `repeated_page`,
even when its events have no IDs. Each page is checked as soon as it
arrives, before the next page is requested, so a repeat stops the read
without any later page being fetched. Pages are compared by a SHA-256 hash of
their JSON with sorted keys. A repeated cursor, a link that goes back, or
an event ID seen twice in one read stops it too. Unrelated events without
IDs aren't rejected for that alone. The second pass starts a fresh
comparison, because it re-reads the same pages on purpose.

**Reserve checks.** After the `GET /rate_limit` read, each request to
either API is charged 1. Before each request, the run refuses to send it unless the last reported remaining
allowance minus 1 still keeps at least 50% of that API's limit; an unknown
allowance counts as not keeping it. After each response, an allowance below
50% of the limit stops the run, the last response included, and so does a
successful GraphQL response that doesn't report a cost of 0 or 1. Every allowance a
response reports is checked, whatever its status, the `GET /rate_limit` read
included: its rate headers (for the API of the request; the `GET /rate_limit`
read counts as REST), a GraphQL `rateLimit` in its body, with or without
`errors`, and the `resources` of the `GET /rate_limit` read. A body that is
too large or isn't JSON still has its headers checked. An allowance counts
when both numbers are whole, the remaining one is between 0 and the limit,
and the limit is at least 1. Any one below 50% stops the run with
`rate_reserve` before a failure is reported, and no further request is sent.
Next, a GraphQL body within the size limit that is valid JSON and reports a
whole-number `rateLimit` cost above 1 stops the run with `rate_reserve`,
whatever its status, with or without `errors`, and even when the response
reports no allowance; it's checked before a failure or a missing allowance is
reported. Any other cost changes nothing at that point. When one response reports two allowances for an API, the more cautious one
decides the next request. Another job that uses the same allowance during
the run shows up in the next response.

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
| `stopped=source_unavailable` | A history or head request failed, returned a body that is too large or invalid data, or lacked its required allowance, and no allowance its response reported, in its headers or body, was below 50%, and no GraphQL cost it reported was a whole number above 1. |
| `stopped=incomplete_read` | A read couldn't prove it reached its last page. |
| `stopped=repeated_page` | A page's content, a cursor or an event repeated within one read. |
| `stopped=invalid_event` | A start lacks a required field, or one is malformed. |
| `stopped=untrusted_actor` | A start wasn't made by GitHub Actions' bot. |
| `stopped=no_starts` | A source has no review starts. |
| `stopped=ambiguous_order` | Starts in one source share a second or go backwards. |
| `stopped=head_changed` | A head sample or a GraphQL page's head differs from the authorized head. |
| `stopped=passes_differ` | The two passes of one source weren't identical. |
| `stopped=page_limit` | A read would need more than 10 pages. |
| `stopped=request_limit` | The next request would exceed 40 history requests or 60 in total. |
| `stopped=time_limit` | The history or job deadline was reached. |
| `stopped=rate_reserve` | A request would leave less than 50% of an API's allowance, the allowance was unknown, any allowance a response reported in its headers or body was below 50% (whatever its status, the `GET /rate_limit` read, an error response and a body that is too large or unreadable included), a successful GraphQL response didn't report a cost of 0 or 1, or any GraphQL response reported a whole-number cost above 1 (whatever its status, with or without `errors`, even without an allowance). |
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
