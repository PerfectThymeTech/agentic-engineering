# Contract: written authorization

**Blocked (FR-010, Q13):** these steps apply only after a separate human
decision lifts the block on the hosted run.

A maintainer authorizes one run by posting a **new comment on #185** that
contains this block, before dispatching the workflow:

````text
```timeline-omission-authorization
repository: PerfectThymeTech/agentic-engineering
pull_request: 185
head: <40-hex head SHA of #185>
workflow: .github/workflows/timeline-omission-check.yml
revision: <40-hex default-branch commit the run will use>
run_number: <the run number this dispatch will get>
hold_amendment: https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-<id>
```
````

The workflow is then dispatched with input `authorization=<comment ID>`.

## Checks (in order, before any history request)

Before check 1, one `GET /rate_limit` sets the reserve baselines for both
APIs (plan *Budget*). It counts toward the 60 requests in total only.

1. The input is 1–20 digits, and the comment can be read
   (`authorization_missing` otherwise).
2. The comment belongs to #185 in the target repository.
3. It was created before the run started and has never been edited
   (GraphQL `lastEditedAt` is null).
4. It contains exactly one block, with exactly these seven keys, once each.
5. `repository`, `pull_request` and `workflow` equal the constants. `revision`
   equals `GITHUB_SHA`. `run_number` equals `GITHUB_RUN_NUMBER`.
6. `hold_amendment` is a comment URL on #185 that can be read and was created
   before the authorization. Its wording isn't judged (Q3).
7. The author's login is a listed maintainer (R6), and the permission lookup
   returns the same account ID with `admin`, `maintain` or `write`.
8. Only after checks 1 to 7 pass, one authorization head read: `head` equals
   #185's live head. This read counts toward the 60 requests in total but not
   toward the 40 history requests, so a run without a valid authorization
   makes zero history requests (SC-003). Its failure stops with
   `source_unavailable`.

Checks 2 to 8 stop with `authorization_mismatch`, except a failed read in
check 8. Every later head sample (head₀–head₄, plan *Reads*, Q12) must
equal the authorized head, or the run stops with `head_changed`. The authorization is
single-use: it names one run number, and only attempt 1 runs. A stopped run
uses it up.
