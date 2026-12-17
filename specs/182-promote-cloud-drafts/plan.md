# Implementation Plan: Promote eligible cloud drafts

**Branch**: `copilot/feature-automatically-mark-cloud-drafts-ready` | **Date**: 2026-12-17 | **Spec**: [#182](spec.md)

**Input**: [Round 1 decisions](spec.md#clarifications). Design only; not authorization to run or activate the change.

## Summary

Move the decision out of the unfinished gates job and into the existing
per-PR sweep. Compute the decision from fresh GitHub data, never a PR
summary. Reuse the manual notice when automatic action is unsafe. After
either form of readiness, verify three independent starts, not outcomes.
See [research](research.md) for evidence and rejected alternatives.

## Technical Context

- **Stack:** Python 3 standard library, `gh` and GitHub Actions on hosted
  Linux, matching the existing sweep, harness and available permissions.
  No application framework, new dependency, runner or dispatch service.
- **Storage:** GitHub timeline, Actions runs/jobs and one updatable
  Actions-bot handoff comment per draft round for receipts and notification.
  No database; the PR description is presentation only.
- **Scope and timing:** One open cloud feature PR per serialized writer.
  Bound paginated reads by a shared deadline within the existing five-minute
  job; defer on partial data. No sleep waiting for reviews. Evaluate the
  five-minute threshold on the first subsequent activity or scheduled check.
- **Verification:** `unittest` with fake GitHub responses, clock and writes.
  [Quickstart](quickstart.md) lists CI commands, workflow lint, manual
  inspection and the separate maintainer capability check. No project build
  is defined beyond the template placeholder.

## Constitution Check

Pre-research and post-design: I–II, issue-linked spec and human decisions
before code; III, failing tests first within each behavior commit; IV,
one dedicated harness feature and no unrelated generated edits; V, no
self-review, approval, finding disposition, merge or queue changes; VI,
trusted code, existing permissions, no new actions, hostile input tests;
VII, scoped helpers and explicit trade-offs. No constitutional exception.
Implementation and rollout remain separate from this planning session.

## Project Structure

### Documentation (this feature)

[Specification](spec.md) → [research](research.md) → [state and identity](data-model.md)
→ [handoff contract](contracts/readiness.md) → [validation](quickstart.md)
→ [tasks](tasks.md). Human decisions and progress stay in the feature ledger.

### Source Code (repository root)

1. **Observe and decide (FR-001–004).** Separate pure policy in
   `tooling/ci/readiness.py` from GitHub reads and bounded writes in
   `tooling/ci/readiness_github.py`. Reuse the existing recovery and
   continuation readers, not their side effects. Verify the live default
   branch, its versioned policy and trusted workflow sources before using
   the supported job mapping. Treat a changed or unsupported mapping as
   manual. Reject ambiguous identity, stale checks and unresolved holds.
2. **Prepare the entire handoff before wiring it (FR-005–009).** Publish
   through `status_block.py` and `notify.py`. Serialize reservations,
   eligibility rechecks, one ready operation and reconciliation. Confirm
   native review starts and scoped full CI even for manual readiness.
   Never infer review success, change findings or grant merge authority.
3. **Connect once.** In `.github/workflows/sdd-triage-sweep.yml`, run
   the helper inside the existing per-PR queue on trusted default-branch
   events only, before ordinary triage so the latter re-reads live state.
   Do not use PR-context waits, continuation callbacks or repair jobs as
   writers. Keep `AGENTIC_WORKFLOWS` and job permissions unchanged. Read
   the relay only in the trusted step; pass no credentials to PR code.
   Limit handoff failures to a sanitized summary without disabling triage.
4. **Preserve the fallback.** Coordinate `.github/workflows/sdd-gates.yml`
   and `notify.py` with the sweep in the same change. Avoid competing
   draft prompts while the sweep owns the handoff. When unavailable, retain
   manual guidance and check summaries including read-only forks. Keep
   non-cloud, assessment, local and merge-group paths unchanged.
5. **Adoption.** Ship the removable label in `tooling/repo/labels.txt`,
   the policy, operator guidance in `docs/setup.md` and `docs/process.md`
   and cloud-only wording in the `tooling/speckit` PR command source.
   Leave generated copies to Spec Kit sync. Test in `tooling/tests/`.
