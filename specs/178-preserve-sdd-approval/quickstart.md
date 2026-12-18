# Validate approval retention

Run from the repository root with Python 3 and Git. The focused checks
use `unittest`, temporary repositories and synthetic GitHub responses.
No live approval, network, extra package or credential is needed for tests.
The new cases below are expected **after implementation**, not at planning.

## Focused checks

```bash
python3 -m unittest tooling.tests.test_reapproval -v
python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.SddGatesTest tooling.tests.test_gates.NotifyTest -v
python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_pr_state.StatusBlockTest -v
```

Run one [fixture matrix](contracts/approval.md#shared-fixture-oracle) in
the first module. For each case create a design commit, request commit,
authenticated response record and approval transition. Apply the candidate
to a working tree, PR and synthetic squash queue. Assert the three decisions
and expected resets, not just return codes. Verify the original approval
survives two reflows but not a number change followed by a reflow. Repeat
with a queue-only change; it must block even when the PR tree would pass.
The remaining modules check task, ledger, notification and status integration.

## Manual inspection

On a test feature with a real approval request and authorized answer, use
an authenticated read-only GitHub session. In a disposable working tree,
run `python3 tooling/ci/approval.py --feature-dir specs/NNN-slug --pr NUMBER`
with the real feature path and PR number, without `--apply`. Inspect
`git diff` before and after: the comparison must not edit files.

1. Wrap “We keep records for 30 days.” from story 1. Expect retained, the original
   revision, no approval action, and `soft-wrap` with file and line.
2. Also change `30` to `90`. Expect a nonzero result, both values, the
   location and a request to revisit the specification. Remove access to
   the evidence in the synthetic case; expect review, never a new baseline.
3. In the PR and queue job summaries check that the decision and next step
   precede details, validation is separate and unrelated failing checks or
   unresolved reviews remain blocking. No merge is needed.

## Review rechecks

Keep two checks distinct. For this local build, inspect the trusted SDD
record of the new human answer for this exact design and request, not the
old answer or a candidate verdict. Without it, do not start. With it,
development can proceed under the existing gates even if runtime events
are unavailable. Separately verify that the runtime evaluator returns
`review required` for either absent event, even with that same answer.
Do not start an implementation session or publish a test approval to
perform this dry check.

Use the focused commands above plus
`python3 -m unittest tooling.tests.test_gates.GateScriptsSourceTest tooling.tests.test_convergence -v`.
Exercise both workflow steps in a disposable checkout with synthetic
paginated reads. Run the [fixture oracle](contracts/approval.md#shared-fixture-oracle)
through agent, PR and squash queue. Include a valid direct answer with
both server events, then change only Git dates: the result must not change.
Remove one boundary at a time and expect an actionable review reason.
Before recording, expect verification of publication only, not retention.

In temporary histories, insert a pause and two ledger-only logs after C.
Verify C stays the first approved child of the pending request, including
when a distinct later question follows. Change each design artifact in an
intermediate commit, then restore the original bytes. Expect the original
offending SHA, path and earliest reset, including a nested contract rename
and a merge that reverts a material edit. Repeat with only legal edits and
expect retention when both boundaries are proven. Remove an intermediate
object and expect review. Repeat from a fresh verified baseline to check
that a superseded window is not reused.

Use a harmless helper fixture to rewrite a disposable ledger from approved
to pending. Assert the initial approval decision was made first and the
change blocks even on a draft. Simulate a failed permission read followed
by a valid one: require a complete reader handoff and review on an unknown
decisive role. Inspect the status block for the exact question at R after
an unrelated push; no short approval shortcut. Check ordinary prompts too.

After implementation inspect hosted CI and SDD gates for the **same
current head**. Record the head and run links, collection result, evaluator
decision and separate review/validation blockers in the ledger or PR.
Do not infer a pass from a skipped, stale or absent run. Use synthetic
queue coverage without enqueuing, changing permissions or activating services.

## Existing CI

Use `.github/workflows/ci.yml` for the runner setup and pinned versions:
`python3 -m unittest discover -s tooling/tests -v` with its dependency-review
fixture, `shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
`Invoke-ScriptAnalyzer -Path tooling -Recurse -Severity Error,Warning`,
`python3 tooling/ci/check_action_pins.py`, actionlint on non-lock workflows
and `gh aw compile --validate --no-check-update`. Expect no test failures,
pin or lint errors or lock drift. Dependency review and Project checks
remain independent. After Spec Kit sync, compare committed skill SHA-256s
to `.specify/integrations/copilot.manifest.json` and inspect generated
commands for the same guard. Record observed results in ledger history,
feature research or the PR, never in tasks.
