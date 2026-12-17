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
