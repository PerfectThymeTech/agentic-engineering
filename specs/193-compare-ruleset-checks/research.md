# Evidence and decisions for #193

## Which rules count?

Use [Get rules for a branch](https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch).
It returns active rules from both repository and organization rulesets, not
disabled or evaluate-only ones. It can return rules even for a nonexistent
branch, so obtain `default_branch` from the target repository rather than
assuming `main`. A successful run like [#188's Dependency review](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49840496031/job/153572494159)
is not enforcement evidence. Use [the issue's snapshot](https://github.com/PerfectThymeTech/agentic-engineering/issues/193)
as a fixture, not an assertion about today's settings.

## How do we know the result is complete?

Use [GitHub CLI pagination](https://cli.github.com/manual/gh_api) with
`--paginate --slurp` as in `tooling/ci/ci_recovery_github.py` (`pages`).
The [CLI wraps pages in an outer array](https://github.com/cli/cli/blob/a4265f10a27d1c1a78acab8f1eb01f8e18bd7839/pkg/cmd/api/api.go).
Check success and every page before reducing. Filtering only check names
would discard evidence of invalid rows and conflate no output with an empty
policy. Trust GitHub's pagination links; this is not an atomic snapshot
across concurrent edits. Rerun after changing the default branch or policy.

## How do we identify checks?

The [GitHub ruleset schema](https://github.com/github/rest-api-description/blob/main/descriptions/api.github.com/api.github.com.yaml)
defines a required string `context` and optional integer `integration_id`
for a status check. The [checkout](../../tooling/repo/rulesets/main.json)
omits the latter. Treat omission as unrestricted and positive integers as
provider IDs. Don't transfer classic protection's `app_id` sentinel to this
field: an explicit null or nonpositive value is not a documented ruleset
provider identity. Prefer `UNKNOWN` to guessing. The CI recovery helper
also considers classic protection, so importing it would change the scope.

## What should the caller see?

Follow the [three human decisions](spec.md#clarifications) and
[existing preflight convention](../../docs/setup.md#read-only-setup-and-upgrade-preflight).
`Doctor.read` fails mandatory inputs, so the optional baseline needs a
non-failing read with the same safety checks. `Doctor.check` records failures
without resetting earlier ones. A confirmed addition merits `VERIFIED` with
an explicit difference label, not `UNKNOWN` or a failing exit.
