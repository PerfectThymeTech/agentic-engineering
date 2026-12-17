# Readiness decisions and evidence

## Where to decide

**Decision:** Use the existing default-branch sweep's serialized per-PR
job, independently of automatic continuation and CI repair. Limit the new
step to trusted default-branch events. Treat the PR as data only.

**Rationale:** `sdd-triage-sweep.yml` already handles check/workflow
completions, scheduled and manual rechecks, checks out trusted helpers and
serializes by PR. `triage_sweep.resolve_numbers` includes same-repository
drafts. The ordinary triage precheck skips drafts, so the handoff needs a
separate step. A schedule catches an author finishing last; it does not
guarantee a recheck exactly five minutes later.

**Rejected:** Writing from the implementing session (still active), or
from `sdd-gates.yml` (its own required result is not final and it may run
PR code). A separate dispatcher adds infrastructure. `pull_request_target`
is blocked here ([#56](https://github.com/PerfectThymeTech/agentic-engineering/issues/56)).

## What qualifies

**Decision:** Reuse `ci_recovery.approved_feature`, `implementing_agent`
and `expected_checks`, with the corresponding paginated reads in
`ci_recovery_github.py`. Reject the paused case. Require a successful
draft gates job, including its approval drift check, separately from
complete feature evidence. Re-read effective branch rules, provider
restrictions and classic requirements. Support known Actions jobs only;
an unidentified mandatory check is a manual case, not advisory.

**Rationale:** `sdd_gates.evaluate` uses `--require any` on drafts. The
template's `tooling/repo/rulesets/main.json` lists SDD gates, Harness
checks, Dependency review and Project checks. Live rules, not the example,
decide which are mandatory. The sweep has Actions read through its existing
write permission, not general Checks or Statuses read. Match trusted
workflow and job identities, not display names alone. A successful
[session on #225](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50076138352)
started at `0f2f06b` and produced `f48140f`; bind the session to the PR
and branch and check the resulting head independently.

**Rejected:** Reusing the entire recovery path would require a non-draft,
reviews and recovery settings. Treating #155 links as authoritative misses
partial results. Requiring every check would block on advisory work and
future post-ready checks (#179). No assumption that #175 or #179 has shipped.

## Evidence after readiness

**Decision:** Keep native independent reviews. For verified cloud PRs only,
use the existing full `ci.yml` dispatch on the verified head branch once
if no equivalent post-ready CI exists. Bind the run to the dispatch
reservation before verifying it. Match actual work, including the
[Copilot reviewer job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50078858132/job/154393804726)
(`dynamic/agents/copilot-pull-request-reviewer`, distinct from the
implementer), the spec workflow's agent job rather than its prechecks,
and full CI jobs. Reconcile on later sweeps without requesting duplicate work.

**Rationale:** `sdd-spec-review.md` listens for readiness or `sdd:re-review`
under the agentic workflow policy. `ci.yml` currently relies on default
PR activities, which omit readiness. Its dependency review explicitly
resolves one open PR for the dispatched SHA. `sdd-gates.yml` already
handles readiness.
The [workflow dispatch API](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event)
documents a `200` response with `workflow_run_id` (API `2026-03-10`).
The response identifies the run, not its PR round or execution. Verify the
reserved event against the live timeline and independently fetch the run,
latest attempt and jobs. An empty response or timeout cannot be repaired
by matching the SHA: a concurrent dispatch could share it. Never redispatch
an uncertain request.

**Rejected:** Adding a global ready trigger also starts CI on local and
assessment PRs. Skipping required jobs there risks misleading check results.
A review request, a triage dispatch, a green draft check,
a label or a successful ready mutation cannot establish any downstream
start. Re-running SDD gates alone does not trigger independent reviews.

## Authority and write uncertainty

**Decision:** Use the existing sweep relay identity only for its own
capability check and the ready mutation, on a trusted default-branch run.
Keep ordinary observations, notices and CI dispatch on the job token.
`docs/setup.md` documents the existing user token's PR write scope. Verify
identity, effective role and `viewerCanUpdate`; these are necessary checks
for this design, not guarantees. Verify actual readiness, actor and history
afterwards. Unknown capability or denied access means manual action, not
a request for more permissions.

**Rationale:** GitHub's [event rules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
and [token restrictions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow)
make the event-producing identity significant. A user write can start
native reviews but cannot prove they ran. The [ready mutation](https://docs.github.com/en/graphql/reference/pulls#mutation-markpullrequestreadyforreview)
accepts the PR ID, not an expected head or hold version. The PR timeline
records conversions and ready events. Serialization covers sweep writers,
not independent pushes, reviewer actions or people.

**Rejected:** Using the job token for promotion risks suppressing the
ready-triggered workflows. `clientMutationId` is correlation, not a lock.
On an ambiguous result, neither a blind retry nor automatically converting
back to draft is safe. Reconcile first; a race during GitHub's write
cannot be prevented atomically with this interface.

**Recovery precedent:** `tooling/ci/ci_recovery_github.py` checks label
history, bot ownership and comment edits before reading or initializing
recovery state. Use a separate readiness marker, not recovery's label or
the maintainer hold. Reserving the label first makes a crash before comment
creation distinguishable from untouched state. Both that gap and deletion
require manual recovery. Preserve disputed results so later sweeps cannot
mistake a racing transition for a verified handoff.
