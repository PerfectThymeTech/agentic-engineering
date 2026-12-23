# Implementation Plan: Checkpoint code review

**Branch**: `marvinbuss-checkpoint-copilot-reviews` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md), the [answers to P271-c1](questions.md#answers) and
the decisions on [review round 1](questions.md#clarify-round-2),
[review round 6](questions.md#clarify-round-3) and
[spec review 6465362733](questions.md#design-choice-for-spec-review-6465362733)

## Summary

Keep GitHub's native review at readiness. Add three small pieces around it,
in one shared Python module: a content comparison that says whether the
latest Copilot review still covers the head, a budgeted request for that
review, and one notice when the budget is used up. SDD gates uses the first
as a blocking check. Triage's finish job and CI recovery use the second. A
short guard keeps the existing spec-review fallback from repeating the
readiness request (item 12). No AI, service, schedule, stored state, secret or
permission is added, and the ruleset stays unchanged.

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

**Scale/Scope**: one new module, three Python callers, four workflow files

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
   attempt started before that review, until none is left. Item 14 adds change
   requests.

Both requesting jobs need file contents for the comparison. A sparse
`actions/checkout` skips them, so those two checkouts become full
(`fetch-depth: 0`, no `sparse-checkout`).

### Revision 2: review round 1 decisions

7. **Change requests block** (FR-005). Coverage still starts from the latest
   completed Copilot review, so a later error review changes nothing. Then
   Copilot's latest decisive review (`APPROVED` or `CHANGES_REQUESTED`;
   comments, errors, dismissed and pending reviews are skipped) must not be
   `CHANGES_REQUESTED`. This is the per-reviewer rule CI recovery's
   `missing_review` already applies. The ancestry check stays.
8. **The round proves its own change** (FR-003). The finish step passes the
   round's starting head (`head` of the lock job's `evidence` output) and the
   pushed commit to `code_review.py request --before --after`. The request
   stops with `moved` if the live head isn't `--after`, and with
   `bookkeeping` if FR-004's comparison of `--after` against `--before` and
   the base finds no material path. A failed comparison counts as material
   (FR-004), except for the change-request rule in item 11. A missing `--before` stops with `unproven`: a nonempty pushed
   SHA alone proves nothing. CI recovery calls the request without these
   options: it requests only after a verified repair.
9. **One writer at a time** (FR-003, FR-006). Triage's request moves out of
   the finish job into a small `request_review` job that holds
   only the finish job's `contents: read`, `issues: write` and
   `pull-requests: write`, so no permission is added. It needs the lock and
   safe-output jobs and runs beside finish, not after it: gh-aw rejects a
   custom job that depends on finish's status-only detection gate. The
   request reads no triage label, so finish's order doesn't change it. That job
   and the sweep's `recover` job share the Actions concurrency group
   `sdd-code-review-pr-<N>` with `cancel-in-progress: false` and `queue: max`,
   as the sweep's per-PR triage job already does, so no caller is cancelled
   or dropped. Inside the group, `request` re-reads the pull request, its
   timeline, requested reviewers and reviews immediately before posting the
   notice or requesting, and follows the fresh outcome.
10. **Fork refresh, check only** (FR-005, US3.4). The sweep lists ready pull
    requests from forks separately from its candidates. For each one with a
    completed Copilot review it calls the existing `refresh_gates` selection,
    which only reruns an existing failed or cancelled SDD gates run on the
    current head that started before that review. Forks never enter the
    triage, wait or recovery matrices; no dispatch, checkout of fork code or
    permission is added. A rerun that still needs an approval stays held.
    Item 14 adds change requests.

### Revision 3: review round 6 decision

11. **A change request needs a proven repair** (FR-003, FR-005;
    E5018566993). After `covered` and before `exhausted`, `request` finds the
    commit that Copilot's outstanding change request reviewed (data model
    `ChangeRequest`). It stops with `blocked` unless FR-004's comparison of
    the live head against that commit, the base and its ancestry succeeds and
    finds a material path. Unchanged, ledger-only, missing, rewritten or
    uncomparable revisions all give `blocked`: unlike item 8 and coverage, a
    failed comparison is no proof here. `blocked` comes before `exhausted`, so
    it neither requests, counts nor posts the budget notice. The re-read
    before writing applies the same rule. The rule lives in the shared
    `request`, so it guards both requesters; CI recovery already stops
    earlier on any outstanding change request (`ci_recovery.missing_review`,
    `Stop.REVIEW`) and keeps that. Coverage (item 7) doesn't change: it stays
    `review required` until an approval or a dismissal, whatever the request
    rule allows.

### Revision 4: spec review 6465362733

12. **Readiness guard** (FR-001; E5021437724). The spec review's agent decides
    on the fallback from a prompt, but its GitHub tools don't show requested
    reviewers, so it can't see the native request and has repeated it
    ([research R10](research.md#r10-the-readiness-fallback-repeats-the-native-request)).
    One `safe-outputs.steps` script in `.github/workflows/sdd-spec-review.md`
    runs after threat detection and before the outputs are written. If the
    agent proposed `add_reviewer`, it reads the pull request's requested
    reviewers and reviews live and removes only that proposal when a Copilot
    request is pending or any Copilot review exists. If either read fails, it
    removes the proposal with a warning: a missing request keeps `SDD gates`
    red and visible, while a duplicate would break FR-001 silently. Every other
    output passes unchanged, so when and what the spec review reviews stays the
    same (FR-008). It uses the job's existing token and permissions.
13. **Evidence stays bound to its head** (FR-003, FR-005; E5021437709,
    E5021437700, E5021437683). CI recovery passes the head it verified to the
    request and the budget notice; a different live head gives `moved`. An
    automatic request whose Copilot review of the live head failed gives
    `attempted` (data model `FailedAttempt`), after `exhausted`: it isn't
    repeated and never counts as coverage. The fork refresh (item 10) reruns
    a gates run only if its pull request links, or without links its unique
    source branch and commit, prove that it belongs to that pull request;
    otherwise a person reruns it. A manual sweep for one pull request
    refreshes no other fork.

### Revision 5: review finding E5023292708

14. **Refresh after a change request** (FR-005, US3.6). The refresh in items 6
    and 10 starts only after a completed review and reruns only failed or
    cancelled runs, so a pass from before a change request stays green. The
    sweep reads the timeline it already loads and follows data model
    `GatesRefresh`:
    - **While a change request is outstanding**, it reruns the newest SDD gates
      run of the pull request once if that run started before the change
      request became outstanding, whether it passed, failed or was cancelled.
      The rerun fails, which blocks merging. One run is enough: rerunning older
      passes too would only add failures to clear later, one per sweep.
    - **Otherwise** item 6's rule stays, but it also starts from the dismissal
      of a Copilot change request. No completed review follows a dismissal, so
      the run that failed above would otherwise stay red.

    One function in `tooling/ci/triage_sweep.py` serves forks and
    same-repository pull requests, because the finding names both call sites.
    A rerun moves `run_started_at`, so each change repeats a run at most once
    without stored state. Everything else in items 10 and 13 stays: no rerun
    beside an active run, the head and the chosen run are read again first,
    proven ownership for forks, one targeted pull request on a manual sweep,
    never a dispatch, no fork code and no permission. A fork's run that isn't
    provably its own is neither rerun nor taken as proof of a fresh check.
    Coverage (item 7) and the request rule (item 11) don't change. The existing
    refresh for escalated threads still goes first on same-repository pull
    requests; this rule applies from the next sweep.

    Limits: a stale pass stays green until the next sweep, about 15 minutes
    later, and only where the sweep runs (`AGENTIC_WORKFLOWS`). A fork rerun
    that needs an approval stays held. When GitHub itself dismisses a Copilot
    approval because a new review was requested, and no change request is
    outstanding, an earlier pass stays green until the next SDD gates run.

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
tooling/ci/code_review.py              new: coverage, change requests, budget, round-bound request, notice
tooling/ci/sdd_gates.py                coverage check on ready SDD pull requests
tooling/ci/triage_sweep.py             gates refresh after a completed review or change request, also for forks (check only)
tooling/ci/ci_recovery.py              shared completed-review rule
tooling/ci/ci_recovery_github.py       check order, shared request, budget
.github/workflows/sdd-gates.yml        load the reviews
.github/workflows/sdd-review-triage.md request_review job in the shared group (and its .lock.yml)
.github/workflows/sdd-triage-sweep.yml full checkout and the shared group in the recover job
.github/workflows/sdd-spec-review.md   readiness guard only (and its .lock.yml)
tooling/tests/                         test_code_review.py (new) and existing suites
docs/process.md, docs/setup.md, docs/versioning.md
CHANGELOG.md                           entry under Unreleased
```

`tooling/repo/rulesets/main.json` doesn't change. In
`.github/workflows/sdd-spec-review.md` only the readiness guard is added.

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
| Let a later comment-only review clear a change request | E5017235565: only an approval or a dismissal supersedes it |
| Re-request while a change request is outstanding whenever coverage fails | E5018566993: would re-review an unrepaired head and spend a slot |
| Never re-request automatically while a change request is outstanding | E5018566993 allows one after a proven material repair |
| Re-read evidence without serializing the writers | Narrows the race but both writers can still act on one state (E5017285065) |
| A lock label or new state for the writers | Actions concurrency with `queue: max` already serializes per pull request |
| Reword the spec review's prompt | The agent still couldn't see a pending request, and minutes pass before its output is applied (E5021437724) |
| Remove the spec-review fallback | FR-001 requires it; a pull request without the native request would get no review at readiness |
| Only stop excluding change requests from the refresh's review time | Would still skip a stale pass, the case E5023292708 reports |
| Count a change request as a completed review | It would become coverage, which FR-005 forbids |
| Rerun every stale pass after a change request | One failed run already blocks; each further one must be cleared later, one per sweep |
| Refresh forks only | Same-repository pull requests have the same stale pass (the finding's second location), and forks-only needs an extra condition |
| Dispatch SDD gates for a stale pass | A dispatched run doesn't change the merge box |
| Send forks through the sweep's candidate matrix | Would admit forks to triage and recovery paths (E5017285043) |

## Complexity Tracking

No constitution violations.
