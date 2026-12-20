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
unambiguous event evidence under the
[contract](contracts/approval.md#publication-and-recording); never infer
completeness from a successful response or accept missing events. No new
token, webhook or retained evidence cache.

**Decision window coverage, 2026-12-20.** The maintainer chose to revisit
the design and require fresh human approval whenever complete authenticated
push coverage cannot be proven
([PR comment 7887612752](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7887612752)).
The documented event cap, retention window and delivery latency do not
establish that guarantee. Neither exhausting the currently visible pages,
waiting, nor Git commit timestamps proves that no relevant update was
omitted. Until an authenticated source provides an independently verifiable
complete-coverage guarantee for the whole decision window, report
`review required`; do not claim retention from the existing event feed alone.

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

## Local review batch: 12 open threads at 6792dec

The [maintainer direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7841258562)
separates authority to build from runtime retention. Pass 3 stopped before
T012 because it asked the proposed verifier to establish its own startup
conditions. The [previous answer](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7840321142)
applies only to that design. Neither it nor the existing guard supplies the
missing server events. Do not add a bypass, special PR number or fabricated
boundary. Keep the trusted SDD decision outside the runtime evaluator.

| Cause and thread | Evidence on the [reviewed head](https://github.com/PerfectThymeTech/agentic-engineering/tree/6792dece4e569cc9611adeaa7ff369c8e8c5edfc) | Design coverage |
| --- | --- | --- |
| [Collector isolation](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4967754914) | `sdd-gates.yml:212–291` already separates the credentialed reader from tokenless evaluation. [Hosted gates](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50299528479) collected successfully and reported the existing approval; review and unfinished work still blocked. | T016 preserves separation; this is not evidence of ledger integrity or server timing. |
| [Original ledger: workflow](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4975613768) | Parsing evidence first does not protect a ledger read after a candidate helper. | T016 captures the immutable claim before candidate execution. |
| [Original ledger: evaluator](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4977564729) | `sdd_gates.py:236–254` still calls the checkout helper before the approval decision. | T016 verifies identity and bytes after each call, including an approved-to-pending rewrite. |
| [Both time boundaries](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4969922929) | `pending_request()` and `_history()` still rely on Git time. | T018 requires authenticated, exact R and C events; otherwise review. |
| [First recording](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4977493287) | The reverse walk returned the same recording marker at `21e2a64`, `246f229`, `59db2e4` and `6792dec`. A moving boundary was not reproduced. This does not authenticate the marker. | T018 binds the first transition by parent and child SHA and adds a regression, not a presumption of failure. |
| [Reverted edits](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4977442725) | `_history()` limits the path walk to gates, questions and tasks. A final comparison alone misses restored files. | T019 checks all intervening design trees and records the offending revision. |
| [Permission lookup](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4975371264) | A failed lookup in the reader pipeline can terminate collection before the evaluator sees the missing role. | T015 records unknown per user; only relevant uncertainty blocks. |
| [Edited settlement](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4975238378) | `_settled()` sorts by creation without proving contents were unedited. | T013 ignores edited commands as settlements. |
| [Conditional settlement](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4976311972) | Request-specific matching exists, but a prefix and a SHA do not prove standalone consent. | T013 pairs conditional and unconditional controls. |
| [Duplicate IDs](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4974917299) | `TaskPlan` checks recognized top-level baseline IDs, but broader ledger counts guard follow-ups only. | T017 checks both full lists before shortcuts. |
| [Imperatives](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4975613863) | `_COMMAND` excludes some verbs, not every ambiguous sentence. | T014 requires positive prose classification, not a longer denylist. |
| [Approval instructions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4974917401) | The notifier links R, but `status_block.py:120` still suggests generic approval. | T012 links the exact question in the status block too. |

The [hosted CI run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50299528399)
passed independently. The gate's escalation count includes decisions that
still require follow-up even on resolved threads; this table covers the
twelve GitHub threads marked unresolved, not a change to any disposition.

## Staged delivery: E4979819906

The [maintainer decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7846060558)
addresses the [trusted installation dependency](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4979819906).
[Hosted CI](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50332133019)
passed 1,313 tests on `76bbe8e`, while [SDD gates on the same head](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50332133036)
stopped because trusted main had no new verifier. This is an installation
ordering problem, not evidence of a missing human answer or permission.

At [332def3](https://github.com/PerfectThymeTech/agentic-engineering/tree/332def3d0abc6ca9b5dc65502214f13660e79b31),
the existing workflow calls `sdd_gates.py` without arguments. Its
`approval_drift` checks spec, plan and task changes using PR history. It
does not implement the new evidence protocol. Keep this mandatory contract
intact across installation, including when older workflow copies run the
newly installed default-branch scripts. Simply removing `--approval-stdin`
from the proposed workflow would not restore those checks: the candidate
also replaced their implementation. Restore the existing entry point and
its drift coverage in the same push that removes premature live wiring.

Keep Phase 7's original-ledger, dispatch, permission, prose, status and
consent fixes. Exercise the complete new integration with isolated fixtures
and retain its fail-closed behavior. Requiring a file that this PR is meant
to install blocks installation; accepting the PR's own verifier or changing
behavior when that file appears grants trust without independent review.
Neither is the selected solution. No activation, merge or second PR is
part of this design revision.

The [follow-up decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7846798063)
close two gaps in pass 5. For [E4979961206](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4979961206),
the existing `_NOTICE` match extracts a SHA without establishing its full
request identity. T018 must validate every competing notice against real
originating history before using it for short linkage. For
[E4980125627](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4980125627),
T020 documents and checks the separate activation prerequisite: the
workflow that selects the code, collects evidence and reports the decision
must itself be trusted independently. Pinning Python alone cannot prove that.
