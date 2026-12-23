# Contract: written authorization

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

1. The input is 1–20 digits, and the comment can be read
   (`authorization_missing` otherwise).
2. The comment belongs to #185 in the target repository.
3. It was created before the run started and has never been edited
   (GraphQL `lastEditedAt` is null).
4. It contains exactly one block, with exactly these seven keys, once each.
5. `repository`, `pull_request` and `workflow` equal the constants. `revision`
   equals `GITHUB_SHA`. `run_number` equals `GITHUB_RUN_NUMBER`. `head` equals
   #185's live head (the first head check).
6. `hold_amendment` is a comment URL on #185 that can be read and was created
   before the authorization. Its wording isn't judged (Q3).
7. The author's login is a listed maintainer (R6), and the permission lookup
   returns the same account ID with `admin`, `maintain` or `write`.

Checks 2 to 7 stop with `authorization_mismatch`. The authorization is
single-use: it names one run number, and only attempt 1 runs. A stopped run
uses it up.
