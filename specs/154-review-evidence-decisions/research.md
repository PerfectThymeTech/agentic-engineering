# Research: what a triage round knows

## Check identity

**Decision**: Separate association, tested checkout and patch state. Use
repository workflow identities for CI and SDD gates and named jobs, newest
attempt first. Record unavailable data rather than assuming a checkout.

**Rationale**: [Round 9](https://github.com/PerfectThymeTech/agentic-engineering/pull/144#issuecomment-7710654017)
reported 11 local failures. [CI](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49367256211)
was a `pull_request` run with `head_sha=325b63115c22138ea5e4e346e300188a50d2dafd`
and empty `pull_requests`. Its Harness job also reports that SHA but
`.github/workflows/ci.yml` uses default checkout on the pull request.
That association alone does not prove an exact-head checkout. Harness also
installs PSScriptAnalyzer and checks out the dependency-review action.
[SDD gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49367256480/job/151930204328)
failed independently. The ledger push was `1ac27ba`, not `325b631`.

**Rejected**: Inferring success from a name or the overall workflow;
discarding failures when local files differ; guessing which prerequisites
caused the last two failures; checking out untrusted instructions.

## Decision provenance

**Decision**: One bot index, stable IDs derived from original review
comment IDs, and a version bound to live thread state and revision. Pass
only an untrusted response locator into the round. Preserve the actual
response as a separate source, with a link in the safe-output reply.

**Rationale**: `sdd-triage-sweep.yml` already sees new human PR comments
and serializes writes per PR. `triage_sweep.py` paginates, validates
writers and counts unresolved escalations for gates. The pre-check and
lock have no contents permission. The agent setup already has read-only
contents and PR access. Reuse those boundaries, not a PR-supplied script.
The generated safe-outputs condition checks for an agent not *skipped*;
a validation failure must also prevent grouped publication.

**Rejected**: Treating a footer or quoted summary as human authority;
posting under a person's token; numbering by current position (IDs shift);
processing a valid subset of an invalid group; using a label as consent.

## Handoff and refresh

**Decision**: The original-thread escalation carries the work and recheck
instruction. The sweep links it; a fresh authorized inline reply triggers
verification. The round's safe-output reply depends on the push for a fix.

**Rationale**: The agent profile already prohibits workflow edits and calls
for suggestions. The workflow re-creates commits when pushing. The local
commit ID cannot be treated as the landed revision. The finish job already
matches the round by bot, last footer, run and attempt.

**Rejected**: Opening another PR, expanding tools, dispatching another
environment, moving work to a different branch, or treating ordinary pushes
and manual thread resolution as consent.

## Quickstart results - 2026-12-15

On the implementation at `acbb0dd`, including main through `023e26c`:

- `python -m unittest discover -s tooling/tests -p test_triage_decisions.py`:
  20 passed. A three-item index selected exactly two entries. Changed
  unselected context, tied or edited commands, blocked authors, replay
  and incomplete publication failed closed. Rechecking the blocked
  decision three times did not duplicate it or dispatch work.
- `python -m unittest discover -s tooling/tests -p test_gates.py`: 126
  passed, no skips. A temporary checksum-verified jq 1.8.2 enabled both
  previously skipped Bash finish-job scenarios. A push alone did not
  resume a handoff; a fresh inline decision required current proof.
- `python tooling/ci/check_action_pins.py`: passed for all 17 files.
  `gh aw compile sdd-review-triage --validate --no-check-update` passed
  without warnings and reproduced the lock byte-for-byte. Jobs, permission
  grants, actions, containers, secrets and MCP tools matched main. The
  safe-output guard runs after detection and before the first handler.
  `git diff --check` passed.

Read-only checkout logs for #144 showed merge `131d081` for Harness
and Project checks, and head `325b631` for SDD gates. The actual finish
renderer replayed with those job records kept all three links and the 11
local failures separate, and labeled the `1ac27ba` push unverified by them.
The Project job was a placeholder, not evidence of application coverage.
The individual checks and mobile layout were inspected using fixtures;
there was no live agent dispatch, GitHub Mobile device test or PR write.

## Isolated live exercise and follow-up

The [disposable worksheet](https://github.com/PerfectThymeTech/agentic-engineering/pull/168)
used the triage files from `fc6e89e` unchanged on a separate branch.
[One real triage run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49607906132)
produced three genuine editorial escalations, a signed worksheet-only fix,
and a [report](https://github.com/PerfectThymeTech/agentic-engineering/pull/168#issuecomment-7745904926)
that did not transfer pre-fix success to the push. The ordinary autonomous
resolution preceded its reply. The test PR was closed unmerged and its
branch deleted before work resumed on this PR.

The [sweep](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49607643080)
used main for dispatch. Main did not contain the decision helper; there
was no real published index. Two read-only checks of the genuine two-ID
comment confirmed author permissions and the original unedited source
but correctly found no usable claim. This does **not** establish successful
grouped dispatch, single-use enforcement after live consumption, or a
live handoff recheck. Those paths remain fixture-tested.

After integrating main, the isolated helper imports failed without
`continuation_wait.py`. Both trusted downloads now include that dependency.
The maintainer chose verification-only `resolve` rounds: no push, even for
the ledger, and separate processing for unrelated work. The validation
tests reproduced a push under `resolve`, an escalation replacing a `reject`,
an acknowledgment with the wrong resolution dependency, and operations
outside the locked targets. All now fail closed. Conversely, a two-item
or full 30-item selection survived overflow, and authenticated rejections
cleared only the audited entries. Tests cover these cases and partial
publication without replay. The six affected test modules passed 262
tests locally, including the continuation and metadata integrations.
