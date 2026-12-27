# Cloud readiness contract

## Inputs and authority

- Only the existing sweep's default-branch workflow/check completions,
  schedule, ordinary manual rechecks and human PR comments may drive the
  writer. Require the agentic workflow policy, canonical PR number, trusted
  checkout matching the current default tip and no wait/continuation input.
  Event fields identify a candidate, not authorization.
- Read `.github/sdd-readiness.json` at the current default tip. Ship
  `{"mode":"auto"}` with the feature, not an adopter opt-in. `manual` or
  an unreadable, missing or invalid policy forbids promotion. Never consume
  policy from the PR. Verify the live default tip and policy again before
  writing. Honor existing workflow and account restrictions.
- Open same-repository `copilot/*` PR to the default branch, one verified
  cloud SDD feature, no exemption, no simultaneous author, repair or triage
  activity. Check the Copilot author by platform identity, not display name;
  otherwise require a human with current write, maintain or admin access.
  Verify the latest linked implementing run completed and no newer request
  or work is pending. Unknown access or attribution is not permission.
- Use the existing `GH_AW_AGENT_TOKEN` only in the trusted writer for
  identity/capability and `markPullRequestReadyForReview`. Verify the
  unblocked user, repository write access and PR update capability under
  that identity. No job-token fallback for the mutation. Use fixed API
  operations, validated identifiers and isolated subprocess environments;
  never execute PR content or print tokens, payloads or raw errors.
- `sdd:hold-ready` blocks promotion. Verify label history and maintainer
  removal; an unverified removal is not a release. Treat any return to
  draft as an independent hold while draft, including after a lost response.
  No automatic conversion in either direction for a held PR. Identify the
  initial round by PR creation and each later round by its latest conversion
  ID, even if the head never changed.
- When automation is disabled, suppress the manual readiness reminder only
  while `sdd:hold-ready` is currently present. Its verified removal restores
  the reminder unless verified tracking history independently prevents a
  duplicate. A historical hold alone does not suppress it. Neither the
  reminder nor label removal releases a human return-to-draft hold or
  authorizes promotion.

## Tracking and reservations

Under the per-PR queue, verify current labels, complete timeline, comments
and edit history before reserving a notice or operation. Use the existing
job identity, not the relay, for tracking.

1. Only a pristine history (no tracking event, label or record) permits
   initialization. Reserve first by applying `sdd:ready-tracked`, never
   `sdd:hold-ready`. Read back exactly one application by the Actions bot
   and no conflicting record. Only that uninterrupted initializer may
   create the comment. Verify the returned ID and bot ownership on reread.
2. Keep the marker across pushes and rounds. Require the same unique bot
   application and comment, matching repository, PR, ID, ordered bot-only
   edits and intact prior reservations. Update the round notice in place.
   Persist and read back each [operation key and attempt](../data-model.md)
   before making the call, including the original writer identity and
   timeline boundary. A reservation left by a crash is not permission to
   send the request.
3. A tracking label without its comment on restart, an orphaned comment,
   removal, conflicting ownership, incomplete history or uncertain creation
   requires manual recovery in the check summary. Never recreate a record,
   reset a budget, repeat a notice or treat tracking as a hold release.

## Current revision proof and write

1. Read the exact head's complete artifacts and closing issue. Require
   `approved_feature` with a verified approver, no pause, all tasks done,
   no open questions and convergence. Require successful draft SDD gates
   (including approval drift). Reject changed gate logic without trusted
   validation. Resolve live required contexts including classic protection;
   support the template CI jobs and gates by trusted workflow ID, path,
   source, provider, PR, branch, head and latest run/attempt. Check tested
   base where applicable. No merge-only result may replace head evidence.
   Unknown required scope → manual; incomplete current work → waiting.
   Do not wait for optional or solely post-ready jobs.
2. Serialize with the sweep. Read back the bot reservation before proceeding.
   Recollect **all** eligibility inputs after reservation, ending with live
   head, draft and holds immediately before the write. Stop on disagreement.
   Use the PR node ID. Re-read GitHub after success, failure or timeout.
   Compare the observed head, actor and complete ordered history since the
   reservation, not just the draft flag or current labels. A push, hold
   (including one later removed) or conversion during the call makes the
   result **disputed**, even after apparent success. Persist the dispute,
   show actual draft/ready state and head, and alert the maintainer to
   inspect the timeline. Preserve human returns. No retry, automatic
   reversal, downstream dispatch or verification claim for the disputed
   revision. Check this stop before the already-ready path on every sweep.
   If readback or complete history is unavailable, report unknown state and
   require manual reconciliation rather than guessing.
3. Never repeat a refusal. Confirm a later ready observation after an
   uncertain result only when the ready-event actor matches the persisted
   original writer, the exact head and draft round still match, and
   complete verified history since reservation rules out intervening
   pushes, holds (including removed holds) and conversions. Otherwise
   require manual reconciliation; never automatically retry or reverse
   the transition, dispatch downstream work or claim verified starts from
   unverified evidence. A retry is permitted only for an affirmative
   pre-call abort that proves no request was sent, after fresh eligibility.
   Never retry a lost notice blindly.

## Handoff and output

Observe undisputed manual and automatic readiness, including no new commit.
Require matching repository, PR, revision, attempt and evidence from the
current ready round. Distinguish execution from both request and success.

| Item | Evidence of start | Recovery after rechecking live work |
| --- | --- | --- |
| Code review | Copilot reviewer dynamic job processing the request or a verified current Copilot review | Request Copilot review if none is active |
| Spec review | `sdd-spec-review.lock.yml` agent executing Copilot or its verified current review | Check workflow policy and apply `sdd:re-review` if idle |
| Full validation | Receipt-bound CI run with Harness, Dependency review and Project work started, plus verified ready SDD-gates execution | Inspect the reserved run and missing jobs or refresh gates; reconcile uncertain requests manually, never resend them |

1. Reconcile existing runs including queued work. Require one matching open
   PR, the same ready event and head, an unchanged trusted CI workflow with
   receipt support and no active equivalent. Existing unbound work may
   prevent a duplicate but cannot prove this handoff started.
2. Reserve once per PR, round, ready event and head. Recheck that identity
   and dispatch only `ci.yml` on that verified branch with the job token.
   Bind the returned `workflow_run_id` to that exact reservation and verify
   persistence. A timeout, missing or conflicting ID, or lost receipt after
   restart leaves the attempt consumed. Never redispatch or select a nearby
   run by SHA, timestamp or name. Show uncertainty and manual reconciliation.
3. Independently fetch the run by ID from the expected repository. Verify
   ID, workflow source, `workflow_dispatch`, branch and SHA. Re-resolve
   the unique open PR for the SHA and reread its timeline: the reserved
   ready event must still be current and precede execution. Verify actual
   job IDs and starts on that run's latest attempt, then recheck the attempt,
   head and round before publishing. Reject superseded, queued, skipped,
   draft-only or mixed-attempt evidence. A receipt alone proves no start.

For SDD-gates execution, accept a verified `pull_request_review` run. A
`workflow_dispatch` recovery run counts only when its run ID and PR input,
branch/head and complete timeline uniquely bind it to this PR, current
draft round and ready event. A rerun of an earlier run counts only when its
current attempt actually started after the ready event. For each, verify
the trusted workflow, PR, revision, current round, attempt and executing
jobs; ambiguous associations remain missing. These gate-run proofs do not
replace the separate dispatch receipt required for full CI.

No automated review retry or change to final checks, findings or queue.

Pass the existing `SDD_MAINTAINERS` variable into gates status refresh so
variable-only maintainers are recognized consistently with hold and
notification reads. Do not change the variable value or permissions.

Show **state · revision · next actor · action** first in #155's compact
summary, then separate linked starts and recovery. Use the existing
status-region ownership, issue, head and concurrent edit checks. A gates
refresh must not discard matching handoff data or carry it to a new head
or round. A disputed handoff shows manual action with actual state instead
of a verified handoff, even when native events fire independently.
Use one existing-style notice with reason and action; edit rather than
mentioning repeatedly. Held means no prompt to bypass. Waiting names the
missing evidence. Manual fallback names the authorized person and **Ready
for review** after prerequisites. Use check summaries for denied reporting,
forks or ambiguous status ownership; never post privileged writes to forks.
Known suppression is actionable immediately; otherwise use the five-minute
rule in the [state model](../data-model.md).
