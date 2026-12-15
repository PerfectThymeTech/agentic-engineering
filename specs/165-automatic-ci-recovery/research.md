# Research: post-convergence CI recovery

## Trigger and ownership

**Decision.** Use the existing default-branch sweep for observation on activity
and schedule, with configured CI display names optionally added to its static
completion list for prompt observation. Reconcile all listed files even when
the wake-up came from another workflow. The per-PR job already serializes
triage decisions; recovery runs in a separate job after the sweep, never
waiting in its slot. Use a distinct key because [concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
can replace a pending triage job. A [branch-restricted environment](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
keeps the signing secret out of PR-context jobs.

**Evidence.** [.github/workflows/sdd-triage-sweep.yml](../../.github/workflows/sdd-triage-sweep.yml)
filters completions by name, skips Actions check events and also sweeps on a
best-effort schedule. [GitHub events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run)
distinguish completion from request (no request event for reruns).
[triage_sweep.py](../../tooling/ci/triage_sweep.py) handles priority, dispatch
visibility and per-PR resolution. [auto_continue.py](../../tooling/ci/auto_continue.py)
selects unfinished work; a completed ledger is intentionally disjoint.

**Rejected.** A new wildcard completion workflow can observe its own runs
and create unnecessary runs. A name filter alone misses renamed CI. A new
long-running waiter would compete with triage and the unfinished-work
handoff in #164. Activity and scheduled sweeps have no delivery-time guarantee.

## Workflow, check and revision

**Decision.** Join exact configured file, registered workflow ID, repository,
`pull_request` event, branch, run head, check suite, GitHub Actions check ID,
PR-specific required flag and attempt jobs. Reject conflicting identities.
Use a trusted declaration of checkout target and unchanged workflow content.
For merge CI require a GitHub-evaluated `run-name` containing the original
`github.sha` from a fixed reviewed template, not arbitrary title text;
compare it to the current merge with current base and head parents. Stop if
the template, original run binding or merge cannot be proven.

**Evidence.** [Required checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
can apply to the test merge rather than head. Dispatch is not a replacement.
For [pull requests](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
`GITHUB_SHA` is normally the merge; [run-name](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#run-name)
supports GitHub context. On 2026-12-15, read-only inspection of this project's
[CI run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49533622028)
showed a head SHA for the suite, jobs and workflow file URL, distinct from the
PR's merge. GraphQL `CheckRun.isRequired(pullRequestNumber:)` identified
required project checks **and** gates. An [older run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49530937759)
reported a different head from its linked PR even at the attempt endpoint.
No reruns were started. The marker is an opt-in workflow contract, not
something stock CI already emits. Missing proof means manual handling.

**Rejected.** Current linked PR fields, a matching display name, a label,
or checking only `head_sha` cannot attest the original merge. A PR-supplied
artifact, log or checkout must not decide what the privileged job does.

## Expected required contexts (analysis I3)

**Decision.** The [maintainer selected active rulesets](https://github.com/PerfectThymeTech/agentic-engineering/pull/167#discussion_r4936898831).
Paginate [rules for the base branch](https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch)
with the job identity. Use all active `required_status_checks` definitions,
including integration IDs when present, alongside the reported required
flags and effective head/merge evidence. Reject absent, unreadable, ambiguous
or incomplete expectations. On this repository the rules endpoint showed
three required contexts while the branch protection summary listed none.

**Limit.** Active rulesets do not enumerate classic branch protection.
If the live branch protection summary shows classic requirements not
covered by the rulesets, or coverage is uncertain, stop for manual
verification. Do not request Administration access. The rollup alone
misses unreported checks, and mergeability alone mixes unrelated gates.

## Attempt handling and actionability

**Decision.** Read the [attempt-specific jobs](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt)
and current run, including manual attempts. Retry one proven failed primary
[job and dependents](https://docs.github.com/en/rest/actions/workflow-runs#re-run-a-job-from-a-workflow-run)
with Actions write. Allow a failed-jobs retry for multiple mapped roots only
if the complete failed set is covered. Reconcile via later reads, not the
acceptance response. Use configured step names and assigned runners; stop on
mixed causes. These metadata indicate a candidate, not a root-cause diagnosis.

**Evidence.** [GitHub reruns](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)
reuse the original ref, SHA and actor privileges, include dependent jobs,
and can omit passing siblings. There is a 30-day and 50-rerun platform
limit; our budgets are smaller. No live CI rerun was used to validate this.

**Rejected.** Retrying a whole workflow can rerun unrelated jobs. A new
attempt number alone does not show the same failed step ran again. Raw logs
can contain private data and do not authorize a repair.

## Durable decisions and verification

**Decision.** Serialize within a recovery-only per-PR slot. Reserve budget
before external writes using an authenticated recovery record, then re-read
it and live evidence. Store it in the dedicated bot status comment, signed
with a recovery-only key and bound to repository, PR, comment ID and
independent edit count. A
separate permanent initialization label guards against losing that comment.
Fail closed on missing or inconsistent state. Keep maintainer relay identity
and blocking checks from `auto_continue.py`. Review evidence must come from
current-head reviews, not a previous success label.

**Evidence.** [Setup](../../docs/setup.md#automatic-continuation) describes
the trusted relay and why follow-ups need repository instructions. The
[spec review](../../.github/workflows/sdd-spec-review.md) accepts a dispatch
for an item and skips a reviewed head. Its Copilot request checks prior PR
history, not just the head, so check code review separately.

**Rejected.** In-memory counters, expiring caches and per-head markers
reset too easily. Unsigned PR text is not authority. A new database or broad
repository contents write permission is disproportionate. GitHub does not
offer an atomic transaction spanning a human action, PR head and rerun:
minimize this window with final reads, do not claim global exactly-once
delivery, and reconcile uncertain writes manually rather than replaying.
