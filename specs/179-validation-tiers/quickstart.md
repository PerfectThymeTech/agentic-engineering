# Validating advisory draft classification

Run from the repository root with Python 3. No new dependency, workflow
activation or permission is needed.

## Classifier and status tests

After implementation, run the focused status tests:

```sh
python3 -m unittest tooling.tests.test_pr_state
```

The tests must cover the sole mapped path; mixed, unknown, shared and
policy-changing paths; empty, incomplete and ambiguous path inputs; draft
versus ready state; renames; and hostile command-like text. Each case must
prove that advice changes no check, execution or readiness result. Verify
that actual check evidence and remaining work stay separate from the
suggestion.

## Retrospective measurement

Use the candidate cohort and fixed window recorded in
[research.md](research.md#advisory-measurement-sample). For every candidate,
record its complete diff eligibility and inspect available workflow
attempts. Do not drop candidates with missing history or timings; report
them as unknown or unavailable.

For each available workflow run and attempt, capture:

1. queued time (`created_at`), first runner start (`run_started_at`) and
   completion (`completed_at`);
2. queue delay and elapsed execution time separately;
3. actual job intervals, summed as runner time, with cancellation and
   missing job timing retained;
4. the target revision/tree, outcome, run link and attempt.

Report the eligible, ineligible and unknown counts. A zero eligible
population and unavailable timing data are valid results. Do not estimate
focused execution from the placeholder Project job, cancelled workflows,
suite counts or the consumer sample in issue #179. Do not claim a speedup
unless comparable focused and full runs were actually measured on the same
target and inputs.

## Final safety checks

Confirm the eventual feature diff leaves mandatory CI behavior unchanged:

- no new or changed workflow trigger, permission, required check, retry,
  readiness handoff or merge-queue rule;
- no independent execution driver, experimental preparation/confirmation
  path or activation control;
- no advice-derived pass, check conclusion, evidence or readiness claim.

Run the repository's existing Harness and Project checks on the completed
head after implementation approval. Both required outcomes must pass on that
head, in addition to the local commands and `git diff --check`. No code or test changes are authorized by this
guide before the SDD analysis and fresh approval gates pass.
