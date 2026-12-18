# Execution policy decisions

Design evidence for [#176](https://github.com/PerfectThymeTech/agentic-engineering/issues/176)
at base `b6155ec`. The two [clarification rounds](spec.md#clarifications)
govern the choices below. Replay numbers in the quickstart are expectations,
not measurements.

| Decision | Repository evidence and rationale | Alternative rejected |
| --- | --- | --- |
| Separate a task commit, a confirmed push and a session boundary. | `task_progress` in `tooling/speckit/extensions/agentic/scripts/python/gates.py` truncates the next phase to ten. The implement and converge wrappers also pause independently. Both must ask the same policy after each action. | Raising the slice size still interrupts short phases. Squashing the batch loses the test and checkbox history. |
| Check before actions, with the post-tool hook as a second check. | `speckit.agentic.budget.md` describes a post-tool notification, not a timer or a publication service. No hook can interrupt a long-running tool safely. | A post-call check alone can miss the deadline. No background publisher or new credentials. |
| Use one pure policy in `tooling/ci`, with local and GitHub evidence adapters. | The sweep's default-branch sparse checkout includes `tooling/ci`, not the feature checkout. `status_block.py:continuation_note` already uses `auto_continue.py`. | Importing PR code into the sweep is unsafe. Independent copies of eligibility rules would let status disagree with dispatch. |
| Compare published changes within the approval, not final counts. | `sdd_gates.py:approved_commit` locates the actual approval transition. `auto_continue.py:after_session` currently compares task/pass counters and treats the first relay specially. A pause or another pass proves nothing. | A ledger count or a task/test name can change without a new outcome. Root-cause analysis is not required to distinguish reproducible failures. |
| Keep the existing relay, waiter and triage priority. | The sweep serializes per PR. `check_pr` checks the live head, trusted comments and runs again before posting. `continuation_wait.py` binds a wait to a session and revision. | A new dispatcher or a second automatic retry path would compete with #164 and #170. |
| Require positive evidence of capacity. | `session_budget` measures elapsed time from session start. Neither this timer nor the restart count measures cost or remaining context. | Treating a missing reading as unlimited, or substituting a bound for an exhausted live reading, contradicts round 1. |
| Use conditional base integration and a deterministic paired replay. | The current agent rules merge at session boundaries. `docs/process.md` stage 7 describes immediate pushes and restarts. The same inputs can expose unnecessary merges, pushes and pauses separately. | Commit counts are not push counts. Live queue latency and concurrent changes cannot establish causal savings. |

Change the extension and preset sources, not generated snapshots. The sync
workflow upgrades the integration before installing the preset and discards
metadata-only diffs. Follow the [preset verification instructions](../../tooling/speckit/presets/agentic-sdd/README.md)
after sync; a successful run alone does not establish matching skill hashes.

## Evidence boundary replan (PR #221, comment 7809947769)

At `6f67a02f` the installed `gates.py` calls `main()` without the input
that `local_evidence()` expects. Both `budget --event resume` and `before`
exited 1 with `execution evidence unavailable`; status could not identify
the missing input. T009's injected snapshots do not test that boundary.

| Decision | Rationale | Alternative rejected |
| --- | --- | --- |
| Collect facts at command entry and recheck their identities before use. | `auto_continue.py:execution_evidence` reconstructs approval and relay history but sets validation and dependencies true and duplicates the selected writer as owner. `ci_recovery_github.py` already checks tested revisions, attempts and jobs. | Passing booleans, selecting the latest run as caller or trusting a recorded test claim cannot establish those facts. |
| Preserve partial facts for reporting and safe recovery. | `execution_policy.py:may_publish` and `recovery` already separate writer and checkpoint safety from permission to work. | A single missing-resource exception hides confirmed work. A manual work override would bypass the same hard stop. |
| Leave unavailable dimensions unknown. | Session timing establishes neither context nor cost. No trusted session readings for those dimensions or approved fallback accounting were identified for this PR. | Reject guessed needs, a workflow credit ceiling, elapsed-time estimates and reservations as proof of consumption. No new provider or limits are proposed. |

## Checkpoint-only revision (PR #221 at `007dc7f`)

**Decision.** Keep the existing checkpoint rules, trusted history and
progress tests. Deliver publication, reconciliation and status without
enabling automatic work. [#228](https://github.com/PerfectThymeTech/agentic-engineering/issues/228)
owns proof of native session capacity and the positive admission path.

**Evidence.** At both `b464af4` and `007dc7f`, installed `resume` and
`before` exited 1 with `execution evidence unavailable`; both status formats
exited 0. The CLI calls `main()` without an observation. The
[approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7810680041)
and approved plan contain no fallback limits. The GitHub task returned
completed session usage (`amount`, `type`), not fresh demand and remaining
allowance. [Copilot SDK metrics](https://docs.github.com/en/copilot/how-tos/copilot-sdk/features/usage-and-billing)
describe context and usage in a connected session, not a verified binding
from this command to the active writer and attempt or an upper bound for
its next action.

**Alternatives rejected.** Requiring an agent to pass the preflight it
must first implement creates a cycle. Repeating `continue`, trusting an
injected snapshot or equating a workflow cap with remaining capacity cannot
break it. Blocking an otherwise safe save instead risks losing tested work.
Historical positive relay tests below describe the original policy model,
not permission to dispatch or acceptance criteria for this revision.

## Isolation revision (pass 3 Q1 B, selector superseded)

**Decision.** [The maintainer's request](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7823904862)
against `edcc7555480f06172e33f24d9d19f1aaad3b94c2` narrows the preceding
stop to bounded work. Pass 4 proposed a declaration in the approved plan.
The subsequent decision below rejects that selector.

**Evidence.** At `0978b4f`, `auto_continue.py` uses `CAP = 8`, first-request
eligibility and subsequent task/pass growth. `check_pr` rechecks a live
branch, trusted requests and manual continuation. `continuation_wait.py`
coordinates the active session; `status_block.py` reflects that decision.
Use this behavior as the ordinary regression baseline, not the broader
checkpoint defaults already present on this unmerged branch.

**Alternatives rejected.** A global stop breaks unaffected work. Falling
back on missing evidence, using a local flag or reading only the current
plan makes a failed checkpoint check avoidable. Branch names and hard-coded
PR numbers cannot represent an approved feature scope.

## Ordinary delivery (pass 4 Q1 B)

**Decision.** [The maintainer's response](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7824123140)
at `c0751294a571698ed8b729009e500f5a9278fbb9` replaces plan-based routing.
Select ordinary SDD before work starts. Keep only offline checkpoint tests
until #228 and a separate enablement review. This supersedes earlier
production integration proposals, not the historical test results.

**Evidence.** At `4f9239d`, the ordinary `speckit-implement` skill limits
scope to one phase/ten tasks and pushes each task. Ordinary `gates.py`
reads the recorded session start, uses a 12-minute reserve and has no
checkpoint event preflight. `auto_continue.py` retains eight restarts.
The PR already changed those entry points in T001–T013. Running the PR's
tools to decide whether to build their replacement is circular.

**Read-only feasibility check.** Exported that revision's ordinary tools
to a temporary directory separate from a copy of the `c0751294` feature.
The pinned gate script accepted the absolute feature path, reported
`approval: pending` and scoped progress to T014–T016. Its budget help had
no checkpoint event option. This verifies CLI separation only, not host
skill selection, hook binding, capacity, approval or permission to start.

**Alternatives rejected.** An approval marker still routes #176 through
the experimental policy; a production toggle leaves a path to activate it.
Trying ordinary tooling only after rejection would bypass a failed check.
A pinned, independently selected ordinary toolchain plus test-only modules
needs none of these. If that toolchain cannot be selected, stop.

## Ordinary toolchain review

**Decision.** Replace `4f9239d` with [the merge of #222](https://github.com/PerfectThymeTech/agentic-engineering/commit/da212878636310652b7ab2d8a4748d9dae540526)
as one ordinary bundle. The [comparison](https://github.com/PerfectThymeTech/agentic-engineering/compare/4f9239d37bbf97202e23d6de62fdf2306cb7ffa5...da212878636310652b7ab2d8a4748d9dae540526)
changes shared instructions, start/status, clarify/analyze, the question
template, decision helper, notifications and PR status. Preserve verified
sources, full finding coverage and separate approval. Mixing versions
would let a reply be interpreted against a different presentation.

**Unchanged controls.** The hook, budget, implementation and convergence
skills, `gates.py`, relay, waiter and sweep are unchanged. The ordinary
12-minute reserve, one phase/ten tasks, immediate pushes, five-pass stop
and eight-restart ceiling still apply. Checkpoints remain test-only.

**Read-only check.** The new pin was the fetched `main` tip. All 11
manifest digests matched and installed `gates.py` and `decisions.py`
matched their sources. Against a disposable copy of `20b1df5` the ordinary
CLI reported pending approval and scope T014–T016, with no checkpoint event
option. This does not prove host binding or remove the [previous startup
stop](https://github.com/PerfectThymeTech/agentic-engineering/pull/221#issuecomment-7824375581).
Reject a mixed bundle or a post-failure switch; verify the actual host and
original budget before work and on every resumption.

## Local verification

| Task | Check | Expected | Observed | Result |
| --- | --- | --- | --- | --- |
| T002 | `python3 -m unittest tooling.tests.test_execution_policy` | One blocker and next actor; no work or relay on publication alone | 6 tests passed, including simultaneous stops and suppressed writes after takeover | pass |
| T003 | `python3 -m unittest tooling.tests.test_execution_policy` | Accept exact coverage, reject stale or exhausted capacity and count matched reservations once | 14 tests passed; after manual takeover, restarts 9 and 16 eligible, 17 blocked | pass |
| T004 | `python3 -m unittest tooling.tests.test_execution_policy` | Publish by task three or 600 seconds, earlier for risk or possible overrun | 19 tests passed, including coincident triggers, unreliable timing, empty batches and frozen failed publications | pass |
| T005 | `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_validator_tasks` | List ordered cross-phase candidates and retain phase counts; align preflight and hook without changing standalone budgets | 35 tests passed, including follow-ups, timer loss, reserve stops and failed publication. Tested with supplied execution snapshots; absent evidence blocks work pending the Git adapter. | pass |
| T006 | `python3 -m unittest tooling.tests.test_checkpoint_replay` | Recover only confirmed tasks, replay at most three, block unsafe publication | 13 tests passed. After rejection T003 was last published and two tasks replayed; interruption at the limit replayed three. Lost acknowledgement confirmed T005 with zero replays. Dirty, ambiguous and superseded writers could not publish. | pass |
| T007 | `python3 -m unittest tooling.tests.test_checkpoint_replay` | Compare live bases at both boundaries; require integration only for the four policy reasons and rerun affected checks | 20 tests passed. Unrelated drift caused no merge; conflicts, dependencies, freshness and final policy each required integration. Unknown impact blocked work. Integration and both dependency changes required rechecks; local revalidation preserved the pending batch. | pass |
| T008 | `python3 -m unittest tooling.tests.test_execution_policy` | Require verified work after both baselines and credit distinct failures or net closures only once | 22 tests passed. Duplicate checks, incomplete ancestry, repeated outcomes, reopened tasks and bookkeeping did not earn progress. | pass |
| T009 | `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_auto_continue tooling.tests.test_reapproval` | Match Git and pinned API snapshots; reject drift, partial runs and untrusted approvals | 73 tests passed. Manual takeover excluded earlier work without refunding requests. The branch reader found transition 7ed1826 and T001–T008 at 997f684. | pass |
| T010 | `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_continuation_wait tooling.tests.test_pr_state` | Require progress for every relay and recheck before posting | 106 tests passed. Reconstructed 16 productive requests from commit history and trusted markers; request 17 stopped. No waiter for a stalled first run, no post after lost capacity or takeover. Another 129 policy and CI recovery tests passed. | pass |
| T011 | `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_gates.GatesLedgerTest` | Show one actor and blocker, confirmed checkpoint, replay exposure and remaining allowance | 55 tests passed. The local preview showed T010 published and T011 edits unfinished. The fixture distinguished unknown from none and kept author text, icons and loop counts. Phase 5 regression run: 448 tests passed. | pass |
| T012 | `python3 -m unittest tooling.tests.test_agent_rules tooling.tests.test_validator_tasks` and disposable Spec Kit composition | Preserve task verification, human stops and consistent generated rules and hashes | 17 passed. Four stale hashes after preset update; refreshing the integration after composition left skill bytes unchanged and all nine manifest skill hashes matched. Generated skill verification and action pins passed. | pass |
| T013 | `python3 -m unittest tooling.tests.test_checkpoint_replay` and full harness | Retain all 18 task traces with eight task pushes, one session and at most three replays | 21 replay tests and all 739 harness tests passed with pinned fixtures. ShellCheck, action pins and actionlint passed; PSScriptAnalyzer 1.24.0 had one existing warning and no errors. Local gh-aw validation unavailable (HTTP 403). All nine committed skill hashes matched at 42e4836. | pass |

## T019: Ordinary delivery and offline validation

At `2db7d3a`, the [quickstart](quickstart.md) passed with 243 ordinary
tests and 90 offline tests. The full `python3 -m unittest discover -s tooling/tests -v`
run passed all 1,187 tests with the CI-pinned dependency review action and
PSScriptAnalyzer. ShellCheck, action pins and actionlint passed; PowerShell
reported one existing warning and no errors. [CI on that revision](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50259805386/job/155015482498)
verified the workflow locks (local gh-aw download unavailable).

After disposable Spec Kit sync, all 26 skills matched `da21287` and all
11 manifest hashes matched the committed files. The regenerated gate and
decision scripts and question template matched their sources. On the
`5cf1f0e` approval fixture, ordinary progress selected only T014–T016.
Ordinary delivery still pushes each task and permits an eligible eighth
restart, not a ninth. No production entry point selects the candidate.

Without session readings, the offline `resume` and `before` commands
stopped for missing time evidence. Status stayed readable and a verified
owner could save one tested batch to the fixture remote without starting
work. The simulated 16-restart limit grants no live authority.
[#228](https://github.com/PerfectThymeTech/agentic-engineering/issues/228)
must first demonstrate trusted session time, context and cost evidence
or approved bounds with verified usage and remaining allowance. Enabling
checkpoints then requires a separate reviewed change.

## Paired offline replay

`CheckpointReplayTest` starts both histories from the same approval SHA.
Each runs 4, 11 and 2 one-minute tasks, then appends one convergence task.
The T019 rerun supplied adequate simulated readings to the test-only
policy. Counts exclude initial publication of the approval. A push
counts only when the isolated bare remote changes, not once per commit.

| After approval | Immediate baseline | Bounded |
| --- | ---: | ---: |
| Task commits with check, ID, issue and checkbox verified remotely | 18 | 18 |
| Other commits | 6 | 2 |
| Task pushes | 18 | 8 |
| Other pushes | 6 | 2 |
| Total pushes | 24 | 10 |
| Sessions | 5 | 1 |
| Restarts per completed task | 4/18 | 0/18 |
| Replayed tasks (uninterrupted) | 0 | 0 |
| Stops | 2 phase ends, 1 ten-task limit, 1 follow-up, 1 completion | 1 completion |

The eight batches contained 3, 1, 3, 3, 3, 2, 2 and 1 tasks. Both runs
published the appended follow-up and final ledger separately. Removing four
pause publications and ten task pushes accounts for all 14 fewer updates.

Separate interruption trials: after a rejected push and lost checkout,
T003 remained confirmed and two tasks replayed; losing a full batch replayed
three. Losing only the acknowledgement left T005 confirmed and replayed
none. Duplicate wake-up, manual takeover and a competing writer yielded
without overwriting the branch. These trials aren't part of the timing run.

Actions runs and runner minutes per task are **unavailable**, not zero.
The [#201 report](../../docs/actions-latency.md) ran on its example snapshot,
but neither replay history has corresponding Actions jobs. The fixture invokes
neither #205 event routing nor #206 refresh coalescing; no savings from
either are attributed to checkpointing. This is not a live cost estimate.
