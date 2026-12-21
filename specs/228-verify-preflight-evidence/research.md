# Cloud checkpoint evidence

**2026-12-21 decision:** [The maintainer](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7897262109)
separated ordinary checkpoint reliability from capacity optimization.
The stop below is historical for ordinary work and still applies to
advanced admission. No missing reading has been found.

## Ordinary recovery decisions (2026-12-21)

| Decision | Evidence and rationale | Rejected alternative |
| --- | --- | --- |
| Correlate the **launch** separately from the **current tip**. | [Run 50698859413](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50698859413) identified PR #251, the Copilot dynamic path, branch, attempt 1 and launch `f816f79`. The [job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50698859413/job/156442847500) matched the observed Actions runner and job name. The branch advanced to `c954b3e` in the same session. | Requiring the launch SHA to remain the tip stops after one push. Trusting any descendant could accept another writer's changes. |
| Keep ownership with the existing cloud host; use the installed command to check consistency, not issue credentials. | [Actions variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables) identify a run and attempt. The ordinary [sweep](../../tooling/ci/auto_continue.py#L183-L252) identifies sessions by dynamic run and excludes **all** unfinished competitors. It does not authenticate a subprocess. The Copilot job identifier here did not equal the Actions job ID. | Neither environment variables, a matching public run, a PR file, nor data on stdin authenticate their sender. No independent session-to-job attestation has been demonstrated. If the host cannot establish its own invocation and exclusive ownership, inspect only. |
| Derive scope once from the session start, progress from the confirmed remote. | [Ordinary progress](../../tooling/speckit/extensions/agentic/scripts/python/gates.py#L351-L377) selects the first ten open tasks in one phase; [approval drift](../../tooling/ci/sdd_gates.py) distinguishes ticks and additions from edits. | Recomputing a rolling window after each task admits task eleven. Local ticks and publication responses alone cannot survive checkout loss. |
| Compare the [existing replay workload](../../tooling/tests/test_checkpoint_replay.py#L20-L48) under ordinary rules. | [Runner-seconds](../../docs/actions-latency.md#L74-L79) sum job execution, including overlap. Use actual session starts, not the number of relay comments. | The [earlier comparison](../176-batch-sdd-pushes/research.md#L175-L200) changes batch and phase policy. It is not the ordinary baseline for this decision or evidence of live savings. |

These observations are read-only, not an authorization test. The proposed
[division of responsibility](contracts/ordinary.md) requires review:
native access by the host does not imply equivalent access by its child
process. No new secret, permission or service is proposed.

## Original investigation: Can the installed command prove cloud capacity?

**Decision (2026-12-20): Stop before implementation.** No reviewed source
below establishes all of [the original FR-002 and FR-004](https://github.com/PerfectThymeTech/agentic-engineering/blob/f816f79dbb008c37077fa01af18b9635d37575c8/specs/228-verify-preflight-evidence/spec.md#functional-requirements)
for the active Copilot cloud agent. This is a gap in the evidence available
to the subprocess, not a finding that the account is out of credits.
[P228a Q2](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7896777826)
rules out substituting a diagnostics-only change.

## Evidence and alternatives

| Source checked | What it establishes | Why it is insufficient |
| --- | --- | --- |
| [Installed timer source](../../tooling/speckit/extensions/agentic/scripts/python/gates.py#L381-L412) and [setup](../../.github/workflows/copilot-setup-steps.yml#L20-L44) | Source and installed `gates.py` matched. Running `budget --format json` in this session returned a 59-minute limit, 56 minutes left and a 12-minute reserve. | This measures time, not remaining context or credit. A timer alone cannot establish ownership or the cost of the next action. |
| [Actions run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50695388322) and [cloud hooks](https://docs.github.com/en/copilot/reference/hooks-reference) | The run identifies PR #251, branch, start revision `0045500` and attempt 1. Hooks can identify a session and tool invocation. | Matching a branch or timestamp does not independently bind the calling process and its resource readings to the sole writer for this attempt. |
| [Get a task by repo](https://docs.github.com/en/rest/agent-tasks/agent-tasks#get-a-task-by-repo) | The session schema includes an optional usage amount and type. The endpoint requires user access with Agent tasks read permission, not an installation token. | Even with access, the schema does not guarantee fresh remaining context, session credit allowance, action demand or run-attempt binding. A completed total is not a live balance. |
| [Copilot SDK usage and billing](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/usage-and-billing) | A connected client can inspect context, accumulated cost and provider quota observations. | No documented attachment from the installed command to this existing cloud session was verified. An advisory balance, account quota or model price does not prove session allowance or bound the next action. |
| [Offline candidate](../../tooling/tests/checkpoint_cli.py#L28-L63) and [capacity checks](../../tooling/tests/execution_policy.py#L303-L391) | The fixture supplies caller, clock and observations; the policy compares readings and accounts for reservations. | Replaying those inputs proves decision logic, not their origin. Neither the [prior investigation](../176-batch-sdd-pushes/research.md#checkpoint-only-revision-pr-221-at-007dc7f) nor the clarification supplied approved bounds with independent usage and balance evidence. |

## Missing contract

For future advanced admission, identify a documented, read-only GitHub-native source or
combination of sources available to the installed command **without new
access**. Verify all of the following before considering advanced enablement:

1. Bind the caller, sole active writer, session, run and attempt to the
   same approved scope, repository, PR and exact revisions. Detect a change
   between observations; do not trust a branch-supplied identifier alone.
2. At resume and before each action, establish observation time, freshness,
   units, remaining time, context and credit, and conservative demand for
   that action. Preserve the shutdown reserve. A prior success cannot be reused.
3. For each missing reading only, identify the approved session bound and
   total, independently verified usage and remaining allowance in matching
   units, and how outstanding reservations are counted once. A workflow
   ceiling or restart count is not usage. Never replace exhaustion with a bound.

Until verified, there is no positive advanced result to hand to #244.
Do not dispatch a session to collect proof, change budgets or retry #221.
