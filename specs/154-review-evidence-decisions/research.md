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
