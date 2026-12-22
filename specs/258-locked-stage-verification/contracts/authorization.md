# Contract: run authorization

A future run needs one unedited comment by a repository maintainer. The
template below is a format, not an authorization: copying it authorizes
nothing, and this feature never creates one (FR-013, FR-017).

## Where it lives

- On a tracking issue of this repository named in the dispatch input,
  **never on #185 or any pull request** (Q11): a comment on #185 is itself
  a write on the held pull request. #258 closes when this design merges,
  so the issue is chosen with the verification-round feature, for example
  its own issue.
- The dispatch passes the comment's ID; the run reads only that comment.
  It never reads any other comment as authorization.

## Template

```text
Level 2 verification authorization
repository: PerfectThymeTech/agentic-engineering
pull request: 185
head: <full 40-character commit SHA>
reference version: 185-replay-v1
digest file version: <version of the reviewed digest file on the default branch>
workflow: .github/workflows/sdd-review-triage.md (verification mode)
run number: <the workflow's next run_number>
attempt: 1 only
effects permitted: own lock start; own release; one SDD gates dispatch from
  the lock step; at most one SDD gates rerun or dispatch at release; those
  gates runs' phase-label and sdd:needs-input sync and status-block refresh
  on #185, attributed under FR-009a and counted separately; the same
  routine label sync on the issue #185's ledger names (checked after the
  run); GitHub's
  notifications of these events; run metadata, logs and rate-limit use
manual write permitted: removal of sdd:review-triage from #185 by me, only
  if the release is unconfirmed
post-run check: I make it after the run (at most five reads, no write)
known post-cut-off events on #185: <category and UTC time each, or none>
Level 1 runs: <completed, or recorded as not running first>
#185 hold: this run does not lift, narrow or change the hold
```

## Run number

A run number exists only after dispatch. The maintainer writes the
workflow's next `run_number`. If another run takes that number first, the
dispatched run's number differs and it refuses; a new authorization is
needed. Run numbers are unique, so the authorization is single use without
extra state. The triage workflow also starts on reviews and label events of
other pull requests, so predicting the next number is fragile; that is an
open feasibility blocker owned by the verification-round feature
(FR-017), never a reason to bind more loosely.

## Validation at V1 (refuse before any write on any mismatch)

1. The comment exists, is on the tracking issue named in the dispatch
   input (an issue, never #185 or a pull request), and was never edited.
2. Its author has maintainer permission now.
3. Each field matches the template, with no extra or missing field.
4. Run number equals this run's `run_number`; the attempt is 1.
5. Head, digest-file version and post-cut-off events match the live state
   and the reviewed digest file.
6. The effects line equals [FR-009](../spec.md#functional-requirements)
   exactly.
