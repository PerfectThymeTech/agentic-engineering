# CI and status contract

## Input and execution

| Event | Owner and required project work |
| --- | --- |
| Draft opened, reopened or synchronized, attempt 1 | `ci.yml`: focused only if every eligibility check succeeds; otherwise full |
| Opened or reopened ready, subsequent ready pushes | `ci.yml`: full on the current candidate merge |
| Ready without a push, ordinary PR including fork or confirmed untracked and dispatch-ineligible PR | `ci-ready.yml`: full on the current candidate merge |
| Ready without a push, tracked cloud PR | Existing sweep reserves and dispatches `ci.yml` once against the head. No competing validation in `ci-ready.yml`. |
| Re-run all jobs, recovery dispatch or manual dispatch | Full, never rely on the original draft flag. Preserve the unique open PR and branch/head checks for dispatch. |
| Retry one job or failed jobs, including recovery retries | Diagnostic only. Whenever Project checks retry, execute both suites. Require **Re-run all jobs** for final success. |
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
   point. Test parity, permissions, SHA pins and timeouts. Route before
   emitting required names: on the cloud path use distinct non-required
   names for any skipped routing jobs, never skipped required contexts.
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
   steps of all three jobs and fresh ready SDD gates as in #182. Never
   retry a lost receipt. Independent review starts and results stay separate.
6. Isolate draft concurrency from full and queue runs. Reject delayed
   draft completions after conversion, stale event replays and mismatched
   attempts. Require the substantive Harness and applicable dependency jobs
   in the same CI attempt before `Project checks` can report final success;
   use an always-evaluated project job and verify dependency job IDs and
   attempts, not just inherited conclusions. On a partial retry, execute
   the full project suite if scheduled **before** rejecting incomplete
   coverage. Report actual results and **Re-run all jobs** as outstanding
   even if every retried job succeeded. Do not expand automatic recovery.
   `SDD gates` remains independently required.
7. Resolve the entry named by the [queue ref](../../../.github/workflows/sdd-gates.yml#L146-L155).
   Verify that PR's fresh full ready result against its own target. Separately
   run full applicable work on the exact group commit and base, even when
   the commit includes earlier entries. Fail closed on ambiguous identity
   or missing proof. [ALLGREEN](../../../tooling/repo/rulesets/main.json#L57-L65)
   requires every entry's build to pass; do not infer an entire member list
   or substitute a different entry's success.

## Evidence and presentation

Use the [observation fields](../data-model.md). Bind the checkout by a
fixed workflow-owned revision field in the run name plus a successful
checkout assertion validating `HEAD`, its tree and parents against the
event. Cross-check immutable Git objects, workflow source and the attempt's
actual steps; never trust a title alone. Use distinct fixed completion
steps after successful suite execution for observed coverage. If proof
is missing show the gap. Bind queue evidence to the named entry, group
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
