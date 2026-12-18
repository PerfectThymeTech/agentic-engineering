# Validation tiers: decisions and evidence

## What can actually be focused?

**Decision:** Use a modification to the regular file
`tooling/repo/actions_latency.py` as the single example. Run
`tooling.tests.test_actions_latency` alone or, for full Project checks,
together with `tooling.tests.test_sdlc_duration`. Both exercise shipped
reporting tools. The first module imports only the standard library;
the second report uses its own `sdlc_github` reader. Changes to readers,
tests, configuration, CI or other files never opt into the shortcut.

**Evidence:** On the planning checkout, the two `unittest` selections in
[quickstart](quickstart.md) passed 111 and 221 tests respectively. These
are local observations, not pinned counts or runner-time measurements.
[Harness checks](../../.github/workflows/ci.yml) already discovers both.
The existing project step only echoes text. Replacing it adds real work;
the comparison is between the new tiers, not a claim of savings over that
placeholder or the consumer sample in #179.

**Rejected:** Narrowing Harness checks would reduce duplication but
contradicts Q1. An example application would impose maintenance on adopters
and contradict Q2. A directory glob cannot establish dependency isolation.

## Why separate readiness from ordinary pushes?

**Decision:** Keep `ci.yml` as the sole reserved dispatch target. Route
ordinary readiness on the PR event separately. Keep the tracked handoff in
the existing serialized sweep, including manual readiness. Verify actual
work independently of receiving a run ID.

**Evidence:** [`_existing_ci` and `full_validation`](../../tooling/ci/readiness_github.py)
consult runs of **that workflow**. Even a queued same-head PR run can
prevent dispatch but cannot prove a start. `ReadinessStore` checks bot
ownership, history and edits. `ready_handoff` checks the last transition,
head and holds. [DispatchTest](../../tooling/tests/test_readiness.py) covers
receipt loss, races and skipped jobs. See [Q4](spec.md#clarifications).

**Rejected:** Adding an unconditional ready trigger to `ci.yml` competes
with the receipt path even if jobs skip. Dispatching all PRs by branch
doesn't cover forks and would require more write access. A reusable
workflow call can prefix required job names. Use a separate ready-only
entry with exact names for ordinary runs and parity tests against `ci.yml`
rather than depending on a changed ruleset or duplicating consumer commands.

## What can a reviewer trust?

**Decision:** Keep machine decisions in CI. Render a bounded snapshot from
run, attempt, job and checkout facts; display supplied workspace evidence
separately. Use the existing status writer, not a second PR editor.

**Evidence:** [`check_evidence`](../../tooling/ci/status_block.py) currently
selects safe links by check name on the head; it does not prove coverage.
[`_revision`](../../tooling/ci/ci_recovery_github.py) distinguishes the
tested checkout from merge parents and workflow source. [#154](../154-review-evidence-decisions/contracts/triage.md)
keeps local observations distinct. The [ruleset](../../tooling/repo/rulesets/main.json)
requires all four contexts and an independent queue build.

**Rejected:** Latest green by name or time can combine unrelated targets.
Run titles alone are not checkout proof. Log scraping risks exposing private
data. A cache, new provider or new permissions are unnecessary.

## Review decisions: why the contract changes

These are design conclusions from the [five discussions and maintainer
directions](spec.md#clarifications) at `0140820` and `c987730`, not evidence
of repairs.

| Finding | Decision and rationale | Rejected alternative |
| --- | --- | --- |
| E4974826919 | Stage full-only installation before activating the extra queue check. The base lacks `ci-ready.yml` and has a different `ci.yml`; neither can produce base-matching proof for its own installation. T018 solved an import problem, not workflow trust. | A PR-supplied digest cannot authorize its own workflow. Even a separately maintained pin adds a second trust path. A ruleset bypass drops existing protection. |
| E4974827019 | Give each suite an independent execution result. Aggregate failure used to skip both completion markers and hide a passing sibling. | Assuming no coverage loses useful facts; trusting unconditional markers or a test-written summary invents coverage. |
| E4974914217 | Gate names and execution together. An empty owner is not `sweep` but is not `native` either. | Guarding execution alone can publish a skipped required context. Accepting an extra failed context interferes with the reserved dispatch. |
| E4975040217 | A new runner confirms the result. Tests can alter files outside the checkout without changing Git status. | Rehashing the controller or switching users on the test runner still shares machine state. Giving execution the required name would allow success before confirmation. |
| E4975131729 | Keep the receipt's ready event and the latest lifecycle identity separately. Reopening changes only the latter. | Timestamp ordering can accept stale work on ties; rejecting every tie discards valid fresh work. Reusing a receipt for the reopen conflates two obligations. |
| E4976519737 | Q10: separate judging from the subject, then independently verify that execution. The [recorded probe](https://github.com/PerfectThymeTech/agentic-engineering/blob/c987730c1f8b4e195772fd989cca59bb4cd12ff1/specs/179-validation-tiers/questions.md) obtained a successful result with no test execution. | Moving the same claim to another descriptor, log, artifact or fresh job does not give it independent provenance. A smaller smoke suite would lose coverage. |
| E4976373619 | Compare each workflow with the same mandatory behavior. Test compatible one-producer changes and incompatible changes separately. | Byte equality across producers prevents staged changes. Semantic equivalence alone cannot authenticate the producer of a particular result. |

### What Q10, Q12 and Q14 require from the two suites

At `c987730`, [latency](../../tooling/tests/test_actions_latency.py) and
[duration](../../tooling/tests/test_sdlc_duration.py) import the tested code
into the process making assertions. The 111 and 110 test methods include
parameterized inputs, negative cases, mock call expectations and absence of
side effects. Matching those counts does not establish equivalence. The
driver must own each Project expectation, including the observation of
requests and non-requests at a controlled boundary. A subject reporting
its own call history is not an independent observation.

The [Q12 replays](https://github.com/PerfectThymeTech/agentic-engineering/blob/b738d2eb37d41f7b148d4422b471f0f94a087eb6/specs/179-validation-tiers/gates.md#history)
found opposite internal verdicts for identical external results. A driver
can check disclosed evidence but cannot reconstruct private reader fields
from that evidence. A mock can receive a call without a disk operation
or request to an external fixture. Independent feasibility review found
no trusted runtime observer for these facts in the current environment.

**Decision:** [Q12](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7845429240)
keeps those two assertions mandatory in the original Harness runs.
[Q14](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7846474555)
adds exactly two retained-state memberships. The [rate-limit test](https://github.com/PerfectThymeTech/agentic-engineering/blob/69e3950b965fb67004fe8015a05b722d249bc7d6/tooling/tests/test_actions_latency.py#L995-L1004)
reads the reader's current list before any publication. In the
[differential replay](https://github.com/PerfectThymeTech/agentic-engineering/blob/3d44d99bbd7d635c846800c3153e0fdf65530bb4/specs/179-validation-tiers/questions.md),
removing either entry changed its verdict without changing observed
appends, requests or returns. Checking later publication tests a different
obligation. Retain all four original assertions in Harness; exclude only
their exact identities from independent Project evidence. Excluding whole
helpers or all mock-related assertions would discard observable behavior.

Base `332def3` has the tests, not independent drivers. A
trusted installation source is therefore a prerequisite, not something
this revision claims exists. Stage the reviewed controls independently
before using them. If isolation or any remaining Project assertion cannot
be preserved, stop rather than widen the four-site exception.

## Paired replay (2026-12-18)

Historical pre-revision topology only. Repeat the comparison with all new
job allocations before drawing conclusions about the revised design.

**Observed locally:** `python3 -m unittest tooling.tests.test_validation.PairedExecutionTest`
passed all four cases. On the isolated `actions_latency.py` edit, the draft
ran 111 latency tests and deferred duration. The ready run on the same
candidate ran 111 latency and 110 duration tests. Injecting a latency
failure failed both tiers; a duration failure failed only the full run.

**Simulated Actions timings:** `python3 -m unittest tooling.tests.test_validation_evidence.RunnerComparisonTest`
replays that isolated edit with the same head, base/policy, merge commit,
tree and `ubuntu-latest` configuration within the pair. The table covers
the two CI workflows only, not independent SDD gates or reviews.

| Attempt | Jobs allocated (seconds) | Project suites | Runner-seconds |
| --- | --- | --- | ---: |
| Draft 101 / 1 | Harness checks 30, Dependency review 7, Project checks 8 | latency | 45 |
| Ready 102 / 1 | Determine validation owner 4, Harness checks 30, Dependency review 7, Project checks 13 | latency, duration | 54 |

Full minus focused is **+9 simulated runner-seconds**. This sums each
job's end minus start, including overlapping jobs and routing, not queue
wait. Neither attempt was cancelled. In separate cancellation replays,
13 seconds of the 54 were cancelled work after allocation, versus 0 of
41 before allocation. Neither yields a completed pair. Missing allocation
or timestamps leave totals incomplete; mismatched targets have no delta.

No authorized disposable adopter repository was available for a hosted
pair. These numbers are neither observed GitHub timings nor a savings estimate.
