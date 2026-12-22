# Implementation Plan: Checkpoint code review

**Branch**: `marvinbuss-checkpoint-copilot-reviews` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md) and the [answers to P271-c1](questions.md#answers)

## Summary

Keep GitHub's native review at readiness. Add three small pieces around it,
in one shared Python module: a content comparison that says whether the
latest Copilot review still covers the head, a budgeted request for that
review, and one notice when the budget is used up. SDD gates uses the first
as a blocking check. Triage's finish job and CI recovery use the second. No
AI, service, schedule, stored state, secret or permission is added, and the
ruleset stays unchanged.

## Technical Context

**Language/Version**: Python 3 (standard library), Bash and jq in GitHub Actions

**Primary Dependencies**: `git merge-tree --write-tree` (Git 2.38 or later),
`gh`, gh-aw v1.4.8 (compiles the triage workflow)

**Storage**: none; GitHub reviews, timeline events and comments, and Git

**Testing**: `unittest` in `tooling/tests`; actionlint, ShellCheck and the
gh-aw lock check in CI

**Target Platform**: GitHub-hosted Ubuntu runners

**Project Type**: workflow tooling

**Performance Goals**: one review read per gates run; no added polling

**Constraints**: fail closed; no live settings change; offline tests only

**Scale/Scope**: one new module, three Python callers, three workflow files

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: #271 and this directory |
| II. Humans own decisions | Pass: the limit asks a person and never counts as acceptance |
| III. Test-first | Pass: each task writes its failing tests first |
| IV. One issue, one pull request | Pass: the shared assets are this issue's whole subject, not a side effect |
| V. Separation of duties | Pass, strengthened: the Copilot review is now verified, not only requested |
| VI. Secure by default | Pass: no new permission or secret; one requester moves from a personal token to the job token |
| VII. Simplicity | Pass: see [Rejected alternatives](#rejected-alternatives) |

Rechecked after design: no violation.

## Design

Rules live in [data-model.md](data-model.md), the command and messages in
[contracts/code-review.md](contracts/code-review.md), evidence in
[research.md](research.md).

1. **Coverage** (`tooling/ci/code_review.py`). Take the latest completed
   Copilot review. Merge its commit with the head's merge base and compare the
   resulting tree with the head's tree. Equal means covered. If only the
   owning `gates.md` differs, compare it field by field and line by line. Any
   other difference or error means review required.
2. **SDD gates** loads the reviews next to the pull request and fails a ready
   SDD pull request that isn't covered. It uses the pull request's own head,
   also in the merge queue, and the fetched tip of the base branch. If an older
   copy of the workflow supplies no reviews, it fails and says to update
   the branch.
3. **Triage finish** calls the shared request after a round that pushed. The
   request does nothing on a draft, when one is pending, or when the head is
   covered.
4. **CI recovery** uses the same request with the job token. While the code
   review is missing, it ignores only the `SDD gates` check, because that check
   waits for the same review. Every other required check must still pass. It
   uses the shared coverage rule instead of its own exact-head rule for the
   code review; the spec review keeps the exact head (#184).
5. **Budget.** Count automatic requests since the last readiness from the
   timeline. At three, request nothing and post one notice per ready cycle.
   After a return to draft, a person's request is never counted.
6. **Sweep.** After a completed Copilot review on a ready pull request, each
   sweep reruns the oldest failed or cancelled SDD gates run whose latest
   attempt started before that review, until none is left.

Both requesting jobs need file contents for the comparison. A sparse
`actions/checkout` skips them, so those two checkouts become full
(`fetch-depth: 0`, no `sparse-checkout`).

## Rollout and revert

Merging this change turns on the coverage check and the two requesters. It
doesn't reduce reviews yet: per-push review stays on. Ready SDD pull requests
get the check at their next gates run, because gate scripts come from the
default branch.

Turning per-push review off is a separate, authorized change:

1. In a test repository, set `review_on_push` to `false` and prove: one
   review at readiness, none for a bookkeeping push, one after a triage round
   that pushed (requested with the workflow token), and a gates refresh after
   a clean review.
2. A maintainer authorizes the switch, then changes the live ruleset's
   *Review new pushes* setting.
3. To revert, turn *Review new pushes* back on. The coverage check stays valid.

To revert everything, revert the pull request. No data needs migrating.

## Project Structure

```text
tooling/ci/code_review.py              new: coverage, budget, request, notice
tooling/ci/sdd_gates.py                coverage check on ready SDD pull requests
tooling/ci/triage_sweep.py             gates refresh after a completed review
tooling/ci/ci_recovery.py              shared completed-review rule
tooling/ci/ci_recovery_github.py       check order, shared request, budget
.github/workflows/sdd-gates.yml        load the reviews
.github/workflows/sdd-review-triage.md one finish step (and its .lock.yml)
.github/workflows/sdd-triage-sweep.yml full checkout in the recover job
tooling/tests/                         test_code_review.py (new) and existing suites
docs/process.md, docs/setup.md, docs/versioning.md
CHANGELOG.md                           entry under Unreleased
```

`tooling/repo/rulesets/main.json` and `.github/workflows/sdd-spec-review.md`
don't change.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Only turn off *Review new pushes* | Repairs and late edits could merge unreviewed; the issue requires final coverage |
| Advisory coverage status | Q1 chose blocking |
| A separate required check | Needs a ruleset change; SDD gates is already required |
| Classify by file name | FR-004 forbids it |
| Compare normalized diff text or `git patch-id` | They ignore position, so a hunk moved between identical contexts would look unchanged |
| Let every push request through a new workflow | New trigger and more runs; Q3 limits requests to two existing checkpoints |
| Store the count in the ledger or a variable | FR-007: the timeline already has it |
| Count requests by requester alone | Native requests show a person's account, so the readiness request would never count |
| `gh pr edit --add-reviewer @copilot` with the workflow token | Untested with that token; the gh-aw mutation already works here |
| Extra automation for a second ready cycle | Q3 limits requesters; the check names the human step |

## Complexity Tracking

No constitution violations.
