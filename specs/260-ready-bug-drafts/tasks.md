# Tasks: Ready converged SDD bug drafts automatically

**Input**: [Spec](spec.md) · [Plan](plan.md) · [Contract](contracts/readiness-eligibility.md) · [Data model](data-model.md)

Use the existing offline fixtures in `tooling/tests/test_readiness.py`.
Push one commit per checkbox, with tests first within each change. T001 is
the only push meant to fail. Record observed results in ledger history or
`research.md`, not here.

## Phase 1: Reproduce the stall

**Goal:** Show that a converged bug draft is skipped silently.

- [X] T001 Reproduce #260 in `tooling/tests/test_readiness.py` with the offline sweep fixture. A converged same-repository `copilot/*` draft whose closing issue carries `bug` and `sdd:triage`, with an approval, holds and checks identical to the passing feature case, must be marked ready once and report **Ready**, as the feature fixture does (FR-003, FR-008, SC-001).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_readiness.py' -v` (quickstart.md). Only the new test fails, because no ready call is made and the summary is empty. T002 restores it.

## Phase 2: User Story 1 — Ready a converged bug fix (P1)

**Independent test:** The same converged draft, linked once to a bug issue and once to a feature issue, reaches the same readiness outcome.

- [X] T002 [US1] Restore T001. First, in `tooling/tests/test_readiness.py`, cover `readiness.eligible_request` and change `CandidateTest.test_feature_issue_and_unique_directory_required`: a `bug` issue (with or without `sdd:triage`) and a `sdd:feature` + `bug` issue are accepted; no labels, `sdd:triage` only, and any set containing `assess:idea` are still rejected. Also add sweep cases that show a bug draft with a hold, a human return to draft, failing checks, an unanswered question, a revoked approval or author activity gets the same outcome as the feature draft, and that an already-ready bug PR gets the same review and validation start observation as a ready feature. Add a case where the closing issue's label read fails or is incomplete: `candidate()` and `sweep()` promote nothing and publish no `issue` notice, per [data-model.md](data-model.md) `Closing issue request type.labels`. Then add `eligible_request(labels)` to `tooling/ci/readiness.py` per [data-model.md](data-model.md) `Closing issue request type.eligible`, and use it in both `candidate()` and `sweep()` in `tooling/ci/readiness_github.py` (FR-001–FR-003, FR-007).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_readiness.py' -v` (quickstart.md) passes, including T001, with no change to permissions or workflow files.

## Phase 3: User Story 2 — Explain a skipped converged draft (P1)

**Independent test:** A converged draft whose closing issue isn't an eligible request type shows **Manual action required**, the revision, the reason and the maintainer in both the sweep summary and the PR status. It stays in draft.

- [X] T003 [US2] First, in `tooling/tests/test_readiness.py`, cover the `sweep()` outcome table in contracts/readiness-eligibility.md:
  - An ineligible converged draft (no request-type label, and separately `assess:idea`) gets the `issue` notice in the summary, the PR status handoff and one tracking notice, with no ready call.
  - A held draft shows **Held**.
  - An unresolved disputed attempt keeps its notice.
  - A ready PR stays silent.
  - Correcting the issue label lets the next sweep promote and replace the notice.
  - Closed, local, exempt, ledgerless and paused cases stay silent.

  Update `SweepTest.test_excluded_targets_do_not_receive_notices`, so only the converged `assess:idea` ledger now gets the notice. Then add `MANUAL_REASONS["issue"]` in `tooling/ci/notify.py` using the contract's notice text and [data-model.md](data-model.md) `Readiness handoff kind.issue`. In `sweep()` in `tooling/ci/readiness_github.py`, route an ineligible draft through the existing trust checks to that handoff and `status_block.publish_handoff` (FR-004–FR-008, SC-002, SC-003).
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks in `.github/workflows/ci.yml`) passes.

## Phase 4: Polish

- [X] T004 [P] Update the maintainer documentation (FR-009):
  - `docs/setup.md`, Cloud draft readiness, capability step 1: name a closing `sdd:feature` or `bug` issue without `assess:idea`.
  - `docs/process.md`, the automatic readiness paragraph: say "feature or bug fix".
  - `docs/process.md`, the **Manual action required** examples: add a closing issue that isn't an eligible SDD request type, and what the maintainer does about it.

  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks) passes. Read both passages and confirm they match the contract's notice text.

## Phase 5: User Story 2 — Report a publication race (P1)

**Goal:** A draft made ready while the sweep writes the `issue` handoff gets an honest report and no second write (review threads E5009379866 and E5009459585; P260-a4, Q8: B).

- [X] T005 [US2] First, in `tooling/tests/test_readiness.py`, add offline regressions at the body PATCH boundary of `status_block.publish_handoff` that log every body PATCH and assert the final PR body, the sweep summary and the `sdd:ready-tracked` notices, per the race row and race report rules in [contracts/readiness-eligibility.md](contracts/readiness-eligibility.md), on both an untracked and a tracked pull request. On every race path, assert that no tracking-label or tracking-comment write happens after fixture setup:
  - the draft becomes ready at the PATCH: exactly one body PATCH and no cleanup write, the body keeps the written `issue` region and an author edit injected after the fake PATCH applies, the summary holds only the race line, and no tracking notice, ready call or validation is recorded;
  - the same race with the `hold` and `return` renderings and with a CRLF body: the race line;
  - each guard failing alone, with the other still matching: a retarget (base ref or SHA) or an `sdd:exempt` label added during the write with the written region intact, and a written region that was edited or moved with the revision otherwise unchanged: the neutral line, one body PATCH and no tracking notice;
  - the post-write read fails or returns unusable data, including an open draft readback that omits a compared revision field such as the head SHA and one that omits `body`, the PATCH raises without applying, and the PATCH applies the body and then raises: the neutral line, no further PATCH and no tracking notice;
  - the pull request becomes ready and returns to draft before the post-write read: the existing draft fallback prints the text rendered at the pre-write read, one body PATCH and no tracking notice for the old round;
  - controls: an unchanged body sends no PATCH and keeps today's notice path, and a pull request already ready at the pre-write read gets zero PATCHes and no summary;
  - `disputed` and `uncertain` handoffs keep their current body, summary and tracking behavior.

  Then implement the race report in `publish_handoff` in `tooling/ci/status_block.py` as [plan.md](plan.md) "Publication race design" describes, with one handoff-region helper shared with `with_handoff` and no workflow, permission or token change (FR-004, FR-005, FR-007).
  Check: `python3 -m unittest discover -s tooling/tests -v` (Harness checks in `.github/workflows/ci.yml`) passes, and `git diff --check` is clean.

## Dependencies

- T001 → T002 → T003. T003 reuses the shared rule from T002.
- T004 depends only on the contract, so it can run after T002 or in parallel with T003. It touches only `docs/`.
- T005 depends on T003; it changes only `publish_handoff` and its tests.

## Implementation strategy

MVP is T001 and T002: converged bug fixes are readied automatically. T003
removes the silent skip for the remaining ineligible cases. T004 updates
the documentation.
