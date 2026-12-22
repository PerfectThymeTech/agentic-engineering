# Research: Ready converged SDD bug drafts automatically

## R1. Where the bug drafts are dropped

- **Decision**: Fix both decision sites with one shared predicate:
  `candidate()` in `tooling/ci/readiness_github.py` (raises
  `Ineligible("Expected a cloud SDD feature issue")`) and `sweep()` in the
  same file (returns silently).
- **Rationale**: `sweep()` filters first, so fixing it alone would let the
  draft reach `candidate()` and fail there before reservation. FR-002
  requires one rule for both.
- **Alternatives considered**: Patch only `sweep()` (rejected: `candidate()`
  still rejects bugs). Duplicate the label set in both places (rejected:
  they could drift).

## R2. Eligibility rule

- **Decision**: `eligible_request(labels)` in `tooling/ci/readiness.py`
  returns true when the labels contain `sdd:feature` or `bug` and don't
  contain `assess:idea`. Phase labels such as `sdd:triage` are ignored.
- **Rationale**: Clarify answer Q1 = A. The feature and bug issue forms set
  these request-type labels, and changing them later needs triage access, so
  trust doesn't widen. The approved, converged ledger remains the proof of
  SDD work. `readiness.py` already holds the shared readiness constants and
  pure rules.
- **Alternatives considered**: Accept `sdd:triage` or other phase labels
  (rejected in Q1: bug issues keep `sdd:triage` when intake doesn't run).
  Drop the label check entirely (rejected: idea assessments must stay
  excluded).

## R3. Making the skip visible

- **Decision**: Add the manual reason `issue` to `notify.MANUAL_REASONS`
  with the text "The closing issue isn't an eligible SDD request type. Give
  it the `sdd:feature` or `bug` label without `assess:idea` so the next
  sweep rechecks." `handoff_body` already prefixes every manual reason
  with "Maintainer: verify all prerequisites are met and no holds remain,
  then select **Ready for review**." The result covers both options of
  FR-005 and the **Manual action required** state.
- **Rationale**: Clarify answers Q2 = A and Q3 = A. Reusing the manual
  handoff keeps one publication path (`status_block.publish_handoff`), one
  canonical rendering that `saved_handoff` and `tracked_notice` already
  round-trip, and the existing hold handling (`current_handoff` turns a
  held draft's notice into **Held**).
- **Alternatives considered**: Summary-only output, like the fork path
  (rejected: FR-004 requires the PR status too). A new non-manual state
  (rejected: Q3 chose **Manual action required**).

## R4. Ordering inside `sweep()`

- **Decision**: Keep the early silent return for ready (non-draft) PRs with
  an ineligible issue, as today. For a draft, record ineligibility and
  continue through the existing trust checks: default-branch checkout and
  tip, base branch, `copilot/*` ref, status-region ownership and tracking
  record. Then choose the kind: an unresolved `reserved` or `disputed`
  ready attempt keeps its existing notice. Otherwise the kind is `issue`
  and `_draft_action` (which would call `candidate()`) is never reached.
  Publication then follows the unchanged live re-read, watch and
  `publish_handoff` steps.
- **Rationale**: Publication from the sweep must stay behind the same trust
  checks as every other handoff (FR-007). Never losing a dispute is an
  existing invariant. Paused work returns earlier and stays silent
  (FR-006).
- **Alternatives considered**: Publish right at the label check (rejected:
  it would bypass the trusted-checkout checks).

## R5. Clearing the notice after correction

- **Decision**: No extra code. When a maintainer adds `bug` or
  `sdd:feature`, the next sweep takes the normal path. The next handoff it
  publishes replaces the region, and a successful ready publishes the
  **Ready** handoff.
- **Rationale**: `with_handoff` always replaces the single owned handoff
  region, so no leftover manual notice remains (User Story 2, scenario 2).

## R6. Documentation

- **Decision**: In `docs/setup.md` (Cloud draft readiness, capability step
  1), name both eligible issue types. In `docs/process.md`, say "feature or
  bug fix" in the automatic readiness paragraph and add the ineligible
  closing issue to the **Manual action required** examples.
- **Rationale**: FR-009.

## R7. Publication race: a draft made ready during the `issue` write

- **Context**: Review threads E5009379866 and E5009459585. `publish_handoff`
  in `tooling/ci/status_block.py` checks the live revision before it
  PATCHes the body. If a maintainer selects **Ready for review** after
  that read and before the PATCH, the PATCH installs the draft-only
  `issue` handoff on a ready pull request. The post-write read sees the
  transition and suppresses the summary (6de8648), but the body keeps the
  stale advice. That breaks the contract's ready row: summary nothing, PR
  status unchanged.
- **Decision**: Reconcile only the exact handoff this call installed.
  When the original handoff kind is `issue` and the post-write read shows
  the pull request is no longer a draft, `publish_handoff`:
  1. Confirms ownership on that read: the same number, open, same
     repository, the same head SHA, the same closing issue
     (`matches_issue`), exactly one status region and one handoff region,
     and a handoff region that is byte for byte the one this call wrote
     into `updated`. This covers the `issue` notice and its `hold` or
     `return` rendering.
  2. Builds the cleaned body from that live body: it replaces only the
     handoff region with the pre-write body's handoff region, or removes
     it when the pre-write body had none. Every other byte of the live
     body, including concurrent edits, stays.
  3. Re-reads immediately before the cleanup PATCH and writes only if the
     revision equals the post-write read's revision. After the PATCH it
     re-reads again and requires the cleaned body with an otherwise
     unchanged revision, apart from `updated_at`.
  4. Never calls the tracking `notice`, so the `sdd:ready-tracked` record
     gets no notice for that round, and prints nothing to the summary
     when the cleanup is verified.
  5. When any check fails, a read or write raises, or the revision moves
     again, it writes nothing more and prints one summary-only line:
     `**Manual action required** · <head12> · Maintainer: this pull
     request became ready while the sweep published the ineligible-issue
     notice, and the sweep couldn't confirm removing it. Remove that
     notice from the pull request status if it's still there.` If the
     last read shows a draft again, the existing draft fallback applies
     instead (the `issue` text in the summary).
  `disputed` and `uncertain` handoffs are never reconciled or suppressed,
  and their behavior stays as tested today.
- **Rationale**: The write can't be made conditional on the draft state.
  The REST `PATCH /repos/{owner}/{repo}/pulls/{n}` ignores `If-Match`: it
  answers 412 but still applies the body
  ([community discussion #50084](https://github.com/orgs/community/discussions/50084)),
  and the GraphQL `updatePullRequest` mutation has no precondition input.
  Exact-match reconciliation removes only bytes this call owns, so a
  concurrent author edit survives, and an edited or moved notice is left
  for a person rather than overwritten. The remaining window between the
  pre-cleanup read and the cleanup PATCH is the same bounded window every
  status write already accepts; the post-cleanup read detects a loss and
  reports it.
- **Alternatives considered**: An `If-Match` conditional PATCH (rejected:
  GitHub applies the write despite the 412). A GraphQL conditional update
  (rejected: no such input). Restoring the whole pre-write body (rejected:
  it overwrites concurrent edits to the title area, author text and
  checklists). Removing any `issue` handoff found on a ready pull request
  (rejected: it could remove a notice this call didn't write, or one a
  person edited). Leaving the body and only printing a summary warning
  (rejected: the ready row requires the PR status to stay unchanged when
  the cleanup can be verified). Re-reading once more just before the first
  PATCH (rejected: it narrows the window but can't close it, so the
  reconciliation is still needed).
