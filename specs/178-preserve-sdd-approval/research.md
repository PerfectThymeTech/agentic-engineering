# Approval comparison decisions

## Which revision did the human see? (FR-001, FR-006)

`approved_commit` in `tooling/ci/sdd_gates.py` finds a ledger transition.
That commit can already contain edits made after the question was asked.
`tooling/repo/sdlc_duration.py` (`_wait`) distinguishes published questions,
unedited notices and human comment IDs, but measures time, not authorization.
`tooling/ci/notify.py` (`cmd_waiting`) already publishes a round-specific
notice; its current round marker does not identify the approved tree.

**Decision:** Pin the clean design commit in the sole approval question.
Identify the immutable question commit in the approval notice. Match an
explicit authenticated PR reply to that request, not to the latest PR body.
Allow the person to cite the question commit directly when a unique notice
is unavailable. Both paths require the same question, human and history
checks. Neither a pasted comment nor `approved_by` alone proves anything.
Use the PR's history even when the queue tests a squash. A live session
without verifiable evidence directs the person to the PR.

## What can be compared safely? (FR-002–005)

`_lines` strips meaningful trailing spaces. `_task_blocks` groups by ID
and `approval_drift` tests membership, losing order and ignoring arbitrary
additions. `tooling/tests/test_reapproval.py` demonstrates both assumptions.

**Decision:** Compare ordered files and blocks. Recognize a small positive
grammar on both sides, retaining exact content everywhere else. Reject
blanket whitespace folding, punctuation replacement, rendered-text equality
and model judgments: each can hide a changed literal or boundary. Use
explicit task verbs against an immutable source, not a free-form description
with a plausible reference. Convergence appends independently of task
generation; its current handoff can immediately resume under old approval.

## Where should the rule run? (FR-007–009)

`.github/workflows/sdd-gates.yml` extracts `tooling/ci` as a unit and
already separates PR file ownership, PR head history and queue checkout.
`test_validator_tasks.py` also calls the current task parser directly.

**Decision:** Put the comparison and agent entry point together under
`tooling/ci`. Avoid a second copy inside generated skills, a new service,
or a dependency on candidate-supplied generated code for CI classification.
Use the existing report and notification surfaces. Change the preset and
extension sources and verify generated output via Spec Kit sync. Do not
infer authenticity from check success or let a retained decision waive a
review finding, checklist, task, or current validation.

## Review evidence, 2026-12-18

The [boundary decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4970596811),
[consolidated decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7837625030)
and [additional decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7838024971)
govern the revision. They are not implementation approval.

**Time and authority.** At `3355ca4`, `_history()` and `pending_request()`
use Git committer dates. Git proves ancestry, not when the PR exposed a
commit. A timeline entry can repeat those dates; a check can start late
or run again. Neither establishes the decision window. The authenticated
[repository events API](https://docs.github.com/en/rest/activity/events#list-repository-events)
returned push records with event ID, creation time, repository ID, ref,
before and head. Its first page did **not** establish this PR's boundaries.
The feed is delayed and bounded, not an audit log. Require positive,
unambiguous evidence under the [contract](contracts/approval.md#publication-and-recording);
never infer completeness from a successful response or accept missing
events. No new token, webhook or retained evidence cache.

**Existing protections versus remaining work.** At the [merged revision](https://github.com/PerfectThymeTech/agentic-engineering/commit/3355ca4b20aefadfd349268af2629dfeafc56992):

- `sdd_gates.py:296–297` parses stdin before `evaluate()`. A subsequent
  overwrite cannot replace that parsed object. But `run_gates()` at line
  236 still precedes approval evaluation at line 250. Protect the original
  ledger independently; parsing JSON early does not establish ledger integrity.
- An empty `jq --slurpfile` input indexed by user login returned `{}` and
  exit 0. This is distinct from a failed permission request terminating the
  shell pipeline. Preserve the missing lookup and evaluate its relevance.
- `approval.py:81` already uses recursive `git ls-tree -rz`. A check of
  the committed feature returned the contract blob, not a directory entry.
  Keep nested inventory coverage; no traversal rewrite.

[Hosted gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50278119107)
collected evidence and retained the prior design in a separate evaluation
step; eleven escalations still blocked. [CI](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50278118946)
passed. Neither result validates the proposed safeguards or settles a thread.
