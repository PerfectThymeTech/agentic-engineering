# Recovery contract

## Trusted inputs

Both `AGENTIC_WORKFLOWS` and `SDD_AUTO_FIX_CI` must be `on`. No dependency
on `SDD_AUTO_CONTINUE`. `SDD_CI_RETRIES` is 0 or 1 (default 1);
`SDD_CI_FIX_ROUNDS` is 0–3 (default 3). Invalid nonempty values block action.
`SDD_CI_STATE_KEY` is a dedicated signing secret stored only in the
`sdd-ci-recovery` environment restricted to the default branch. Never make
it a repository-wide secret or repurpose a token. Require the signed edit count and
GitHub's independent complete comment history to agree before and after
every mutation. A restored old signature is not valid current state.
No opt-in, key, or active policy is provisioned by this change.

Example `.github/sdd-ci-recovery.json` on the trusted default branch:

```json
{
  "workflows": [
    {
      "path": ".github/workflows/project.yml",
      "target": "merge",
      "required": {
        "Required summary": {
          "Integration (Windows)": ["Run integration tests"],
          "Integration (Linux)": ["Run integration tests"]
        },
        "Build": {"Build": ["Compile"]}
      }
    }
  ]
}
```

Only literal names. A direct required job maps to itself. A summary maps
to contributors, not itself. Configure only reviewed, side-effect-free CI
whose dependent jobs are also safe to rerun. Never expand to other failed
jobs. Require the workflow blob at the PR head and tested tree to match
the trusted default version. For `head`, maintainers attest explicit checkout
of the PR head. For `merge`, require the exact reviewed top-level line
`run-name: sdd-ci-merge-${{ github.sha }}` and exact generated title with
the current merge SHA on the original and current attempt. Verify parents.
Without the reviewed binding, a matching title is not evidence.

## Observations and actions

1. Use current PR and all relevant pages of changed paths, ledger files at
   head, timeline, comments, threads, reviews and pending reviewers, triage
   runs and dynamic sessions. Reject incomplete or malformed evidence. Do
   not execute, interpolate or echo data from PRs.
2. Reconcile checks on the applicable head or test merge via GitHub's
   required flag, provider and check/suite IDs and exact attempt jobs. Ignore
   unrelated dispatches, pushes, optional jobs and other workflows. Select
   a single unambiguous current failure; defer pending results and stop on
   competing incompatible candidates. Check the rerun actually included
   the affected job. A newer failed or pending attempt overrides old green.
3. Under the recovery-only PR slot after triage, authenticate state, reserve,
   refetch and compare. Yield to any new triage or manual work.
   Retry by job ID (`POST actions/jobs/{id}/rerun`) or use the run's
   `rerun-failed-jobs` only for an entirely verified failed set. No full
   rerun or dispatch substitute. No automatic HTTP write retries.
4. A trusted nonblocked writer using `GH_AW_AGENT_TOKEN` may post one
   `@copilot` repair request with numeric issue, full revision, exact
   workflow/run/attempt and job links built from trusted identifiers. Use
   fixed instructions: verify current evidence and authority again, diagnose
   in scope, reproduce, correct the root cause with regression evidence,
   preserve tests and gates, push, converge, stop for design changes. Do
   not invoke the unfinished-work relay or mark ready.
5. Require current CI, not a stale summary. Check independent reviews'
   `commit_id`, actual reviewer, non-dismissed result, final gh-aw footer
   for `sdd-spec-review` from Actions, plus findings and threads. For
   missing reviews, use the existing spec review request (`sdd:re-review`
   via trusted writer) and Copilot reviewer request, one at a time. Respect
   existing labels, pending reviewers, requests and active runs; re-read
   before requesting the second. Alert on unavailable review paths.
6. Status is one compact Actions comment: **outcome — next action**, then
   safe job, short SHA, retry/repair counts and trusted evidence links.
   Alert maintainers once per distinct stop with a specific manual action;
   use a sanitized failing Actions summary if comments are unavailable.
   Never include raw exceptions, logs, arbitrary mentions or PR instructions.

## Limits

Observation is best effort. Missed events are reconciled by schedule; no
additional polling. A stopped or ambiguous write is not automatically
attempted again. A maintainer must inspect actual Actions and review history
before manual intervention. Disabling prevents new automated work, not
cancellation of existing jobs.
