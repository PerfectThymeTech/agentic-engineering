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
4. Before rollout, validate on a maintainer-authorized test PR with trusted
   default-branch workflows. Capture run IDs, attempts, reviewed and checked
   revisions, times and effective merge-box results without raw logs.
   Confirm no pass before publication. Before a replacement starts, verify
   the current required PR and active queue attempts completed with failure
   for the pending reservation and no competing success. A queued rerun
   is insufficient. Confirm two body-only blockers remain actionable with no
   follow-up event, and only the final disposition permits success. Verify
   the corresponding queue result using maintainer-provided queue evidence.
   No agent enqueues or merges. A dispatch or label is not acceptance.
5. Upgrade reader, triage and sweep support together with compiled workflows
   on the trusted branch; update open branches before relying on the new
   publisher. Reconcile old PRs, requesting `sdd:re-review` for unverifiable
   records even on the same head. Retain unresolved history. Stop rollout
   if real required results diverge from replay, if the publisher cannot
   produce verifiable receipts, or if permissions would have to increase.
