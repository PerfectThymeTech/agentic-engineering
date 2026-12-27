# Benchmark interfaces

## Manual workflow

`Discovery runner benchmark` accepts only `workflow_dispatch` on the default
branch with `confirm` (Boolean, default false) explicitly true. Before
allocation require attempt 1 and a nonempty repository variable
`SDD_BENCHMARK_ACTOR_ID` matching the dispatching maintainer's numeric
`github.actor_id`. No user-selected ref for checkout, job count, labels,
commands or PR input. Missing authorization skips both jobs.

The only matrix axis is `ubuntu-latest`, `ubuntu-slim`. Disable fail-fast;
no `needs`, environment approval wait or concurrency throttle. Five minutes
per job, `contents: read` and `pull-requests: read` only. Check out
`tooling/ci` at `github.sha` without persisted credentials; verify HEAD.
Use the same pinned checkout action and Bash steps. Check Python 3, git,
gh, jq and shell versions. Never call a sweep writer or dispatch another job.

Scope the built-in token to one timed permission step only: one GET of
`repos/{repository}/pulls?per_page=1` with a 10-second timeout, no retries
or pagination. Discard body and diagnostics. Keep success/failure and
elapsed time only. Run fixture replay without a token, independently of
read failure. Fail the job on any failed check or output mismatch.

When possible emit exactly one `DISCOVERY_RESULT=` line with compact JSON
covering the [job's probe fields](../data-model.md#records), label, run,
attempt and checked-out SHA. Do not print environment dumps or PR data.
Absent or conflicting markers are incomplete evidence, not empty matches.

## Local CLI

`python3 tooling/ci/discovery_benchmark.py` exposes:

| Command | Behavior |
| --- | --- |
| `replay` | Offline only. Print fixture identity and the three actual lists as JSON. Fail on wrong output, unexpected transport or resolver error. |
| `collect --repo OWNER/REPO --run ID --attempt N` | Read one named attempt with the maintainer's existing gh access. Emit one JSON request with both job slots to stdout, including partial results. Never launch jobs. |
| `report --window START/END [--window START/END …] FILE …` | Offline only. Read collected JSON files and print one Markdown comparison using the [decision rules](../data-model.md#decision). Times are UTC ISO 8601 with `Z`. |

Collect with bounded read-only `gh api` calls for run metadata,
`actions/runs/{id}/attempts/{n}/jobs` and each expected `actions/jobs/{id}/logs`.
Check counts, IDs, event, workflow, branch, SHA, label and marker identity
before pairing. Require positive integer IDs and a valid repository slug.
Use argument arrays, fixed endpoints, timeouts and bounded input sizes.
Parse only the exact marker after the log timestamp; ignore echoed commands.
Do not follow URLs from evidence or execute log contents. Construct job links
from validated repository and IDs. Never save raw logs or redirect URLs.

Invalid arguments, malformed input, unsafe values or unverified run identity
produce a nonzero exit and a concise diagnostic. Missing job evidence within
a known run yields an explicit limitation. A valid retain result is not a
command error. Escape untrusted display values.

## Report

Two adjacent rows per window in one table, baseline first. Link to the
individual jobs; include attempts, comparable pair count, median/p95 seconds
for pickup and execution, dependency wait, failure counts/rates, parity and
compatibility. Follow with exclusions, skew, sample limitations, method and
one recommendation: retain the current runner or consider slim for discovery
only. The report never changes a runner.
