# Validating the tiers

Run from the repository root with Git and Python 3 on Ubuntu. The two
existing selections are runnable now. Use a clean checkout; neither
command establishes a required remote result.

```sh
python3 -m unittest tooling.tests.test_actions_latency
python3 -m unittest tooling.tests.test_actions_latency tooling.tests.test_sdlc_duration
```

Both must execute tests successfully. The second must include both suites.
After implementation, run the applicable regression modules:

```sh
python3 -m unittest tooling.tests.test_validation
python3 -m unittest tooling.tests.test_validation_evidence
python3 -m unittest tooling.tests.test_readiness tooling.tests.test_supply_chain
python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest
```

## Acceptance replay

1. Use an offline active-policy Git fixture with one isolated edit to
   `tooling/repo/actions_latency.py`. Run the draft and ready paths with
   identical base, head, candidate tree, policy and runner configuration.
   Expect latency only, then latency and duration. Force an omitted suite
   to fail: the full path must fail. Fail the mapped suite: both must fail.
2. Add an unknown or shared path, edit the policy, remove the mapping,
   truncate the diff, rename across the boundary and include command-like
   path and PR text. Expect full selection and no text execution.
3. Replay manual and automatic cloud readiness, ordinary and fork conversion,
   return to draft, re-ready, subsequent push, rerun and dispatch. Check
   [routing](contracts/validation.md), actual jobs and no duplicate request.
   Change `ci.yml` before manual conversion on a proven untracked PR with
   no reservation: expect one native full run and no dispatch. Drop a
   tracked receipt: expect manual reconciliation and no substitute run.
4. Retry just execution, just confirmation, then failed jobs and dependents.
   Verify both suites run whenever execution retries. Confirmation alone
   must reject inherited work without executing checkout code. Even with green
   tests, a partial attempt must leave **Re-run all jobs** outstanding.
   Rerun all jobs and verify only complete current work can pass.
5. Substitute an older successful attempt, empty suite, skipped step,
   new base, different merge tree and different queue SHA. None may pass
   for the current target. Replay entries A and B with builds for A and
   A+B. Each checks its named PR's ready result and tests its own group
   SHA, showing the dependency-review exemption, not a new scan. Fail A:
   a passing A+B cannot satisfy `ALLGREEN` alone.
6. Render the PR block with all environments and outcomes, a local pass
   alongside remote cancellation, invalid links, private markers and
   unavailable inputs. Verify the summary and expanded details against the
   contract, preserved human text and no disclosure.
7. Exercise the real queue verifier with the legacy installation base
   (absent ready workflow, changed CI), installed inactive base and active
   base. Check full work and unchanged protections, never self-trusted
   proof. With enforcement active reject missing or changed producer blobs,
   both changed together, corrupt policy and missing proof. Accept matching
   full proof and staged upgrades via an unchanged eligible producer.
8. For both job names and execution, replay success/native, success/sweep,
   empty, unknown, skipped, cancelled and failed routing, including failure
   with a `native` output. Only success/native emits required contexts.
   A native dependency failure must fail confirmation, not skip it.
9. Replay both mixed suite orders, both failing, missing, skipped and
   cancelled steps. Check the summary and details, actual suite links,
   overall failure and outstanding work. Change the test runner's files
   and supplied outputs; confirm independently on a clean runner. Substitute
   job IDs, bindings, attempts and revisions; none may produce a pass.
10. Keep time, head, base and candidate identical across a reopen. Withhold
    the new run: old proof must fail in status and queue. Supply the correct
    new binding at the same timestamp: both accept it. Repeat for a tracked
    PR, another reopen during verification and incomplete timeline pages.
    No extra request or replacement of the original receipt is allowed.

## Paired measurements

Replay attempt-specific Actions job fixtures for the same change. List
each job that actually acquired a runner, executed suites and duration
(`completed_at - started_at` in seconds). Sum parallel jobs separately,
exclude queue wait, include routing, preparation, execution and confirmation,
mark skipped work and show
cancelled consumption separately. Report focused, full and full minus
focused; label simulated timings. Missing allocation or timestamps mean
incomplete totals, not zero. Record results in `research.md` or the PR.

For real timings use an authorized disposable adopter repository, not
this PR. Open an ordinary mapped draft and mark it ready without pushing.
Verify the same tested tree and record both run/attempt links. Repeat the
comparison with observed jobs and distinguish it from replay. Do not merge
or enqueue for a test; use captured queue fixtures. If unavailable, state
the limitation and make no claim about hosted savings.

## Final checks

Use the pinned environment in [Harness checks](../../.github/workflows/ci.yml)
including its dependency-review fixture. Run:

```sh
python3 -m unittest discover -s tooling/tests -v
python3 tooling/ci/check_action_pins.py
shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh
gh aw compile --validate --no-check-update
```

Also run its `Invoke-ScriptAnalyzer -Path tooling -Recurse -Severity Error,Warning`
and pinned `go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color "${files[@]}"`
with the workflow's non-lock file list. Expect no errors, stale generated
files or unexpected test skips. Check all four required contexts in CI.
