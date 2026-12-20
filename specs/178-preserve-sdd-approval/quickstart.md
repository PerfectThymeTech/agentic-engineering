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

## Installation checks

Run `python3 -m unittest tooling.tests.test_gates.GateScriptsSourceTest tooling.tests.test_gates.SddGatesTest tooling.tests.test_reapproval tooling.tests.test_validator_tasks tooling.tests.test_agent_rules -v`.
Use temporary trusted repositories representing (a) main before installation
without the verifier and (b) main containing the complete staged evaluator.
Use the candidate only as input, not as the authority for either check.

1. Run the live workflow's existing invocation for the same PR and queue
   cases against both trusted revisions. Expect a passing ordinary feature
   and a blocking plan edit, task rewrite, failed ledger and open review
   independently. Check that a mismatched dispatch stops, and the queue
   still uses PR history, PR-owned paths and its own candidate tree.
2. Verify the mandatory path never invokes the new reader, evaluator or
   automatic reset, even when installed. Simulate a missing mandatory
   harness and expect failure, not candidate code. Check both the source
   and generated guidance. Use a fixture that would fail if the staged
   verifier were called, not just a search for an absent flag.
3. Independently run the staged integration cases below. Expect review
   on missing evidence even when the corresponding mandatory case passed.
   Report the two results separately. No workflow dispatch or live
   activation is needed to demonstrate either result.
4. Inspect the activation prerequisites in the installation documentation:
   a trusted binary invoked by candidate-controlled workflow steps must
   not qualify. Require independent provenance of the actual wiring and
   tested revision before any future activation. Do not enable it here.

## Manual inspection

Only for a separate read-only inspection of the staged CLI, use a test
feature with a verifiable request, authorized answer, both authenticated
boundaries and an independently verifiable complete-coverage guarantee. If
either boundary or the coverage guarantee is unavailable, expect review,
not a retained result; use synthetic controls for the positive case. In a
disposable working tree, run
`python3 tooling/ci/approval.py --feature-dir specs/NNN-slug --pr NUMBER`
with the real feature path and PR number, without `--apply`. Inspect
`git diff` before and after: the comparison must not edit files.

1. Wrap “We keep records for 30 days.” from story 1. Expect retained, the original
   revision, no approval action, and `soft-wrap` with file and line.
2. Also change `30` to `90`. Expect a nonzero result, both values, the
   location and a request to revisit the specification. Remove access to
   the evidence in the synthetic case; expect review, never a new baseline.
3. In the staged PR and queue reports check that the decision and next step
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
paginated reads and an explicit synthetic complete-coverage guarantee. Run
the [fixture oracle](contracts/approval.md#shared-fixture-oracle)
through agent, PR and squash queue. Include a valid direct answer with
both server events and the coverage guarantee, then change only Git dates:
the result must not change. Remove one boundary or the coverage guarantee
at a time and expect an actionable review reason. An exhausted page scan,
elapsed time or Git dates without the guarantee must still return
`review required`.
Before recording, expect verification of publication only, not retention.

Build two real request commits in the temporary PR history. Change each
competing notice identity separately, including wrong design with a real
question and a nonexistent question with a matching writer command.
Expect no inferred settlement. A proven unrelated notice is not competition;
ambiguous linkage requires a direct answer naming the current full R.
Verify that even a correct direct reply cannot override missing proof.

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

After implementation inspect hosted CI and the existing SDD gates for
the **same current head**. Record the head and run links, mandatory gate
result, isolated collection/evaluation results and separate review or
validation blockers in the ledger or PR. Do not expect a live verifier
step or infer a new retention result from a green installation check.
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
commands for preservation of the existing mandatory rules and absence of
live staged enforcement. Record observed results in ledger history,
feature research or the PR, never in tasks.
