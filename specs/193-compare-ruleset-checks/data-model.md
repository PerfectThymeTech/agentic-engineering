# Comparison model

## Evidence

- **Target**: the validated `OWNER/REPO` argument. Project `Target.owner.type` and
  `Target.default_branch` together as JSON from the existing repository GET. Validate
  them independently: a missing branch must not break organization lookups.
  Reject empty, malformed or unsafe branch names (including dot segments,
  wildcards and controls); encode the whole branch with `quote(..., safe="")`.
- **Expected** (`Expected.target`, `Expected.enforcement`, `Expected.conditions`,
  `Expected.rules`): parse the working copy of `tooling/repo/rulesets/main.json`.
  Require an active branch ruleset with unambiguous default-branch targeting
  (template `~DEFAULT_BRANCH` with no exclusions, or an explicit matching
  `refs/heads/<branch>` with no exclusions). Unsupported conditions, unreadable
  input, missing check rules or an empty local check list mean unknown.
- **Effective** (`Effective.pages`): use `Doctor.run` with `live=True`, `gh api --method GET
  --hostname github.com --paginate --slurp` and
  `repos/OWNER/REPO/rules/branches/<encoded-branch>?per_page=100`. Require
  successful, nonempty outer JSON array of rule arrays. `[[]]`, only unrelated
  rules or valid empty remote check lists establish zero required checks.
  No pages, timeouts, nonzero exit (even after partial output), malformed
  JSON or any invalid page invalidate the comparison.
- **Rules**: require objects with nonblank string `Rule.type`. Ignore unrelated
  types. Each `required_status_checks` rule needs an object `parameters`
  containing a `Rule.parameters.required_status_checks` list of objects. Reject ambiguous
  input such as duplicate JSON fields, unsafe text or invalid check details;
  never drop bad rows and compare the remainder. Other dimensions such as
  branch freshness do not participate.

## Normalization and comparison

Use an in-memory map from exact, nonblank string `Check.context` to a set of required
positive integer integration IDs (not booleans). An existing key with an
empty set means **any provider**; a missing key means **no check**. An omitted
`Check.integration_id` adds the context but no restriction. Any other present value
besides a positive integer is ambiguous. Union all rules on each side, ignoring
duplicates: unrestricted plus pinned still requires the pin.

| Expected | Effective | Finding |
| --- | --- | --- |
| Absent | Present | Additional check, with provider(s) |
| Present | Absent | Missing check, with expected provider(s) |
| Any | Any | Covered |
| Any | Pinned | Stricter, not missing |
| Pinned | Any | Missing provider restriction, not an extra check |
| Pins E | Pins R | Missing E minus R; additional R minus E |

Evaluate each context once. Sort names and IDs; show both sets when providers
differ. Only two valid policies with no differences yield an exact match.
If either input is unknown, emit only the comparison's unknown outcome with
the affected input and manual next step. Other doctor findings are independent.
