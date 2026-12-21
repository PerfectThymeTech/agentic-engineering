# Ordinary cloud verification contract (proposed)

`ordinary.py {resume,before,save,confirm,status} --feature-dir DIR --format text|json`
is a read-only companion to installed `gates.py`, not a policy selector.
`before` and `save` require `--task Tnnn`. No switch selects advanced
execution. Existing status, budget and hook callers remain compatible.

## Trust boundary

The cloud host must establish its native launch context independently of
branch files and arguments. It reads GitHub through existing read tools,
checks the following facts and supplies their minimal structured projections
on stdin for consistency checks against local Git and installed gates.
No permission flags, executable text, arbitrary endpoints, secrets or
reusable grants. Reject duplicate keys, invalid types, unknown schema,
out-of-repository feature paths and incomplete pages. Parse untrusted Git
objects as data, not code. Use the trusted ordinary tools, not PR scripts,
for authoritative comparisons.

| Required observations | Verification |
| --- | --- |
| Invocation and writer | Correlate host session, repository, PR, launch SHA, branch, dynamic Copilot run and latest attempt with the in-progress job and runner. Check all active sessions, pending takeover requests, holds and triage. Never select the newest writer as the caller. |
| Authority | Match original human source, access, approval transition and scope using approved history, not a ledger name. Reject edits, open decisions, drift, superseded attempts, refusals and competing writers. Verify relay provenance, prior requests and progress against this approval. |
| Work and base | Match both full refs and SHAs to Git objects and current remote advertisements. Account for every advance from launch. Check phase, task, dependencies, renamed paths, conflicts and base impact. Integrate under ordinary rules and rerun affected checks before relying on a changed base. |
| Validation | Derive applicable checks from trusted policy and the task. Match actual result, origin, workflow/run, latest attempt, job and check IDs and tested revision (ordered base/head parents for test merges). Reject missing, pending, stale or failed required results. Verify pre-save tests on the exact local change. Do not require a post-push job before it can exist or waive it at its own gate. |
| Limits | Require the real cloud timer, including setup; below 12 minutes permit shutdown only. Respect the fixed launch scope, eight automatic requests per approval, progress and duplicate-relay controls, five-pass convergence stop and enforced workflow/platform refusals. No balance or prediction required. Ignore favorable, absent or stale optional metrics; never ignore known exhaustion. |

Immediately before acting the host must re-read and compare writer, approval,
policy, latest validation and both tips; invalidate changed observations.
Only the existing publisher can attempt a non-forced fast-forward on the
intended branch. If exclusive ownership or safe publication cannot be
verified, **stop**. A consistent projection cannot authenticate itself.

## Results

Return event, `result`, reason, next actor, observed revisions, bounded
scope, confirmed IDs and pending/unfinished/unknown facts separately.
No advanced `next=work`, publication, dispatch or state writes.

| Event | Exit 0 | Exit 1 |
| --- | --- | --- |
| resume / before | `consistent` for the current ordinary scope only, subject to independent host verification | `stop` on any mandatory gap, pending save, exhausted limit or conflict |
| save | `preservable` for exactly one [pending commit](../data-model.md#recovery-transitions) with current authority and passing pre-save checks, including safe shutdown | `stop` for unsafe or refused writes; no new task even on successful preservation |
| confirm | `confirmed` for verified inclusion of the specified `--commit` full SHA and task transition | `stop` for absence or uncertainty; reconcile before any retry |
| status | `report` for any readable ledger, even with no observations; distinguish local from remote | Unreadable ledger |

Invalid invocation exits 2. Report the first actionable blocker and actor:
agent for a safe refresh or shutdown, maintainer for conflicts or missing
authority. Never convert a refusal to another mode. Preserve confirmed
facts on stop; inspection is not authority.
