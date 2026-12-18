# CI and status contract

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
   parsing the mapping. Use `unittest` results per requested suite: fail
   on load errors, failures, empty discovery, skipped required tests or
   missing completion. Verify actual checkout and recheck target before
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

## Installation and upgrades (E4974826919)

1. **Install full-only in this PR.** Keep the four required names,
   independent reviews, ruleset and queue intact. Run both project suites
   even on drafts, full applicable validation at readiness and on every
   actual group SHA. Verify the named entry, live ref, head and base as
   usual. Defer only the *additional* `require_ready` prerequisite; report
   it as **not active**, not verified. A missing base `ci-ready.yml` and
   differing `ci.yml` must not prevent the installation build's full work.
   Use fixed full commands and ordinary protected CI for installation; do
   not load a candidate controller as trusted policy or treat a digest
   shipped beside it as independent approval. For the pre-controller base
   restrict the fixed full-only installation path to the explicitly reviewed
   legacy base revision, not a failed lookup. Use existing base handoff
   checks and a fresh metadata-only final job, no candidate imports or
   trusted ready-proof issuance. A changed legacy base requires re-review.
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

## Binding and confirmation (E4975040217, E4975131729)

- **Prepare** on a clean runner before tests. Resolve the immutable base
  and event target, selection and input digest. Read the complete ordered
  PR timeline. Bind the latest `ready_for_review`, conversion to draft or
  `reopened` by kind and unique ID (initial opening per the data model).
  Keep the ready ID used for tracked receipts separately. Bind this key
  in `Validation target <binding>` together with the full target, workflow,
  run and attempt. Reject inconsistent state, incomplete history, ambiguous
  ordering or missing IDs. A timestamp cannot resolve ties. Never re-stamp
  an earlier event as a reopen. Bind the named entry in queue work too.
- **Execute** on a different runner under non-required `Project execution`.
  Assert the actual checkout and prepared binding before `Build and test`.
  Run the fixed suites as distinct workflow steps with independent exit
  results. `Build and test` runs latency; `Duration suite` runs for full
  selection even after latency failure, provided setup and checkout
  succeeded and the run was not cancelled. No `continue-on-error` or
  unconditional pass markers. Isolate each test process from runner
  commands, credentials, control files and the other suite's workspace;
  no token-bearing control step follows tests on this runner.
- **Confirm** on a fresh hosted runner, the sole owner of `Project checks`.
  Use only read access and trusted controls fetched anew at the verified
  base (default-branch push: its trusted commit; initial installation:
  fixed metadata checks above). Never execute the tested
  checkout or reuse an execution workspace, cache, artifact, environment
  or test-supplied output. Inspect complete attempt-specific Actions job
  pages. Require unique expected IDs and roles, source, repository, run,
  latest attempt, head, ordered parents, tree, base, policy, prepared
  binding, checkout assertion and actual selected steps. Check same-attempt
  native routing where applicable, Harness and applicable Dependency work,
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
actual steps; never trust a title alone. For E4974827019, derive each
suite outcome from its own unique execution step after verified checkout
and binding, **without** requiring aggregate or sibling success. Count
only completed successful selected suites as passed. Distinguish failed,
cancelled, skipped, missing and deferred work; missing or conflicting
markers prove nothing. Never borrow across attempts. Preserve failure
even when confirmation or coverage is incomplete. For example, show
`Project checks failed · latency passed · duration failed · full rerun required`
in the summary and link each result to the execution job in details.
Bind queue evidence to the named entry, group
ref, base and exact queued SHA, not merely a matching PR number. Re-read current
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
