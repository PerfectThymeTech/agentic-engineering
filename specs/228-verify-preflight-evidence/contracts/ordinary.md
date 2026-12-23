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
| Work and base | Match both full refs and SHAs to Git objects and current remote advertisements. Account for every advance from launch. Check phase, task, dependencies, renamed paths, conflicts and base impact. Integrate under ordinary rules and rerun affected checks before relying on a changed base. A base integration in history must parent the previous branch commit and a base commit, change no task and equal their clean merge; stop on other content, and on a conflicted integration stop for the maintainer without accepting or invalidating it ([D1](../spec.md#session-2026-12-23)). |
| Validation | Derive applicable checks from trusted policy and the task. Match actual result, origin, workflow/run, latest attempt, job and check IDs and tested revision (ordered base/head parents for test merges). Reject missing, pending, stale or failed required results. Verify pre-save tests on the exact local change. Do not require a post-push job before it can exist or waive it at its own gate. |
| Limits | Require the real cloud timer, including setup; below 12 minutes permit shutdown only. Respect the fixed launch scope, eight automatic requests per approval, progress and duplicate-relay controls, five-pass convergence stop and enforced workflow/platform refusals. No balance or prediction required. Ignore favorable, absent or stale optional metrics; never ignore known exhaustion. |

### Host verification

1. **Identify the caller first.** The existing publisher must obtain its
   own current Copilot task/session assignment from the trusted host
   invocation, outside the checkout and child process. Require native
   provenance tying that session to this repository, PR, branch, launch
   revision, run and attempt. Do not infer the binding from environment
   variables, stdin, a session ID supplied for lookup or a public job.
   [No such binding has yet been verified](../research.md#ordinary-recovery-decisions-2026-12-21).
2. **Corroborate independently.** Using the host's existing GitHub reads,
   compare the assignment with the PR, branch runs, exact run and latest
   attempt's jobs. Require one matching active Copilot writer and job;
   check other unfinished attempts and trusted takeover requests too.
   Compare launch with launch and reconcile subsequent commits to the
   current tip. The Copilot job identifier is not the Actions job ID.
3. **Check twice.** On each resume, before-action and save, collect the
   table above, run the installed consistency check and compare its event,
   scope, task and revisions with the request. Immediately before use,
   independently refresh the assignment and all mandatory observations.
   A change, incomplete read, child refusal or mismatch invalidates the
   result. No cache or transfer to another action, even during shutdown.
4. **Refuse safely.** Without both checks, return `stop`, name the missing
   fact and next actor, and allow inspection only. In particular an absent
   native binding requires maintainer review even if the child exits 0.
   Never start a task or save on that basis. Only the existing publisher
   can attempt a non-forced fast-forward to the intended branch; confirm
   inclusion independently afterward.

**Scope ([Q6](../spec.md#session-2026-12-21)).** #228 ships this procedure
without a native assignment provider, so the default host always takes
step 4. Supplying that provider depends on verified native publisher
identity, one of the [activation prerequisites](../research.md#activation-prerequisites).
Recorded bindings exercise steps 1–3 in tests only.

## Results

Return event, `result`, reason, next actor, observed revisions, bounded
scope, first eligible open task (if any), confirmed IDs and
pending/unfinished/unknown facts separately.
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
