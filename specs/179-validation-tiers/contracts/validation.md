# Advisory classification and measurement contract

## Scope and authority

This contract describes advisory output and retrospective measurements only.
It does not change executed work, required check names, check conclusions,
readiness, reviews, merge queue behavior, branch protections or evidence
requirements. Suggestions never skip work, authorize readiness, confer a
pass or substitute for required checks.

The current required workflows remain authoritative. The advisory must not
be added as a required check or used as an execution prerequisite.

## Classification input

The classifier consumes:

- the live pull request's repository identity, number, draft state, base and
  head;
- the complete base-to-head changed-path set, with both sides of renames;
- trusted change status and old/new file modes;
- the fixed mapping revision.

Inputs come from the trusted status refresh, not issue or PR text. No path,
label, comment, commit message or user-provided command can alter policy or
select a command. An unavailable or incomplete input must not yield a
focused suggestion.

## Classification behavior

| Condition | Advice |
| --- | --- |
| PR is not a draft | `not-a-draft`; no focused draft suggestion |
| Draft, complete identity and diff, sole changed path is `tooling/repo/actions_latency.py`, change status is a content modification of an ordinary regular file, and old/new modes are regular-file modes with unchanged permissions | `focused-suggestion` |
| Deletion, symlink replacement, mode/permission change, unknown metadata or mixed change | `full-coverage` |
| Any unknown, mixed, shared, policy-changing or other path | `full-coverage` |
| Empty, incomplete, ambiguous or unreadable path/identity input | `unavailable` or `full-coverage`; never focused |

The only initial mapping is the one named path. This advice is not a claim
that a focused suite ran or that the change is isolated from runtime
dependencies. It does not configure or invoke tests.

## Status presentation

Render the advice as a clearly labelled, non-authoritative summary in the
existing PR status. Keep it visually and semantically separate from actual
check outcomes. Preserve the existing status summary, evidence links and
remaining required work. Do not emit a check, success marker, pass, fresh
validation evidence or authorization from the advice.

Label the persisted check summary as a snapshot with a UTC observation time.
The snapshot time records when the summary was observed and does not add a
refresh workflow.

Keep the check head separate from the tested revision, environment,
tree/base, workflow run and attempt. Use only verified check-run metadata.
Mark any value not verified by the available metadata as `unavailable`.

Map check-run states `waiting`, `requested` and `pending` to an outcome of
`pending`. Preserve the original state where shown, and never present pending
work as successful or as unavailable.

## Required validation invariant

All existing required full validation, review, readiness, rerun and
merge-queue behavior remains unchanged. A draft suggestion cannot affect any
workflow trigger, job condition, required context, permission, retry,
readiness handoff, queue identity or evidence reader. Unknown or mixed
changes retain full-coverage advice, but no advice selects or suppresses
executed work.

## Retrospective measurement

Use the fixed 30-day draft cohort defined in
[research.md](../research.md#advisory-measurement-sample). For each candidate
record whether its complete diff is eligible, whether its historical
workflow attempts can be identified, and which measurements are available.
Report the sample window, candidate total, eligible/ineligible/unknown
counts, exclusions and missing data.

For each available run, report these independently:

- **Queue delay**: For attempt 1, `run_started_at - created_at` when both timestamps exist. For retries, unavailable unless an independently verified attempt-specific origin exists.
- **Elapsed execution time**: `completed_at - run_started_at`.
- **Actual runner time**: sum of actual job start-to-completion intervals.

Retain run IDs, attempts, outcomes and cancellations. Do not treat skipped,
unavailable or missing timing as zero. A focused/full comparison requires
comparable real runs on the same target and inputs. If no such pair exists,
report that no speedup can be claimed. The issue's consumer sample and
hypothetical or simulated totals are not this repository's baseline.

## Safety and privacy

Use bounded, read-only metadata. Show safe links and summary values only;
never publish secrets, private logs, raw command output or arbitrary
untrusted text. A failure to read historical metadata is an explicit
unavailable observation, not a clean result.
