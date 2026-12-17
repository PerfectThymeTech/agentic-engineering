# Implementation Plan: Promote eligible cloud drafts

**Branch**: `copilot/feature-automatically-mark-cloud-drafts-ready` | **Date**: 2026-12-17 | **Spec**: [#182](spec.md)

**Input**: [Clarification and analysis decisions](spec.md#clarifications). Design only; not authorization to run or activate the change.

## Summary

Move the decision out of the unfinished gates job and into the existing
per-PR sweep. Compute the decision from fresh GitHub data, never a PR
summary. Reuse the manual notice when automatic action is unsafe. Confirm
uncertain ready writes only from the original writer, exact revision and
round, and complete verified intervening history. After either form of
readiness, verify three independent starts, not outcomes.
See [research](research.md) for evidence and rejected alternatives.

## Technical Context

- **Stack:** Python 3 standard library, `gh` and GitHub Actions on hosted
  Linux, matching the existing sweep, harness and available permissions.
  No application framework, new dependency, runner or dispatch service.
- **Storage:** GitHub timeline, Actions runs/jobs and a bot tracking label
  reserved before one verified PR comment holding per-round notices and
  receipts. Persist writer identity and timeline boundary for ready
  reservations, and uniquely bind any gates-recovery dispatch to its PR,
  head, round and ready event. No database; the PR description is
  presentation only.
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
   eligibility rechecks, one ready operation and reconciliation. Block any
   detected change before the call. Confirm a later ready observation after
   an uncertain write only when the persisted writer matches the ready
   actor, head and draft round are unchanged, and complete verified history
   since reservation rules out intervening pushes, holds (including removed
   holds) and conversions. Otherwise require manual reconciliation, with
   no retry, reversal, downstream dispatch or verified-start claim. For
   undisputed handoffs, including manual readiness, verify native reviews
   and full CI by the exact dispatch reservation's returned run ID, current
   attempt and jobs. Never infer review success, change findings or grant
   merge authority.
3. **Connect once.** In `.github/workflows/sdd-triage-sweep.yml`, run
   the helper inside the existing per-PR queue on trusted default-branch
   events only, before ordinary triage so the latter re-reads live state.
   Do not use PR-context waits, continuation callbacks or repair jobs as
   writers. Keep `AGENTIC_WORKFLOWS` and job permissions unchanged. Read
   the relay only in the trusted step; pass no credentials to PR code.
   Limit handoff failures to a sanitized summary without disabling triage.
4. **Preserve the fallback and verified starts.** When automation is off,
   suppress the manual readiness reminder only while `sdd:hold-ready` is
   currently present; removal restores it unless verified tracking history
   independently prevents a duplicate. Preserve return-to-draft protections.
   For post-ready gates, accept verified
   `pull_request_review` runs, uniquely bound `workflow_dispatch` recovery
   runs and reruns whose current attempt started after readiness. Verify
   workflow, PR, head, round, attempt and jobs; ambiguous associations remain
   missing. Keep the full-CI dispatch receipt requirement separate.
   Pass the existing `SDD_MAINTAINERS` variable to the `sdd-gates.yml`
   status-refresh step and check the notification and status call sites for
   consistent identity handling. Do not change variable values or
   permissions. Keep non-cloud, assessment, local and merge-group paths
   unchanged.
5. **Adoption.** Ship `sdd:hold-ready` and the distinct `sdd:ready-tracked`
   label in `tooling/repo/labels.txt`,
   the policy, operator guidance in `docs/setup.md` and `docs/process.md`
   and cloud-only wording in the `tooling/speckit` PR command source.
   Leave generated copies to Spec Kit sync. Test in `tooling/tests/`.

## Trade-offs from analysis

- Waiting for an atomic ready operation would leave GitHub manual: it has
  no expected-head or hold condition. Confirm an uncertain success only
  from the matching writer/ready actor, same head and round, and complete
  verified history; otherwise stop for manual reconciliation. This rejects
  trusting the current ready flag, retrying an ambiguous write or inferring
  that a removed hold never existed.
- A comment alone loses its attempt history on deletion. Sweep logs can
  expire. Verify the independent label history and comment together or stop.
- Matching by SHA or time can select another round's run. GitHub returns
  a run ID, so no new CI inputs or changes to other dispatch callers are
  needed. An uncertain dispatch is never repeated.
- Grouped record descriptions obscured which fields each task enforces.
  Use the [named fields](data-model.md) directly rather than inferred aliases.
- A historical hold label must not suppress a manual notice forever after
  automation is disabled. Check only the current temporary label for
  hold-related suppression, while retaining the separate tracking-history
  duplicate safeguard and human return-to-draft hold.
- A creation timestamp cannot establish that a rerun actually started after
  readiness. Verify the current attempt's start time and actual jobs, and
  bind a recovery dispatch to the current PR/head/ready event. An ambiguous
  match remains missing; the full-CI receipt is still mandatory.
- A configured maintainer absent from individual CODEOWNERS entries must
  remain visible to the status refresh. Pass the already-supported
  `SDD_MAINTAINERS` value through the existing step; changing the value,
  permissions or policy is out of scope.
