# Verification and rollout

From repository root on Linux with Python 3, Bash, `jq`, Git and the CI
tool versions in `.github/workflows/ci.yml`. Offline tests use synthetic
GitHub responses, no credentials or paid dispatch.

1. Start implementation with `python3 -m unittest -v tooling.tests.test_spec_findings`.
   Before the fix, show that the existing gate still allows the replay
   (not an import error). Afterwards require blockers **2 → 2 → 1 → 0**
   across publication, replay with a mirror, and two valid dispositions.
   Assert the required result and instructions at every step.
2. Run `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_triage_decisions tooling.tests.test_sweep_replay tooling.tests.test_spec_findings`.
   Cover [the contract](contracts/review.md) with fake clock and API data:
   delayed successes, bot silence, repeated pushes, partial output,
   advisory-only, legacy, forged or wrong-head reviews, invalid or repeated
   `prior_id` links, missing, mismatched or replayed manifests, invalid mixed
   commands, verified fixes, dismissal and queue evaluation. Assert one
   paid request per eligible head and none on exclusions or duplicate events.
3. Compile changed Markdown with the CI-pinned `gh aw compile`, commit
   generated locks alongside sources and verify `gh aw compile --validate --no-check-update`
   leaves them unchanged. Run `python3 tooling/ci/check_action_pins.py`,
   `python3 -m unittest discover -s tooling/tests -v` and the remaining
   harness lint commands from CI (including actionlint on non-lock YAML).
4. **T013 and convergence:** Use the [format fixtures](research.md#regression-evidence)
   in the offline suites above. Verify the #187 queue shape with distinct
   head, parent and queue SHA, and the #190 publisher suffix with a valid
   synthetic record. Reject unrelated suffixes and mismatched provenance.
   Replay a replacement across sweeps: losing both queue entry and ref
   before failure must not allow PR-only dispatch. Check changed targets,
   missing, stale and competing results, then exactly one mock dispatch
   after all matching failures. Replay step 1 through the gate, including
   silent publication. Check that a missing trusted reader fails closed.
   Record replay results and normal hosted CI run, attempt, revision and
   conclusions in ledger history or the PR. Require green CI and no drift.
   **Live GitHub enforcement: not verified.** No separate live PR, queue
   exercise, enqueue, merge or settings change is part of this verification.

## Separate maintainer rollout

5. Resolve the [bootstrap prerequisite](research.md#default-branch-bootstrap).
   Upgrade reader, triage and sweep support together with compiled workflows
   on the trusted branch; update open branches before relying on the new
   publisher. Reconcile old PRs, requesting `sdd:re-review` for unverifiable
   records even on the same head. Retain unresolved history. Before rollout,
   independently confirm the actual PR and queue checks: no early pass,
   completed failures for every reserved target before replacement with
   no competing success, and success only after the final disposition.
   A dispatch, label or draft check is not proof. Stop rollout
   if real required results diverge from replay, if the publisher cannot
   produce verifiable receipts, or if permissions would have to increase.
