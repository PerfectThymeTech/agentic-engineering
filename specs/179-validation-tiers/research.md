# Validation tiers: decisions and evidence

## Advisory rescope baseline (2026-12-20)

The [Q21 direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884)
supersedes immediate focused execution, not the existing protections or
findings. At main revision `7f46fc7`, the only mapped path
`tooling/repo/actions_latency.py` was added by
[`9ec4833`](https://github.com/PerfectThymeTech/agentic-engineering/commit/9ec4833ce9b12bfc29df7a6343f999a784c06e1e)
in a 14-file change; the main-path history contains no subsequent change to
that file. This is not a qualifying isolated modification. The
[base CI](https://github.com/PerfectThymeTech/agentic-engineering/blob/7f46fc722dd4aeb4199533fc6b0cf2b5adefdf8f/.github/workflows/ci.yml)
runs discovery under Harness, including both suites; its Project build and
test step only prints a placeholder. No comparable measured focused and
full runs establish savings. The local and simulated figures below are not
observed hosted speedups.

The earlier decisions and investigation below remain historical evidence
for any later independent execution. They do not authorize that work in the
advisory deliverable.

## Advisory measurement sample

**Decision:** Use a bounded retrospective frame of repository pull requests
created from 2026-11-20 through 2026-12-20 that GitHub reports as drafts at
the 2026-12-20 snapshot. The query
[`repo:PerfectThymeTech/agentic-engineering is:pr is:draft created:2026-11-20..2026-12-20`](https://github.com/PerfectThymeTech/agentic-engineering/pulls?q=is%3Apr+is%3Adraft+created%3A2026-11-20..2026-12-20)
returned 20 candidates: #247, #236, #150, #147, #136, #134, #129, #126,
#123, #120, #107, #85, #71, #70, #66, #65, #28, #9, #6 and #2. This is the
candidate denominator only; each candidate's historical draft state, full
diff, eligibility and available workflow attempts must be verified before
final counts are reported. Missing history stays unknown, not eligible.

**Evidence:** The only mapped path on `main`,
`tooling/repo/actions_latency.py`, entered in the multi-file #208 change
[`9ec4833`](https://github.com/PerfectThymeTech/agentic-engineering/commit/9ec4833ce9b12bfc29df7a6343f999a784c06e1e);
the main-path history contains no later modification. Base `ci.yml` runs
the reporting suites under Harness, while its required Project build-and-test
step only prints a placeholder. Therefore the base supplies no observed
focused-versus-full Project execution pair. Existing CI job timings may be
reported as actual observations, but they do not prove a tier comparison.
Eligibility within the 20-candidate frame and actual timing availability
remain to be collected; do not report an inferred zero or speedup before
checking the candidate records.

**Measurement rule:** For every available run, distinguish queue delay
(`run_started_at - created_at`) for attempt 1 only, elapsed execution
(`completed_at - run_started_at`) and summed runner allocation from actual job
intervals. Retry queue delay remains unavailable unless an independently
verified attempt-specific origin exists. Retain cancelled attempts and missing values. If a candidate diff, attempt or
timing cannot be verified, report that field unavailable. A speedup claim
requires comparable measured focused and full runs on the same target and
inputs; hypothetical totals, the issue's consumer sample and this branch's
unreviewed experimental execution are excluded.

**Rejected:** Waiting for future drafts, treating all 20 candidates as
eligible, counting the Project placeholder as suite execution, or deriving
saved runner time from estimated suite sizes.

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
| E4980382309 | [Q16 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7847588819): retain the original live event non-mutation check in Harness only. Verify the returned supplement independently. | A driver-held copy stays unchanged even when the original changes; a subject-authored snapshot proves nothing about that original. |
| E4980382403 | [Q17 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7847588819): use the full observed queue ref and fetch the PR head separately. | Constructing the branch from the PR head misses real runs. Inferring the base from one example substitutes another unverified rule. |

### What Q10, Q12, Q14 and Q16 require from the two suites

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
obligation. [Q16](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/specs/179-validation-tiers/questions.md)
adds the non-mutation check on the first caller-owned live event, not the
origin in the returned event. Retain all five assertions in Harness;
exclude only their exact identities from Project proof. Excluding whole
helpers or all mock-related assertions would discard observable behavior.

Base `332def3` has the tests, not independent drivers. A
trusted installation source is therefore a prerequisite, not something
this revision claims exists. Stage the reviewed controls independently
before using them. If isolation or any remaining Project assertion cannot
be preserved, stop rather than widen the five-site exception.

## Whole-suite observability audit

**Baseline:** [latency](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/tooling/tests/test_actions_latency.py)
and [duration](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/tooling/tests/test_sdlc_duration.py)
at `83fdf1f`. Enumerated all `assert*` calls in both syntax trees, including
context managers, mocks, inherited helpers and nested callbacks. Traced
their operands back through aliases, arguments, return values, captures,
fixture responses and later uses. Replayed both modules locally with
in-memory counters at the call expressions. All 221 methods passed, no
skips; all 448 + 414 sites were reached, with 167 + 131 subtest exits.
Five latency sites invoke `assert_invalid`, a helper whose own assertions
are already counted. That leaves 857 direct sites, five Harness-only and
852 requiring Project coverage. These are source sites, **not** a fixed
number of runtime verdicts. The replay is inventory evidence, not a
trusted isolated execution or a substitute for variant-level verification.

| Suite / defining classes | Methods | Sites including helpers | Observation path |
| --- | ---: | ---: | --- |
| Latency: ArgumentsTest, GitHubPagesTest | 15 | 51 | Typed argument values, errors, stream captures, page responses and actual transport requests |
| EvidenceTest, CollectionTest | 21 | 89 | Files and live inputs, returned records, cutoffs, counters, joins, paging and cache reuse; Q16 applies once |
| ComparisonTest, TimingTest, ReportTest | 28 | 113 | Paired outputs, CLI exit and streams, timestamps, sample rows, rates and request order |
| LiveHandoffTest | 24 | 92 | Output parameters, linked evidence, reused readers, permissions and fixture callbacks; three Q12/Q14 sites |
| HandoffReportTest, WorkloadTest | 23 | 103 | Supplied files, in-place evidence enrichment, derived metrics and repeated calls |
| Duration: IntervalTest, IdentityTest | 11 | 45 | Typed endpoints, returned change identities, errors and recheck interactions |
| ReportFixture, PublicationTest, HumanWaitTest | 25 | 107 | Six shared assertion sites in the fixture, query and request validation, rendered rows and ordering |
| ReviewTest, ReadinessTest, AttemptTest, SessionTest | 60 | 191 | Timelines, stateful responses, session pagination, repeated reads and report sections |
| CoverageTest, TransportTest | 14 | 71 | Captured streams, fixture calls and non-calls, GraphQL arguments, cursors and failures; one Q12 site |

`GitHubTestCase`, `ChangeFixture` and `ConcurrentFixture` add setup,
responses and indirection but no separate assertion sites. The five
Harness-only sites ran 1, 56, 1, 1 times at latency lines 346, 944, 1002,
1003 and 9 times at duration line 1307. Preserve every invocation. The
adjacent evidence privacy assertion at latency line 943 also ran 56 times.

### Where the observation point matters

- **Caller-owned values.** Distinguish the object sent into a call from
  the result returned earlier. The nested job at latency 262–268 crosses
  `measure_jobs` inside an `Observation`; runs at 285–289, 303–307 and
  310–313 cross `count_runs` before their conclusions are checked.
  Changing a run after counting leaves the earlier value and counts
  identical but reverses the later assertion. Job samples can also alias
  the input. Check full sample data, not only totals. Duration 24–28
  and 213–217 read captured event/change values after `interval` or
  `recheck`; frozen value types are not evidence about an isolated heap.
- **In-place outputs.** `HandoffReader.add_to` returns `None`. Its seven
  calls (latency 942, 1015, 1080, 1096, 1179, 1466, 1602) feed assertions
  directly and through `collect`, `measure_handoffs` and workload helpers.
  In a replay, clearing events after enrichment changed the event check
  without changing the starting record, return, requests or streams.
  A pre-call copy cannot establish the output, nor can a list of appends
  establish final contents. Preserve events, actions, gaps, representations,
  redaction, repeated calls, ordering and cache behavior.
- **Captured objects and indirect fixtures.** Keep expected records
  immutable outside the subject; do not compare two aliases it can change.
  Capture stdout/stderr, combined ordering, exit and exception details at
  the boundary. Preserve each invocation of helpers, not just test names.
  Driver fixtures own `read_pages`, `_get_page`, transport and pagination
  callbacks, request option checks, denied responses and call history.
  Duration's `ReportFixture.query` assertions at 260/263 were reached by
  88 methods. The `reads` closure at 1391–1400 must count real fixture
  requests; the head change at 1355–1363 must occur during the request.
  Check query definitions as well as sent variables. A stubbed response
  without the corresponding operation, or a final subject-supplied trace,
  cannot establish any of these checks.

### Project counterpart map

[P179d Q18 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7848561494)
resolves O1 by checking behavior at the boundary owned by the driver.
Requiring the driver to reconstruct a Python heap would conflate a public
result with an internal fact. Dropping the entire assertion would lose
observable coverage. Harness retains the exact original checks in both
cases; Project applies the [observation rules](contracts/validation.md#complete-observation-inventory)
below to **every** other expectation.

The tables index the pinned sources in the audit above. For each class,
apply the main route to every direct assertion except the five named
Harness-only sites and the listed overrides. Ranges select assertion
start lines inclusively. These are review locators, not runtime selectors:
bind the reviewed expression and its caller, inputs, variant and occurrence.
Expand `assert_invalid` at each call to the checks in its body. Run the
same rule inside inherited fixtures, generators, loops and callback
invocations. Preserve the original comparison, including all operands;
`+` requires both observations. An unrecognized or changed site requires
remapping, never a catch-all pass.

**Latency** ([source](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/tooling/tests/test_actions_latency.py)).
V = typed value, L = linked values, O = live output destination,
C = capture, F = fixture, D = declaration.

| Defining class | Project sites | Main | Override sites | Independently checked behavior |
| --- | ---: | --- | --- | --- |
| ArgumentsTest | 16 | V | C:46-52,89-91 | Parsed arguments, paths and windows; rejection, exit, usage and disclosure |
| GitHubPagesTest | 30 | V | F:110-121,128,150,173; C:192 | Page records, bounds, errors and gaps; actual methods, endpoints, options and non-calls |
| EvidenceTest | 65 | V | F:230; L:268,289,307,313; C:441-443 | Returned records, origins, counts, cutoffs and invalid supplements; compare the exported run/job, downstream counts and exposed samples, not a claim about a retained input |
| CollectionTest | 23 | V | F:466,470-471,489,494,505,516 | Observable groups, jobs, gaps and spillover; split windows, attempt paths and cache behavior at the fixture |
| ComparisonTest | 42 | C | F:675 | Both report captures, reordering, outliers, partial coverage and shared discovery requests |
| TimingTest | 30 | V | none | Denominators, allocations, sample values, order and reasons |
| ReportTest | 41 | C | F:816,902 | Exit, stdout, stderr, errors, redaction, report contents and absence of network work |
| LiveHandoffTest | 89 | O | F:935,954,966,985-987,1004,1017-1020,1047,1101-1102,1182,1294; V:999-1001; O+V:992-993,1032-1037,1203,1227,1231,1247,1255,1268; C:1190-1192 | Final evidence after each enrichment, including privacy at 943, events, actions and gaps; linked measurements, reader returns, permission and discovery requests |
| HandoffReportTest | 62 | V | C:1420-1426; O:1467-1468; O+V:1469 | Counts, links and timings; compare repeated CLI output, returned baseline text and the enriched action destination |
| WorkloadTest | 41 | V | O:1603-1605; F:1606 | Measured rates and unknowns; independently inspect the final event, gaps and representation after each call and the actual request count |

**Duration** ([source](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/tooling/tests/test_sdlc_duration.py)).

| Defining class | Project sites | Main | Override sites | Independently checked behavior |
| --- | ---: | --- | --- | --- |
| IntervalTest | 21 | V | L:26-28,43,47,62 | Typed timestamps, endpoint values, gaps and overlap. Match keys and references to the driver-supplied facts and returned interval, not object addresses |
| IdentityTest | 24 | V | C:138-142; F:143,154,157; L+F:216-217 | Resolution results and errors, head and merge time from the exposed change, and actual subsequent recheck transactions |
| ReportFixture | 6 | F | C:292,297 | Query, variables, method and revision before responding; captured report exit and exactly one matching row |
| PublicationTest | 29 | C | none | Published revision, stage rows, gaps, ordering and redaction |
| HumanWaitTest | 72 | C | none | Request and answer windows, reviewer waits and exclusions |
| ReviewTest | 59 | C | none | Review rounds, timing, links and missing or contradictory evidence |
| ReadinessTest | 47 | C | F:875 | Readiness and queue rows; verify the driver-owned starting review fixture before the specified insertion |
| AttemptTest | 36 | C | F:1059 | Per-attempt check/job rows and actual commit-list reads |
| SessionTest | 49 | C | F:1157,1208 | Session rows, detail paths and absent requests, including changing archive pages |
| CoverageTest | 36 | C | F:1312-1317,1328,1352,1400; F+D:1318 | Status, partial rows and redaction; request shape, approved query set, changes during requests and the artifact-read limit |
| TransportTest | 34 | V | F:1413-1419,1429,1437,1463,1466,1468,1487,1500,1515; F+D:1467; D:1470-1471; C:1520 | Responses and sanitized failures, actual methods, options, cursor callbacks and non-retries; inspect all query definitions independently of the requests observed |

For L, independently compare the exported record with the expected
fixture and evaluate the subsequent operation's effect on exposed values.
For O, use a new driver-owned output destination per call, including calls
through `collect`. Require the full final observable record and its
representation, not an echo of the expected input. The driver decides
privacy, order and link predicates itself. For F, assertions in `query`,
`request`, `page` and `load` are evaluated as the driver serves the real
interaction. The driver's retained `reads` list must reflect those
operations, not a report about the subject's mock. A fixture precondition
cannot replace its dependent behavior checks.

This accounts for 439 latency and 413 duration Project sites. No additional
site lacks a defined behavioral counterpart in this design. This is not
runtime evidence: a missing, inaccessible or ambiguous counterpart in any
variant must be flagged as unavailable and block completion.

## Queue evidence

[Run 50322554343](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50322554343)
was a `merge_group` run with no `pull_requests` links. Its ref ended in
`pr-221-beb46bd6b4ec8da3bca8a0ad9b4337e6518973bf`;
[PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221)
had head `c25ab9c584d3b28ca09fc535ea5a14f16db7527b`, and the tested group
was `332def3d0abc6ca9b5dc65502214f13660e79b31`. The suffix matched that
commit's parent, not the PR head. Treat it as opaque. Read-only schema
inspection confirmed `PullRequest.headRefOid`, `baseRefOid`, `mergeQueueEntry`
and the entry's `id`, `pullRequest` and `enqueuedAt`. No live queue was
created. Validate the current association rather than depending on a
historical run's optional PR links or inferring identity from ancestry.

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

## Hosted isolation investigation after Q20

**Status:** No supported, independently reviewed replacement has been
established. The [hosted Harness job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50630851062/job/156229075865)
denied the user-namespace UID map and failed five tests. The cause of the
denial is not established. Independent review of the current driver found
no alternative implementation of the required boundary; Project preparation
also lacks independently trusted base controls. Both remain blockers.

**Candidate for independent review, not a decision:** A trusted host driver
could potentially isolate each subject in a fresh Docker container. Docker
documents [namespace isolation and the rootful daemon's authority](https://docs.docker.com/engine/security/):
default capabilities and mounts can provide incomplete isolation, and only
trusted users should control the daemon. A network-disabled container still
has [loopback](https://docs.docker.com/engine/network/drivers/none/); sockets,
handles and mounts require separate scrutiny. A review would have to establish
an independently trusted image and source, effective runtime configuration,
unprivileged identity, read-only verified candidate, disposable scratch,
bounded driver-controlled channel, no host processes, credentials, runner
commands or shared writable state, and no external network. It must assess
host-kernel and daemon risks and verify negative and positive isolation probes
on the actual hosted runner. No image, configuration or hosted proof has been
reviewed or approved, and none was installed or executed for this investigation.

**Other options:** Separate standard hosted jobs get fresh VMs, but do not
alone establish the required live driver-controlled interaction. GitHub
describes [nested virtualization as experimental and unsupported](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners#preinstalled-software-for-github-owned-images).
Another user-namespace sandbox is unproven after the observed UID-map denial.
The [existing contract](contracts/validation.md#independent-suite-execution-q10-e4976519737)
continues to fail closed. No option authorizes installing base controls,
changing permissions, weakening Harness or Project evidence, or activation.
