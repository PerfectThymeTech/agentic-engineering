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
  record. Then choose the kind: an unresolved `reserved`, `disputed` or
  `uncertain` ready attempt keeps its existing notice. Otherwise the kind is `issue`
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
  transition and suppresses the summary (6de8648), so the stale advice
  stays in the body with no report at all. If the post-write read fails,
  the fallback prints the draft `issue` text, which may be wrong too.
- **Decision** (analyze round 4, P260-a4: Q8: B, which controls; Q9–Q12
  and Q14: A where consistent with it): report the race and never write
  again. Once the `issue` PATCH has been sent, `publish_handoff`:
  1. Never sends another body PATCH, never restores an earlier body or
     handoff and records a tracking notice only when the post-write read
     confirms a draft, as today.
  2. Prints a neutral summary-only line when the PATCH raised (applied or
     not) or the post-write read fails (Q9: A), because the state is
     unknown.
  3. Prints the summary-only race line when the post-write read shows a
     ready pull request whose revision equals the pre-write snapshot
     except `draft`, `body` and `updated_at` (Q10: A), and whose handoff
     region, located by the one helper `with_handoff` also uses, equals
     byte for byte the region this call wrote (Q11: A). Any other ready
     result gets the neutral line.
  4. Keeps the existing draft path when the post-write read shows a draft
     (Q12: A): when the revision moved, or the round changed even with a
     matching revision, it raises, prints the text rendered at the
     pre-write read and records no tracking notice for the old round.
  An unchanged body sends no PATCH and keeps today's path. A post-write
  read that returns unusable data counts as a failed read (step 2),
  including one with no string `body` or no value for any other field
  the pre-write revision snapshot compares (apart from `updated_at`): a
  missing value is never read as a changed revision, on the ready or the
  draft path.
  `disputed` and `uncertain` handoffs keep their behavior. Q13 (restore or
  remove) and the cleanup-write count in Q14 only applied to a cleanup
  write, so they don't apply. Acceptance stays in T005 (Q14: A).
- **Residual stale guidance**: the race line leaves the `issue` notice in
  the ready pull request's status. It stays until a maintainer removes it
  or a later SDD gates status refresh rebuilds the block. The refresh
  never copies the handoff from the body; it uses the tracking record
  (`status_block.tracked_notice`) only on tracked pull requests, and
  `notify.saved_handoff` doesn't reconstruct a stored draft-only notice
  for a ready pull request, so the refresh normally drops it. No refresh is guaranteed soon:
  the sweep's `GITHUB_TOKEN` write starts no workflow, a `ready_for_review`
  refresh can run before the PATCH lands, the refresh skips a changed head,
  ambiguous markers or a pull request that changed during the refresh, and
  a later sweep that still reads a ready pull request with an ineligible
  issue stays silent. The neutral line can leave the same stale notice
  (or none, if the PATCH didn't apply), and the summary is the only
  report.
- **Accepted limitation (P260-a5, Q15: B)**: when the `issue` PATCH
  fails, or its result can't be confirmed, while the pull request stays a
  draft, that sweep's summary carries only the neutral line, not the
  reason, and the pull request status may lack the notice or carry it
  unconfirmed. SC-002 and FR-004 aren't narrowed in `spec.md`: the
  maintainer accepted this scoped gap as a known risk at design
  `90840ee` ([PR #262 comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/262#issuecomment-7971097299),
  recorded in `gates.md` under Accepted risks). The approved design
  already had the gap. A later sweep that still reads the draft in scope
  and successfully completes publication republishes the notice: it
  sends the one `issue` body PATCH only if its newly rendered body
  differs from the live body; otherwise it sends none and records the
  notice through today's unchanged-body path. Only a later `issue` body
  PATCH that again fails or can't be confirmed while the pull request
  stays a draft falls under this acceptance; any other publication
  failure keeps today's draft fallback. Whether the earlier PATCH
  applied doesn't decide which, because a status refresh can rebuild the
  body in between. The fix adds no second write for this case
  (Q8: B), and the neutral line stays as Q9: A defines it.
- **Rationale**: The write can't be made conditional on the draft state.
  The REST `PATCH /repos/{owner}/{repo}/pulls/{n}` ignores `If-Match`: it
  answers 412 but still applies the body
  ([community discussion #50084](https://github.com/orgs/community/discussions/50084)),
  and the GraphQL `updatePullRequest` mutation has no precondition input.
  Any cleanup write therefore has its own unguarded window in which it
  could overwrite a person's edit without anyone noticing. The maintainer
  preferred a stale but reported notice over that risk (Q8: B). The trust
  and region checks keep the race line from naming a notice the sweep
  didn't write, or from claiming a race after unrelated changes.
- **Alternatives considered**: An `If-Match` conditional PATCH (rejected:
  GitHub applies the write despite the 412). A GraphQL conditional update
  (rejected: no such input). Restoring the whole pre-write body (rejected:
  it overwrites concurrent edits to the title area, author text and
  checklists). Removing any `issue` handoff found on a ready pull request
  (rejected: it could remove a notice this call didn't write, or one a
  person edited). Reconciling only the exact written handoff with a
  second, re-read-guarded PATCH (the pass 4 design; rejected by Q8: B
  because the window between its read and write stays unguarded).
  Printing the draft `issue` text or recording a tracking notice after an
  unconfirmed write (rejected by Q9: A). Re-reading once more just before
  the first PATCH (rejected: it narrows the window but can't close it).
