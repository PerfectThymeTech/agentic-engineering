# Opening dispatch and operator summary

## Request and identity (FR-001, FR-002)

- Use the existing job token with `gh api`, REST version `2026-03-10`.
  POST once to `repos/{repository}/actions/workflows/sdd-gates.yml/dispatches`
  with JSON `{"ref":"<captured branch>","inputs":{"pr":"<PR number>"}}`.
  Serialize values as data via stdin, not interpolated shell source.
- Require a successful JSON response containing `workflow_run_id`, `run_url`
  and `html_url`. Match both URLs exactly to the trusted API and server
  bases, repository and returned decimal ID. Never follow a response URL
  for authenticated reads. Empty, legacy, ambiguous or invalid replies
  go directly to recovery, as do transport errors.
- GET `repos/{repository}/actions/runs/{id}` using the validated ID.
  Require matching ID, repository, head repository, `.github/workflows/sdd-gates.yml`,
  `workflow_dispatch`, branch and SHA. Bind PR through the submitted input
  and live PR reads; reject contradictory input or nonempty PR associations
  excluding the intended PR. Empty associations alone are not a mismatch.
  Require attempt 1 whenever exposed. Do not accept a later attempt or loss
  of previously known attempt evidence.
- Only watch this verified ID. Bound individual reads and the wait within
  the existing ten-minute job; never retry a write. Verify the final run
  and recheck the PR even if the watch command exits successfully.

## Output (FR-003–FR-006)

Write to `GITHUB_STEP_SUMMARY` using only validated links, numbers, SHA
and fixed outcome/reason text. Never include raw responses or credentials.
Use the returned browser link, adding `/attempts/1` when confirmed.

> [SDD gates run 41 · attempt 1](https://github.com/octo/repo/actions/runs/41/attempts/1)
>
> PR #14 · `abcdef0` · Completed: failure. Cause not established.

For an unresolved identity, lead with **Unresolved** instead of a link.
For a verified run whose outcome is unavailable, keep its verified link
and label the outcome unresolved. Show the intended revision (or “unknown”
if unavailable), reason and recovery:

> **Unresolved**
>
> PR #14 · `abcdef0` · No dispatch receipt. Agent skipped. Check active
> runs and current PR checks before requesting a new round with `sdd:re-triage`.

Only a verified completion as defined in [the state model](../data-model.md)
emits `verified=true` to `GITHUB_OUTPUT`. Require it on the snapshot step;
unset or false never starts the agent. Do not change the closing dispatch,
existing review eligibility, protections or queue checks.
