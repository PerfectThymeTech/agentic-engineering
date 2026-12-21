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

## T010 verification

**Revision and parity.** On 2026-12-21, after the [Q7 approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7909881326),
a clean detached worktree at
[`5afe136`](https://github.com/PerfectThymeTech/agentic-engineering/commit/5afe13692d595fd7bf3b0998a0fa1d436a88c08f)
ran `specify extension add --dev tooling/speckit/extensions/agentic --force`
with Specify CLI 1.4.7 (agentic 1.4.0). All five installed Python modules
matched their sources and the committed installation byte for byte.
Outside this feature directory the tree equals the earlier verified
`b645421`. The install changed only the registry timestamp and skill
links; the tests wrote nothing else.

**Evidence class.** Recorded host and GitHub reads and synthetic
bare-remote fixtures only. No provider, live probe, dispatch, publication
or cloud acceptance.

**Installed checks.** The [quickstart](quickstart.md) passed 49 ordinary
tests and 118 regressions, including selector rejection and offline
refusal. After a lost acknowledgement and checkout loss, installed
`resume` confirmed T001 and selected only T002 without optional telemetry.
Unlike the [historical refusal](gates.md#history), this is an ordinary
consistency result, not advanced `next=work`.

`python3 -m unittest discover -s tooling/tests -v` passed 1,342 of 1,344
tests locally. Both failures need inputs that only CI provisions: the
pinned dependency-review action (`DEPENDENCY_REVIEW_ACTION`) and
PSScriptAnalyzer 1.24.0. [Harness checks](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50784504966/job/156719044438)
provisioned both and passed on `d453e75`, whose tree outside `specs/`
equals `5afe136`.

**Inspection-only host (SC-006).** Without a provider, the quickstart's
default-host check returned `stop`, no task and `Native host binding
unavailable; inspect only` to the maintainer for `resume`, `before` and
`save`. Separately, `python3 -m unittest -v
tooling.tests.test_ordinary.OrdinaryResumeTest -k test_host_` passed all 13
recorded host controls (a subset of the 49). Matching reads around the
installed child allowed consistency or preservation only. Missing binding,
takeover and changes to assignment, attempt, approval, checks or tips
stopped action even with valid child input. These fixtures cannot prove
cloud ownership.

**Host binding unavailable.** [Run 50785992410](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50785992410)
identified PR #251, `copilot/fix-preflight-dependency`, launch `d453e75`
and attempt 1. Its [Copilot job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50785992410/job/156724101837)
identified the runner. As with [run 50776668913](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50776668913)
at `b645421`, these reads describe a job, not the caller. No verified
source supplied the publisher's own task and session assignment for
[independent comparison](contracts/ordinary.md#host-verification).

**Synthetic comparison.** The ordinary tests reproduced both bare-remote
runs on this revision: 18 distinct tasks confirmed without repeats.
Restarts count actual starts after the first.

| Scenario | Starts | Restarts | Requests | Elapsed seconds | Runner-seconds | Jobs observed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 5 | 4 | 4 | 1,140 | 1,260 | 23/23 |
| Checkout lost after T001 | 6 | 5 | 5 | 1,155 | 1,260 | 24/24 |

The simulated 15-second handoff adds elapsed time, not runner time.
Incomplete observations report unavailable, not zero. No live savings
were measured.

**Handoff.** This completes ordinary recovery and the inspection-only
host, not cloud acceptance. Live host integration still needs verified
native publisher identity, and advanced continuation still needs advanced
capacity evidence: both [activation prerequisites](#activation-prerequisites)
remain open. [#244](https://github.com/PerfectThymeTech/agentic-engineering/issues/244) requires separate review of both;
neither replay nor ordinary recovery enables it. Do not retry #221: its
merged candidate is offline only.

## Converge pass 1

**Identity.** Pass 1, full (initial comparison), on 2026-12-21. Head
[`605698e`](https://github.com/PerfectThymeTech/agentic-engineering/commit/605698e42f1354969501d7764e8cccf09ebe0435),
approval `5afe136` with no drift, base `d2e215c`, tree `b04cf1e`. Inputs:
spec blob `c7a12c4`, tasks blob `b5da60c`, constitution blob `1bbe981`,
tests tree `2176a49`; SHA-256 digests plan `0714fe27…`, implementation
`2ffb7db1…`, config `4fedeec2…`. All 51 keys checked (10 FR, 8 AC, 6 SC,
6 plan steps, T001–T010, 7 principles, 4 tests); none omitted.

**Checks, all successful.** Local: 49 ordinary tests, 118 quickstart
regressions and the default-host check. On the PR head:
[CI run 50787050718](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50787050718)
attempt 1 (Harness checks job 156727648313, Project checks job
156727648370, Dependency review job 156727647977) and
[SDD gates run 50787050544](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50787050544)
attempt 1 (job 156727666627).

**Gaps.** Each is a new outcome with no covering task; `next=repair`
appended T011–T013.

| ID | Gap type | Severity | Source | Evidence | Task |
| --- | --- | --- | --- | --- | --- |
| F1 | partial | HIGH | FR-005 | `ordinary.py:292-293` compares task intent with the approved `tasks.md`, and `ordinary_host.py:167-169` requires the exact approved task list. A disposable replay that appended a convergence task stopped with "Reconcile changed task wording or verification lines", although [data-model.md](data-model.md) Approval keeps intent for genuinely new in-scope work. | T011 |
| F2 | partial | LOW | SC-006 | `test_ordinary.py:996` and `:1192-1194` cover default `save` and `resume` with either actor; no test calls default `before`. Only the manual quickstart asserts all three with the maintainer. | T012 |
| F3 | partial | LOW | plan:host-check | `ordinary_host.py:371` replaces any child refusal with "Installed check refused" and `:395` always names the maintainer. The [Results](contracts/ordinary.md#results) name the agent for a safe refresh or shutdown. | T013 |

Rejected candidates: local sessions stop by design (plan), optional
readings stay advisory (FR-004), the recorded-binding path is approved
test scope, and `.specify` changes came only from the Spec Kit sync.

## Converge pass 2

**Identity.** Pass 2, full (intermediate, no verified baseline history),
on 2026-12-21, after T011–T013. Head
[`9e8056a`](https://github.com/PerfectThymeTech/agentic-engineering/commit/9e8056a84331096a3b40f4781b1402ace616f671),
approval `5afe136` with no drift (`approved_commit` and `approval_drift`
in `tooling/ci/sdd_gates.py`), base `d2e215c`, tree `da25132`. Inputs:
spec blob `c7a12c4`, tasks blob `9227e32`, constitution blob `1bbe981`,
tests tree `710c578`; SHA-256 digests plan `2b380277…` (plan, data model,
contract, quickstart), implementation `04868740…` (source and installed
`ordinary.py`, `ordinary_host.py`), config `99a2a42b…`. All 54 keys
checked (pass 1's 51 plus T011–T013); none omitted.

**Checks, all successful.** Local on `9e8056a`: the full unit suite
(1346 of 1348 passed, including 53 ordinary tests and the 118 quickstart
regressions; the two supply-chain tests that require the CI-provisioned
dependency-review action and PSScriptAnalyzer 1.24.0 failed locally and
passed in Harness checks) and the default-host quickstart check. On the
PR head:
[CI run 50791471787](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50791471787)
attempt 1 (Harness checks job 156742648787, Project checks job
156742648271, Dependency review job 156742648928) and
[SDD gates run 50791471731](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50791471731)
attempt 1 (job 156742511349).

**Gaps.** An independent review of the T011–T013 diff found three, each
confirmed against the code and matched to T011's outcome (accept tasks
appended after approval and keep rejecting changed wording);
`next=repair` reopens T011. F2 and F3 of pass 1 are resolved by T012 and
T013. The default host still stops before the child runs (FR-010).

| ID | Gap type | Severity | Source | Evidence | Task |
| --- | --- | --- | --- | --- | --- |
| F4 | partial | HIGH | FR-005 | `ordinary.py` `history()` starts `earlier` at the reviewed `tasks.md` but first checks the transition commit, and accepts appends there when `converge` is `in-progress`. A replay that appended an open task in the approval commit returned `consistent` (before T011: `stop`). | T011 |
| F5 | partial | MEDIUM | FR-005 | `appended()` checks earlier non-task lines by membership only and replaced the exact task-text comparison for every commit. A tick commit that inserted a free-text note above T003 returned `consistent` (before T011: `stop`). | T011 |
| F6 | partial | MEDIUM | test:ordinary | The T011 regression's final `assert_stop` checks no reason. Its tasks-only commit stops as an unexplained branch advance (child) and a launch/published mismatch (host) before `appended()` runs. | T011 |

## Converge pass 3

**Identity.** Pass 3, full (intermediate, no verified baseline history),
on 2026-12-21, after the T011 repair (`30647a6`, synced in `27d434e`).
Head
[`bb2b2f1`](https://github.com/PerfectThymeTech/agentic-engineering/commit/bb2b2f1a780e9e981e9377cedafcb8616386be3c),
approval `5afe136` with no drift, base `d2e215c`, tree `437d006`. Inputs:
spec blob `c7a12c4`, tasks blob `9227e32`, constitution blob `1bbe981`,
tests tree `f7475d9`; SHA-256 digests plan `2b380277…`, implementation
`2aeeb816…`, config `b1674016…` (same file sets as pass 2). All 54 keys
checked; none omitted.

**Checks, all successful.** Local on `bb2b2f1`: the full unit suite (1348
of 1350 passed; the same two supply-chain tests that need CI-provisioned
tools failed locally and passed in Harness checks), 55 ordinary tests, the
118 quickstart regressions, byte parity of the installed `ordinary.py` and
the default-host quickstart check. On the PR head:
[CI run 50795060842](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50795060842)
attempt 1 (Harness checks job 156754840520, Project checks job
156754840547, Dependency review job 156754840095) and
[SDD gates run 50795060770](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50795060770)
attempt 1 (job 156754687996).

**Gaps.** F4–F6 are resolved: the F4 and F5 replays now stop with the
expected reason, and the F6 regression fails without the fix. An
independent review of the T011 repair found two more, each confirmed by
calling the installed `appended()` and `tasks()` directly and matched to
T011's outcome; `next=repair` reopens T011.

| ID | Gap type | Severity | Source | Evidence | Task |
| --- | --- | --- | --- | --- | --- |
| F7 | partial | MEDIUM | FR-005 | `git()` strips only the final LF, so the last line of a CRLF `tasks.md` keeps its CR and `appended()` no longer matches it once a convergence phase follows. A valid CRLF append stops with "Reconcile changed task wording or verification lines" (before T011: accepted). | T011 |
| F8 | partial | HIGH | FR-005 | `appended()` and `blocks()` split on LF only, while `tasks()` and `gates.task_progress()` use `splitlines()`. An appended `- [ ] T003` followed by form feed, NEL or U+2028 and `- [X] T004` returns `added == ['T003']`, while `tasks()` counts an already-ticked T004. The review reproduced `consistent` through installed and host `resume`. | T011 |

## Converge pass 4

**Identity.** Pass 4, full (intermediate, no verified baseline history),
on 2026-12-21, after the second T011 repair (`f221d24`, synced in
`ab5c8c5`). Head
[`a792aef`](https://github.com/PerfectThymeTech/agentic-engineering/commit/a792aef1aa52320ec93c4c6c4310784a5e6188d2),
approval `5afe136` with no drift, base `d2e215c`, tree `78b9241`. Inputs:
spec blob `c7a12c4`, tasks blob `9227e32`, constitution blob `1bbe981`,
tests tree `79750f6`; SHA-256 digests plan `2b380277…`, implementation
`430836d9…`, config `fe0fe3c5…` (same file sets as pass 2). All 54 keys
checked; none omitted. Since pass 3 only the T011 repair changed code
(`ordinary.py`, `ordinary_host.py`, `test_ordinary.py`); the spec, plan,
constitution and approved task wording are unchanged.

**Checks, all successful.** Local on `a792aef`: the full unit suite (1349
of 1351 passed; the same two supply-chain tests that need CI-provisioned
tools failed locally and passed in Harness checks), 56 ordinary tests, the
118 quickstart regressions, byte parity of the installed `ordinary.py` and
the default-host quickstart check. On the PR head:
[CI run 50799267522](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50799267522)
attempt 1 (Harness checks job 156768915996, Project checks job
156768915431, Dependency review job 156768916040) and
[SDD gates run 50799267508](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50799267508)
attempt 1 (job 156768915452).

**Gaps.** None; `next=eligible`. F7 and F8 are resolved: `tasks.md` is
split only at LF or CRLF after trimming the final line break, and any other
line boundary stops installed and host checks with "Use only LF or CRLF
line breaks in tasks.md" before the child runs. The host reads `tasks.md`
as bytes so universal newlines can't hide a lone CR. An independent review
of the repair found no gaps:

- 200,000 random inputs that pass the check gave the same task IDs and
  ticks in every parser.
- Valid CRLF, mixed, BOM and repository `tasks.md` files are accepted.
- Removing each protection fails its regression.

Remaining differences predate T011 and only lead to a stop: Unicode-digit
IDs and ticks after non-ASCII indentation.

## Activation prerequisites

**2026-12-21 decision (Q6):** [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/251#issuecomment-7909383776)
separated the completed ordinary recovery and inspection-only host checks
from live host integration. #228 delivers no native provider, live wiring
or cloud acceptance. Activation, including #244, requires separate review of:

1. **Verified native publisher identity.** A documented GitHub-native source,
   available with existing access, lets the publisher obtain its own Copilot
   task and session assignment outside the checkout and child process. Bind
   it to the repository, PR, branch, launch revision, run, latest attempt and
   job, and repeat the [host checks](contracts/ordinary.md#host-verification)
   before and after each installed check. Public runs, jobs, environment
   variables, PR files, stdin and caller-supplied IDs do not qualify.
   [T010 verification](#t010-verification) found none.
2. **Advanced capacity evidence.** The [missing contract](#missing-contract)
   still applies to capacity-based continuation, independently of identity.

Until item 1 is verified and separately approved, the host remains
inspection-only by default. Until item 2 is too, advanced continuation
remains disabled. Ordinary recovery never requires item 2.
Every mandatory check, human decision, review and limit is unchanged.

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
