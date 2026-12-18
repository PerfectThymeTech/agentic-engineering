# Validating the tiers

Run from the repository root with Git and Python 3 on Ubuntu. The two
existing selections are coverage baselines, not trusted driver verdicts.
Use a clean checkout; neither command establishes a required remote result.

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
   A+B. With enforcement active each checks its named PR's ready result and tests its own group
   SHA, showing the dependency-review exemption, not a new scan. Fail A:
   a passing A+B cannot satisfy `ALLGREEN` alone.
6. Render the PR block with all environments and outcomes, a local pass
   alongside remote cancellation, invalid links, private markers and
   unavailable inputs. Verify the summary and expanded details against the
   contract, preserved human text and no disclosure.
7. Exercise the real queue verifier with trusted installation controls
   but absent ready workflow and changed CI, then installed inactive and
   active bases. Check full work and unchanged protections. Remove the
   trusted drivers or replace them with candidate copies: installation must
   block. In active mode test each compatible one-producer change with the
   other unchanged eligible producer supplying exact proof. Reject weaker
   behavior even in identical files, changed proof sources, both producers
   changed together, corrupt policy and missing proof.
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
11. Compare the scope-bound inventories with all original cases, variants
    and assertions. Require full Harness and independent Project coverage
    except at the [five Q12, Q14 and Q16 sites](contracts/validation.md#assertion-ownership). Omit,
    duplicate or swap one assertion at equal total count. Exercise empty,
    skipped, interrupted and contradictory results, unobservable effects
    and claimed completion with zero exit and no work. None may pass.
    Confirm a complete positive case for each suite and both together.
12. Verify the isolation boundary denies subject access to controls and the
    verdict channel. Present a successful job with no driver proof, then
    replay valid proof under another job ID in the same attempt, another
    attempt, suite, inventory, driver revision and target. Check rejection
    in confirmation, status and queue. Recheck both mixed outcomes with
    only the independently proven sibling counted.
13. Replay each Q12 site across variants. Vary only private reader state
    or a mock-only `open` call while preserving external results. Harness
    must catch each failure and prevent final success; Project must make
    no claim about those internal facts. Fail a disclosure in returned
    evidence or output and change an external request with Harness green:
    each must fail independent Project proof. Reject removing a Harness
    assertion, excluding an adjacent assertion, excluding a whole helper
    or replaying proof under a different scope at the same total count.
14. For Q14, drop the retained permission and actions entries one at a
    time after identical append events. Each must fail Harness and block
    confirmation. In separate fixtures change a returned or emitted gap,
    a cached or uncached return, a request option, the request order or
    an expected non-call. Each must fail independent Project proof even
    with green Harness. Reject a sixth exclusion or swapping an emitted
    gap for a retained membership. The complete rate-limit case must run.
15. Add `origin` to the original live event after computing the supplement.
    Hold returned data and fixture interactions constant. Harness must
    fail, even though the driver's copy did not change. Separately change
    returned origins, time, actions, coverage, gaps or invalid-input handling:
    Project must fail each. Reject exemption of the whole test or helper.
16. Replay the [queue example](research.md#queue-evidence) with distinct
    suffix, PR head and group SHA, no run PR links and a verified live
    entry. Exercise status and execution together in both policy states.
    Require full work on the exact group and, when active, proof for the
    independently resolved PR head. Change one identity at a time, including
    re-enqueue, PR force-update, ref movement or deletion, wrong base, same
    tree on another commit, conflicting links, duplicate prefix matches,
    incomplete pages and a superseding attempt. None earns current coverage.
17. Reconcile the [whole-suite audit](research.md#whole-suite-observability-audit)
    by case, variant and assertion identity. Exercise a nested input reused
    after counting, evidence populated in place with a `None` return, a
    changed captured stream, a suppressed callback, mutated fixture data,
    an option mismatch and a repeated cursor. Hold adjacent outputs and
    totals constant. Compare each observable counterpart independently;
    leave exact same-object and in-memory checks in Harness. A purely
    private change need not change a Project result but must still block
    final success if Harness fails.
18. Expand the [counterpart map](research.md#project-counterpart-map)
    over both complete suites. Confirm 439 latency and 413 duration
    non-exempt direct sites at the audited revision, with separate records
    per variant and occurrence. Swap points at equal count, omit the
    final output after a `None` return, drop a combined capture or skip
    one inherited callback. Each must expose the affected identity and
    missing point as unavailable, preserve sibling evidence and prevent
    a pass. A map alone is not execution proof. Never accept a sixth
    exception or use a private snapshot to fill a gap.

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
