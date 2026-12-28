# Implementation Plan: Recover a cycle that got stuck

**Branch**: `marvinbuss-fix-stuck-cycle` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #413](https://github.com/PerfectThymeTech/agentic-engineering/issues/413)

## Restored requirement

[FR-003 of issue 233](../233-cowork-research-shared-saves/spec.md#FR-003):
permit a provisional commit after the ordinary identity, ownership,
classification, governance, review, integrity and confirmation checks.

## Constitution Check (before design)

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) names the requirement and the failing examples |
| II. Humans own decisions | Pass: implementation waits for approval; no approval rule changes |
| III. Test-first | Pass: T001 records the failing tests before the fix |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: no access or trust check changes; synthetic test data |
| VII. Simplicity | Pass: five small changes to existing checks, no new command or field |

## Bounded change

Code changes are only in `cowork/architecture-workbench/tools/workbench.py`.

1. **The latest result counts.** `lint_tree` still checks every stored result
   for its cycle and content. `failed` and `blocked` count only for the latest
   result of each skill. The message names the skill and the remedy. If the
   latest result is not a failure, each earlier failure of that skill becomes
   one of the existing `warnings`. Warnings block nothing: only problems decide
   whether the check passes. They also appear in the cycle summary. "Latest"
   goes by the number in front of the file name, so 100 comes after 99. One
   helper returns the results in that order wherever the last one counts. File
   names stay as they are.
2. **A failed review can be retried.** Two checks refuse that today:
   - `lint_tree`, when it runs before a review or for `cycle stage`. An
     optional argument, off by default, lets a failed `arch-review` pass there.
     Every other failed skill still blocks.
   - `_verify_rounds`, which prepares the next round. It then no longer asks
     for a successful last review. The check before the last review
     (`cycle preflight --before-review`) uses it in the same way. All receipts
     and counts of the earlier rounds are still verified.

   A review can also fail after it wrote its outcome. That outcome has no
   receipt, so it doesn't use up its round: the next attempt builds on the
   earlier rounds that the outcome lists, and those are verified like any other.
   There are still at most three rounds.
3. **Empty folders.** `lint_tree` no longer requires `01-Evidence/snapshots`,
   `04-Diagrams/src`, `04-Diagrams/rendered` and `09-Meeting-Packs`, the four
   that `init` leaves empty. `meeting_pack` creates its parent folder.
4. **Creation time and cycle.** `_add_item` sets `createdAt` and `createdCycle`
   for every new item instead of only when they are missing. Topics and cycles
   have neither, as today.

**Guidance**, corrected where it is wrong or silent today:

- `skills/arch-orchestrator/SKILL.md`, result envelopes: a later success of the
  same skill settles a failure; retry before using the skill for something
  else.
- `skills/arch-orchestrator/commit-modes.md`, "One reviewed handoff", and
  `docs/operating-guide.md`, "One reviewed transfer": in Cowork, use a new
  folder under `/tmp` for `--draft`, zip it and copy the zip back into the
  workspace right away, because uploads read only the workspace and `/tmp`
  may not outlast the session.
- One entry in `CHANGELOG.md`.

Rationale: Each change sits in the check that refuses today, so results,
folders and items keep their format and no recovery command is needed.

## What stays as it is

- Commit, final check and import still need a successful last review.
- `needs-user-input` doesn't block today and doesn't block after the change.
- A lost diagram source, meeting file or evidence snapshot is still found by
  its own check. A lost rendered image isn't found today either.

## Alternatives rejected

- **Create the folders at `cycle start` and `cycle import`**: more code, and it
  doesn't help when a folder gets lost during a cycle.
- **Require no standard folder at all**: this is the only check that notices
  the loss of a whole folder with registers.
- **Refuse a wrong time**: needs an allowance for clock differences and costs
  Cowork a second attempt for each item.
- **A new field for the purpose of a step**: changes every result file and
  relies on Cowork filling it in correctly.

## What only a live test can show

The next retest in Cowork checks that the handoff goes to `/tmp` at the first
attempt, that the zip is copied back and uploaded, and that a failed step is
retried without a restart.

Checks: The named test fails before the fix because the retry of a failed
review is refused, and passes after it. The other six new tests cover AC-001
(also for results 99 and 100), AC-002, AC-004, AC-005, the drafts of AC-003 and
a review that failed after it wrote its outcome. AC-006 is text and is
checked by reading. Then the full Workbench suite, `lint-artifacts.py --skills`,
`validate-schemas.py --self-check` and
`package-skills.py --layout both --check-only` run locally, because CI has no
Workbench runner. No package is built or installed. If the full suite shows a
problem, work stops and the plan is reviewed again.

Evidence: {"track":"lightweight","reason":"Internal repair of one documented requirement","required":["spec","ledger","scope","expected outcome","requirement link","plan","rationale","checks","tasks","reproducer and linked fix","failed reproduction","passing regression","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
