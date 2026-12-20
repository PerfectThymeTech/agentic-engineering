# CI and status contract

> **Historical contract; not the advisory contract.** The
> [Q21 direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884)
> supersedes focused execution for this deliverable. The revised contract
> must keep suggestions non-authoritative, retain mandatory full validation,
> review, readiness, queue identities and evidence, and distinguish actual
> measurements from hypothetical savings. The contract below records the
> deferred execution design and findings; it grants no implementation,
> isolation, installation or activation approval.

## Input and execution

| Event | Owner and required project work |
| --- | --- |
| Draft opened, reopened or synchronized, attempt 1 | `ci.yml`: focused only after activation and if every eligibility check succeeds; otherwise full |
| Opened or reopened ready, subsequent ready pushes | `ci.yml`: full on the current candidate merge |
| Ready without a push, ordinary PR including fork or confirmed untracked and dispatch-ineligible PR | `ci-ready.yml`: full on the current candidate merge |
| Ready without a push, tracked cloud PR | Existing sweep reserves and dispatches `ci.yml` once against the head. No competing validation in `ci-ready.yml`. |
| Re-run all jobs, recovery dispatch or manual dispatch | Full, never rely on the original draft flag. Preserve the unique open PR and branch/head checks for dispatch. |
| Retry one job or failed jobs, including recovery retries | Diagnostic only. Retrying execution runs both suites. Retrying only confirmation fails for lack of current execution. Require **Re-run all jobs** for final success. |
| Default branch push or `merge_group: checks_requested` | Full against the actual push or queue commit. Keep the existing dependency-review applicability rules. |

1. Run selection from the trusted base before importing any PR code. Fetch
   immutable Git objects for the event, verify the live draft, PR identity,
   base, head, checked-out commit and ordered candidate parents. Compare
   the whole merge-base-to-head diff and base-to-candidate diff, not the
   last push. Use NUL-delimited names and statuses, include both rename
   paths and reject ambiguous ancestry, incomplete reads, symlinks and
   mode changes. Require unchanged workflow, selector, mapping, tests and
   shared inputs. Only a single regular-file modification to the mapped
   path qualifies. Missing mapping or any uncertainty selects full.
2. Map to fixed suite IDs `latency` and `duration`, never shell text.
   A reviewed full entry point must remain available independently of
   parsing the mapping. Require independent driver verdicts as specified
   below. Fail on load errors, failures, empty discovery, skipped required
   tests or missing completion. Verify actual checkout and recheck target before
   reporting success. If the intended tree cannot be tested, fail rather
   than pass a different tree. No write token or persisted checkout
   credentials in project tests.
3. Keep `Harness checks`, `Dependency review`, `Project checks` and
   `SDD gates` and the existing `Build and test` step. The ready-only
   workflow uses the same substantive PR steps and shared project entry
   point. Test parity, permissions, SHA pins and timeouts. In `ci-ready.yml`
   require `needs.route.result == 'success' && needs.route.outputs.owner == 'native'`
   in **both** the name selection and execution condition for Harness,
   Dependency and Project checks. Gate preparation and execution the same
   way. The final job uses `always()` **and** that predicate so a native
   prerequisite failure is evaluated, not skipped. For sweep, missing,
   unknown, failed, cancelled or skipped decisions, use distinct non-required
   fallback names and run no native validation. A failed route with a
   `native` output is still failed. Show uncertainty on `Determine validation
   owner` and request reconciliation; never report a skipped required success.
   Do not use a PR-controlled label alone to suppress work.
4. Use the trusted base's read-only checks for the cloud route: active
   automation, same repository, default base, eligible cloud feature,
   verified bot tracking history or a confirmed manual handoff owned by
   the sweep. Before either route claims an untracked manual transition,
   apply the same read-only [dispatch eligibility check](../../../tooling/ci/readiness_github.py#L684-L697)
   against the exact event, head and base. If the reviewed workflow differs
   from the PR's `ci.yml`, dispatch is ineligible. With confirmed absence
   of tracking and reservations, run full native validation instead.
   The serialized sweep must not dispatch for that event. Recheck ownership
   before acting. A failed read, inconsistent tracking or uncertain request
   requires manual reconciliation, never native substitution or a second
   request. Ordinary untracked PRs still run full with automation off.
5. For tracked starts verify the persisted reservation, returned run ID,
   trusted workflow, event, head/base, latest attempt, actual executing
   steps of Harness, applicable Dependency and `Project execution` (including
   verified checkout and `Build and test`) and fresh ready SDD gates as in
   #182. `START_STEPS` must follow execution, not the waiting final job.
   Keep the required-context set for pre-ready checks distinct. Never
   retry a lost receipt. Independent review starts and results stay separate.
6. Isolate draft concurrency from full and queue runs. Reject delayed
   draft completions after conversion, stale event replays and mismatched
   attempts. Require the substantive Harness and applicable dependency jobs
   in the same CI attempt before `Project checks` can report final success;
   use an always-evaluated confirmation job for the owning route and verify dependency job IDs and
   attempts, not just inherited conclusions. On a partial retry, execute
   the full project suite if scheduled **before** rejecting incomplete
   coverage. Report actual results and **Re-run all jobs** as outstanding
   even if every retried job succeeded. Do not expand automatic recovery.
   `SDD gates` remains independently required.
7. Resolve the entry named by the [queue ref](../../../.github/workflows/sdd-gates.yml#L146-L155).
   Under active policy verify that PR's fresh full ready result against its own target. Separately
   run full applicable work on the exact group commit and base, even when
   the commit includes earlier entries. Fail closed on ambiguous identity
   or missing mandatory proof. [ALLGREEN](../../../tooling/repo/rulesets/main.json#L57-L65)
   requires every entry's build to pass; do not infer an entire member list
   or substitute a different entry's success.

## Queue identity (Q17, E4980382403)

Use the same resolver for execution, confirmation and status. Keep the
following checks in **both** rollout stages:

1. For execution use the `merge_group: checks_requested` event's literal
   `head_ref`. Match the entire `refs/heads/gh-readonly-queue/<base>/pr-<N>-<40 hex>`
   with the exact expected base branch and a positive PR number. Preserve
   the opaque suffix as part of the ref; never compare it with a SHA to
   decide which PR head, base or group was tested.
2. For status discover live refs using the exact repository, base and
   `pr-<N>-` prefix, checking complete pages and the same full grammar.
   Resolve the unique live ref and its current tip, then select CI
   `merge_group` work on that exact branch and tip. Do not synthesize a
   branch from the PR head, pick the newest prefix match or require a
   populated run `pull_requests` list. Reject contradictory links.
3. Read the named open, non-draft PR directly. Verify repository, number,
   source repository, actual PR head, base ref and base SHA. Require a
   current queue entry belonging to that PR on that base. Bind its stable
   entry ID and lifecycle, not its position. Check the run belongs to
   that entry, not a prior enqueue; reject older or ambiguous associations.
   Under active policy the named ready proof covers **this PR head**.
4. Independently verify the exact live ref points to the event/run group
   SHA. Verify group base ref and SHA, base ancestry, actual checkout
   commit and tree against immutable Git objects. The group, not the
   member's head, is the tested revision. Bind both identities in the
   prepared target and suite proof. Re-read the entry, PR, ref, group and
   latest attempt before confirming or publishing.

If no entry exists, do not attribute historical runs to the PR. Missing,
incomplete, conflicting or multiple live matches cannot pass execution or
earn current status coverage. Mark previously known mismatches stale and
unverifiable associations unavailable. Do not fall back to an older green
attempt, infer the group from its tree alone or change queue protections.

## Installation and upgrades (E4974826919, E4976373619)

1. **Install full-only.** Keep the four required names,
   independent reviews, ruleset and queue intact. Run both project suites
   even on drafts, full applicable validation at readiness and on every
   actual group SHA. Verify the named entry, live ref, head and base as
   usual. Defer only the *additional* `require_ready` prerequisite; report
   it as **not active**, not verified. A missing base `ci-ready.yml` and
   differing `ci.yml` must not prevent the installation build's full work.
   Before installation, stage the reviewed launcher, drivers, inventories
   and verifier on the protected base independently of the candidate.
   The trusted base must authorize the exact execution and confirmation
   entry points. Resolve them at the immutable base SHA; verify their
   identities and dependencies before use. This is a prerequisite, not
   permission to publish or activate controls. An unprepared base blocks;
   no metadata-only pass, candidate-provided pin, branch override or
   candidate import. This differs from missing *ready producer* workflows:
   the installation still runs both trusted drivers and confirmation
   without requiring or issuing a trusted ready result for itself.
2. **Activate separately.** Only after reviewed workflows, controls and
   compatible readers exist on the default branch may a follow-up reviewed
   policy change enable enforcement. Keep producer workflows unchanged for
   activation. Read the policy at the immutable trusted base, never from
   PR data, labels or job outputs. Exercise enabled behavior offline before
   activation. Require the ready producer's exact workflow ID, path and
   source blob to match the trusted base; require full current proof before
   queue success. Only this state permits draft focusing.
3. **Upgrade without downgrade.** Keep the previous trusted path enforcing
   while staging compatible replacements. Split simultaneous workflow
   edits so an unchanged trusted producer can validate each stage (for
   example, ordinary native conversion via unchanged `ci-ready.yml` for a
   `ci.yml` change, then a ready push via unchanged `ci.yml` for the other).
   Never redirect tracked starts. If no eligible trusted path exists, block
   and restage. Missing, unreadable, ambiguous or mismatched policy, source
   or proof must never switch an active build to installation. Rollback
   disables focusing only. No manual bypass or permission change.

**Behavioral parity is not source authentication.** In T022 check each
producer independently against a fixed event/obligation matrix. Exercise
the effective guards, dependencies, required names, substantive Harness
and applicable Dependency work, checkout and policy binding, trusted driver
calls, full selection, isolated confirmation, failure propagation, pins,
permissions and timeouts. Preserve T020's positive native guards and the
documented event-specific differences. Permit compatible changes such as
a non-authoritative diagnostic step in one producer. Reject omissions,
weaker guards, no-op replacements and unrecognized control changes even
if both files match. A compatible edit never satisfies the separate
exact source comparison for active ready proof.

## Assertion ownership

Keep both original suites complete and mandatory in `Harness checks` in
every tier and rollout stage. Exactly five assertion sites, including each
invocation across variants, require Harness but **not** independent Project
proof:

| Suite and helper | Harness-only assertion | Still independently required in Project |
| --- | --- | --- |
| [Latency: `LiveHandoffTest.collect`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b738d2eb37d41f7b148d4422b471f0f94a087eb6/tooling/tests/test_actions_latency.py#L939-L945) | `self.assertNotIn("PRIVATE", repr(vars(reader)))` | The adjacent `repr(evidence)` privacy check, disclosed results, requests and every other expectation |
| [Duration: `CoverageTest.invoke`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b738d2eb37d41f7b148d4422b471f0f94a087eb6/tooling/tests/test_sdlc_duration.py#L1300-L1324) | `local.assert_not_called()` for the `builtins.open` mock | Exit behavior, stdout/stderr privacy, externally visible request arguments, ordering, prohibited requests and every other expectation |
| [Latency: supplement input](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/tooling/tests/test_actions_latency.py#L336-L349) | `self.assertNotIn("origin", live["events"][0])` in `EvidenceTest.test_supplement_preserves_live_facts_and_can_link_to_live_triggers` | Observed time, returned live and supplied origins, linked actions, coverage, gap count and invalid supplement rejection |
| [Latency: rate-limited permission](https://github.com/PerfectThymeTech/agentic-engineering/blob/69e3950b965fb67004fe8015a05b722d249bc7d6/tooling/tests/test_actions_latency.py#L1002) | `self.assertIn(("permission", ("unknown",), "rate limited"), reader.gaps)` | Both cached and uncached `_writer` results, emitted permission gaps and actual fixture requests or non-calls |
| [Latency: rate-limited run](https://github.com/PerfectThymeTech/agentic-engineering/blob/69e3950b965fb67004fe8015a05b722d249bc7d6/tooling/tests/test_actions_latency.py#L1003) | `self.assertIn(("actions", (34,), "rate limited"), reader.gaps)` | The `_run(34)` result, emitted actions gaps and absence of requests to the driver's `_get_page` fixture |

The last two rows apply only in `LiveHandoffTest.test_rate_limit_skips_uncached_run_and_permission_but_reuses_cached_permission`.
They concern retained state at that instant, not the content of emitted
evidence. An append event cannot prove retention. Do not add a publication
call to that case as a substitute. Independently verify all gaps returned
or emitted by the applicable scenarios, including those with identical text.

The supplement exception applies to the caller's original event only.
A copied input or a returned event cannot establish that original's
non-mutation. The adjacent return-value assertions remain Project work.
Match reviewed assertion identities, not line numbers, text patterns,
helper names alone or classes of mocks. No entire case or variant is
exempt. Verify that the original assertions remain present and exercised
in Harness. Reject a missing or moved obligation, a sixth exclusion, a
scope supplied by the candidate or a Project record claiming any
internal assertion. A missing, skipped or failed Harness cannot pass
confirmation even if all independent Project verdicts succeed.

Project judges only what it observes at the controlled boundary. Inspect
returned evidence and output for disclosures. Host the fixture outside
the subject and check the actual operations it receives, including request
arguments, options, order, multiplicity and prohibited calls. Check each
request before responding; verify non-calls at the end of the case.
Absence of a request proves only absence at that boundary. Never infer
private state or internal mock interactions from output, disk activity,
broker traffic or self-reports. Do not generalize the five sites to other
state or mock expectations; stop on any additional independent observation gap.

### Complete observation inventory

**[P179d Q18 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7848561494).**
Harness runs the unmodified tests, including exact object identity,
mutation, references and mock semantics. Project independently evaluates
the **behavior** of every non-exempt expectation, not the subject's heap.
This is a second way of checking the same requirement, not a second list of
exceptions. A hidden-only change can fail Harness even when all observable
behavior agrees. Either failure blocks confirmation.

For each selected case and variant carry the original predicate, operands,
units, multiplicity, ordering and expected failure through the
[counterpart map](../research.md#project-counterpart-map). The driver
chooses inputs and owns the expected values. Freeze them before transfer,
including nested fixtures. Identify each operation and each comparison
point, including repeated calls and callbacks inside helpers. Multiple
assertions may inspect one result, but each needs its own verdict. A
helper invocation is not a second verdict.

| Route | Driver-owned observation and comparison |
| --- | --- |
| V — value | Evaluate the original predicate on the complete typed return, error or public representation. Preserve field absence versus null, identifiers, units, sequence, sanitized messages and precise exceptions. Derive expected values independently, never from the candidate's answer. |
| L — linked values | Bind the input and successive typed results to the same logical record. Check exposed fields at production and every applicable downstream observation. For example, check cutoff conclusions on exported runs, nested jobs in samples and matching counts independently. For a count-only call do not invent a post-call record: check the exported run and its resulting counts; only Harness asserts what happened to the original reference. |
| O — output destination | Give each invocation a live driver-owned destination initialized from its verified input. Observe ordered writes, replacements, deletions and final contents at completion, including events, actions, gaps and the disclosed representation. Check the resulting data again where consumed. A `None` return, earlier copy, append count or retrospective snapshot from the subject is insufficient. |
| C — capture | Own the scratch inputs and capture exit behavior, output and errors directly. Preserve separate channels or combined ordering as the case specifies. Seal each capture before the next invocation and evaluate all positive and negative report, exception and privacy checks against it. |
| F — fixture | Serve the actual dependency outside the subject. Observe requests before responding, including arguments, options, cursor, host, order, retries and multiplicity. Drive side effects during the specified call; check absent requests only after the observation window closes. Count operations at this fixture, never a candidate call log. |
| D — declaration | Independently inspect the complete declared query set in the verified source as data and compare it with reviewed query expectations. Check transmitted queries and variables separately at F. Reject unresolvable declarations rather than checking only the subset sent. |

Apply every relevant route when a comparison spans sources. For example,
check a report derived from a callback against both the captured text and
the actual fixture interaction. Do not accept two aliases of the same
candidate-controlled value as independent inputs.

**Fail closed:** before running, compare each suite's reviewed expectations
and counterparts in both directions. At execution, require every applicable
point, including finalization of captures and destinations. If no independent
counterpart exists, the mapping is ambiguous or evidence is missing, mark
that obligation `unavailable`, identify the suite, case, variant, assertion
and missing point without raw data, and withhold the affected suite and
final pass. Keep known failures visible. Report all gaps together for a
human decision; do not skip, silently substitute a weaker check, infer
private state or create a sixth Harness-only site.

## Independent suite execution (Q10, E4976519737)

1. **Trusted inventory.** For each suite load a reviewed, nonempty inventory
   from the same trusted revision as its driver. Map every original test,
   parameterized variant and required assertion in `test_actions_latency`
   and `test_sdlc_duration` to a stable identity, fixture and expectation.
   Check the mapping in both directions against the reviewed suites; catch
   drift even at equal counts. Bind Q12, Q14 and Q16 scope and the Q18
   counterpart for every Project expectation before deriving the required
   Project set. Never substitute CLI smoke tests.
2. **Separate the subject.** Run each driver outside a fresh OS isolation
   boundary for its subject. Inside it expose only the verified candidate
   tree read-only, the current input, a disposable scratch area and a
   bounded data channel. Use an unprivileged identity, no external network,
   credentials, runner commands, inherited control handles, access to
   host processes or writable shared state. Do not execute checkout code
   in the driver, including via imports, hooks or deserialization. Discard
   the subject between suites. A subprocess sharing the runner's authority
   is not isolation. Fail closed if the boundary cannot be established.
3. **Judge outside.** The driver chooses each input and evaluates all
   Project assertions itself against bounded, typed observations. For instance,
   compare returned intervals with trusted expectations; serve mock
   requests from a driver-controlled fixture and observe calls, ordering
   and non-calls there. Never accept a reported assertion, call trace,
   count, exit code or verdict from the subject. Reject malformed,
   unsolicited, duplicate, missing or timed-out responses. If the behavioral
   counterpart cannot be observed independently, stop and report the gap.
   This proves evaluation of specified behavior, not arbitrary
   internal control flow in the candidate.
4. **Record each verdict independently.** The trusted driver alone tracks
   executed case/assertion IDs and outcomes. After isolating subject output
   from runner commands, publish a fixed-format, driver-only completion
   record through a workflow step bound to that driver invocation. Its
   `Suite proof` fields are defined in the [model](../data-model.md).
   Use a versioned digest of the canonical record in the step name, not
   raw observations. For success the verifier can independently reconstruct
   the exact expected digest from the scope- and counterpart-bound inventory, all-pass
   Project outcomes and observed attempt identities. A digest alone authenticates nothing:
   require the authorized producer and exclusive driver output channel.
   A failure remains failed without a completion record. Never expose
   private fixture values or parse logs as proof.

## Binding and confirmation (E4975040217, E4975131729)

- **Prepare** on a clean runner before tests. Resolve the immutable base
  and event target, selection and input digest. Read the complete ordered
  PR timeline. Bind the latest `ready_for_review`, conversion to draft or
  `reopened` by kind and unique ID (initial opening per the data model).
  Keep the ready ID used for tracked receipts separately. Bind this key
  in `Validation target <binding>` together with the full target, workflow,
  driver revisions and inventory digests, run and attempt. Reject
  inconsistent state, incomplete history, ambiguous
  ordering or missing IDs. A timestamp cannot resolve ties. Never re-stamp
  an earlier event as a reopen. Bind the named entry in queue work too.
- **Execute** on a different runner under non-required `Project execution`.
  Assert the actual checkout and prepared binding before `Build and test`.
  Run the trusted drivers as distinct workflow steps with independent
  verdicts. `Build and test` runs latency; `Duration suite` runs for full
  selection even after latency failure, provided setup and checkout
  succeeded and the run was not cancelled. No `continue-on-error` or
  unconditional pass markers. Evaluate each suite's proof step independently
  of sibling success. No token-bearing control step follows tests on this
  runner.
- **Confirm** on a fresh hosted runner, the sole owner of `Project checks`.
  Use only read access and trusted controls fetched anew at the verified
  base (default-branch push: its trusted commit). Never execute the tested
  checkout or reuse an execution workspace, cache, artifact, environment
  or test-supplied output. Inspect complete attempt-specific Actions job
  pages. Require unique expected IDs and roles, source, repository, run,
  latest attempt, head, ordered parents, tree, base, policy, prepared
  binding, checkout assertion and actual selected steps. Resolve the
  unique execution job ID from the attempt's jobs, not a subject claim.
  Verify the driver source, step identity and independently reconstructed
  suite proof for each selected suite in that very job. Reject a green
  job without these records, duplicate records or a replay from any other
  job, run, attempt, suite, target or inventory. Check same-attempt
  native routing where applicable, full Harness including all five sites,
  applicable Dependency work,
  and successful execution. Recompute the target and selection independently;
  reread lifecycle, attempt and live refs before success. Fail on missing,
  duplicate, skipped required, stale or conflicting work. Do not wait for
  this job's own conclusion or the run to finish. Record the binding and
  verified execution job ID in a workflow-owned confirmation step.
- **Consume** only the matching successful confirmation, execution and
  completed run for a pass. `require_ready`, `for_pr`, checkout freshness
  and receipt verification use the same lifecycle comparison, including
  a final reread. A previously confirmed dispatch proves only the original
  start; reopening needs a new full candidate, not another dispatch.
  If only pre-reopen proof is visible, show stale work and require fresh
  full validation. An unresolved reservation still blocks substitution.

## Evidence and presentation

Use the [observation fields](../data-model.md). Bind the checkout by a
fixed workflow-owned revision field in the run name plus a successful
checkout assertion validating `HEAD`, its tree and parents against the
event. Cross-check immutable Git objects, workflow source and the attempt's
actual steps; never trust a title alone. For E4974827019, verify each
suite's own driver proof and execution step after verified checkout
and binding, **without** requiring aggregate or sibling success. Never
infer a suite pass from a green step or job alone. Identify the Q12, Q14 and Q16
obligations as Harness-only, never as Project work performed, deferred
or skipped. Preserve the Harness result separately. Distinguish failed,
cancelled, skipped, missing and deferred work; missing or conflicting
markers prove nothing. Never borrow across attempts. Preserve failure
even when confirmation or coverage is incomplete. For example, show
`Project checks failed · latency passed · duration failed · full rerun required`
in the summary and link each result to the execution job in details.
Bind queue evidence to the named entry, actual PR head, live group
ref, base, queued SHA and tested tree, not merely a matching PR number.
Show PR head and group revision separately. Re-read current
identity before publishing. Never use the status renderer to authorize CI.

At each existing managed status refresh, keep the stage and human action,
then show a compact line such as:

> Focused draft · candidate `abc1234` · latency passed · Project checks ↗ ·
> Still required: full project suite at readiness

Expand for per-check fields, outcomes and outstanding work. Construct
links from known repository and numeric IDs, not arbitrary URLs. When
present, accept only bounded, explicitly marked workspace observations
in this feature's ledger history (`validation:` followed by one JSON
object with environment, head, tested commit, suite IDs and outcome).
Treat them as untrusted advisory data; link the versioned ledger. Reject
unknown fields and render only allowlisted values, never arbitrary text,
commands, credentials, exceptions or logs. Missing fields, partial API
pages and offline mode must not erase the gate summary or invent passes.
