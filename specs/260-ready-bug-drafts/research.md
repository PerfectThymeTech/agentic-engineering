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
