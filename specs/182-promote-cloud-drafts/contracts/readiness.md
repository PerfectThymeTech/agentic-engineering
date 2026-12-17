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
  No automatic conversion in either direction for a held PR.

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
   Check actor and ordered timeline, not just the draft flag. If the head
   or human intent changed during the call, report actual state and require
   manual reconciliation. Do not certify the new head or reverse a person.
3. Never repeat a refusal. Permit one reserved retry only for a transient
   uncertain result with affirmative evidence of the unchanged draft and
   no intervening transition, after a fresh full eligibility check. Unknown
   history, an unresolved reservation or an uncertain second result stops
   automation. Never retry a lost notice blindly.

## Handoff and output

Observe both manual and automatic readiness, including no new commit.
Require matching repository, PR, revision, attempt and evidence from the
current ready round. Distinguish execution from both request and success.

| Item | Evidence of start | Recovery after rechecking live work |
| --- | --- | --- |
| Code review | Copilot reviewer dynamic job processing the request or a verified current Copilot review | Request Copilot review if none is active |
| Spec review | `sdd-spec-review.lock.yml` agent executing Copilot or its verified current review | Check workflow policy and apply `sdd:re-review` if idle |
| Full validation | Matching full CI run with Harness, Dependency review and Project work started, plus ready SDD gates execution | Inspect missing job; use full CI on the verified PR branch or refresh gates as appropriate |

Before any CI dispatch, reconcile existing runs including queued work,
require one matching open PR, the same ready event and head, an unchanged
trusted CI workflow with validated dispatch support and no active equivalent.
Reserve once per ready event/head and use the existing job token to dispatch
only `ci.yml` on that verified branch. Reconcile the actual run and jobs;
ambiguous dispatch, changed revision or unsupported workflow → manual
verification, not another dispatch. Never infer start from a request, a
pre-ready run, an unrelated dispatch, a skipped job or a draft-only tier.
No automated review retry or change to final checks, findings or queue.

Show **state · revision · next actor · action** first in #155's compact
summary, then separate linked starts and recovery. Use the existing
status-region ownership, issue, head and concurrent edit checks. A gates
refresh must not discard matching handoff data or carry it to a new head.
Use one existing-style notice with reason and action; edit rather than
mentioning repeatedly. Held means no prompt to bypass. Waiting names the
missing evidence. Manual fallback names the authorized person and **Ready
for review** after prerequisites. Use check summaries for denied reporting,
forks or ambiguous status ownership; never post privileged writes to forks.
Known suppression is actionable immediately; otherwise use the five-minute
rule in the [state model](../data-model.md).
