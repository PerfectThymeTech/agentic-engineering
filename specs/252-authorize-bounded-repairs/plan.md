# Implementation Plan: Authorize bounded CI repairs

**Branch**: `marvinbuss-repair-authorization-gates` | **Date**: 2026-12-22 (revision 2) | **Spec**: [#252](spec.md)

**Input**: [Human clarification](spec.md#session-2026-12-21),
[clarify round 2](spec.md#session-2026-12-22),
[review reconciliation](research.md#review-reconciliation-revision-2),
[analysis decisions](research.md#analysis-decisions) and
[baseline reproduction](research.md).

## Summary

Add a repair obligation alongside, never instead of, the existing convergence
gate. The implementing agent may ask about a confirmed defect and handle a
named answer without first passing the check that needs the fix. The answer
only permits one bounded correction on the question's revision. The normal
completion, independent review, readiness, queue and human merge rules remain.

## Technical Context

- Python 3 standard library, existing Spec Kit commands, Git and GitHub
  CLI reads. Run within existing Copilot and GitHub-hosted Linux contexts.
  Use the existing PR comment channel and feature ledger; no database,
  new service, workflow trigger, token, permission or automatic retry.
- One approved feature and PR, one attributable implementing writer and one
  current question per repair scope. Preserve all time, phase, pass, task
  and recovery limits. Bound reads to the relevant PR, runs and history;
  paginated reads must be complete or stop. No polling loop.
- Test with offline `unittest` fixtures. Follow the existing Harness checks
  including ShellCheck, PSScriptAnalyzer, action pinning, actionlint and
  gh-aw validation. [Quickstart](quickstart.md) lists commands and outcomes.

## Constitution Check

Before research and after design: compatible with I-VII. This is a dedicated
framework change for #252, not a fix on another feature. The human answered
both clarify rounds; analysis and a fresh implementation approval are
required before revision 2 is built. The withheld security threads and
CodeQL disposition stay with the maintainer. Reproduce first, recheck all evidence, preserve checks and review
independence, and leave merge to a human. Validate untrusted inputs using
existing privileges. Keep each task traceable to one outcome and use
Conventional Commits referencing #252. No exception requested.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [State and evidence](data-model.md) ·
[Repair contract](contracts/repair.md) · [Validation](quickstart.md)

### Source code (repository root)

1. **Record and ask (FR-001/002).** Extend `gates.py` in
   `tooling/speckit/extensions/agentic/scripts/python/` with an optional
   repair state and validated history. Add the question path to
   `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md`
   and `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md`.
   Separate comparison results from authority: preserve `convergence.py`
   gap matching, and never map missing review evidence to a code task.
2. **Decide and constrain (FR-003 through FR-006).** Isolate the read-only
   decision in `tooling/ci/repair.py`, using trusted base code for live
   evidence and fixture inputs in tests. Reuse `ci_recovery.py` attribution,
   `auto_continue.py` trust rules and `sdd_gates.py` approval comparisons;
   check every intervening revision. Do not weaken automatic recovery's
   entry conditions. Before the first edit, a capability check proves
   native writer identity and that the publication route rejects a changed
   head; if either is unproven, stop before editing. A conflict between
   replies needs a fresh question listing each one. The existing start,
   converge and `speckit.implement.wrap.md` commands enforce the same
   [preflight](contracts/repair.md) before task or code changes and before
   publication. Update the shared SDD rules in
   `.github/copilot-instructions.md` to distinguish this manual path.
3. **Verify separately (FR-007).** Keep incomplete work visibly incomplete
   even for older readers. Reject contradictory state in ledger checks,
   `tooling/ci/sdd_gates.py`, `auto_continue.py` and the shared
   `ci_recovery.approved_feature` reader used by readiness. Exercise both
   PR and merge-group evaluation. No repair-only success path in CI.
4. **Explain and validate (FR-008).** Extend `tooling/ci/status_block.py`
   and `docs/process.md`. Read the current question without treating
   the status as authority. Keep existing PR text outside the managed
   region. Use supported Spec Kit sync on source changes, including
   generated prompt and manifest verification; never patch installed
   copies independently.

### Revision 2 (review on #265, [clarify round 2](spec.md#session-2026-12-22))

The revision-1 implementation (T001-T011) stays and is corrected in place.
Each item names the files that change and the requirement it serves.

5. **Hosted CI evidence and disproval (FR-001, FR-002).** In
   `tooling/ci/repair.py`, resolve the failed run, latest attempt, job,
   step and tested revisions through `ci_recovery_github` reads at
   question, preflight and publish time; request fields only select which
   failure to read. A later successful attempt retires the defect and its
   question without a grant. Questions count only after their episode's
   `repair-required` transition.
6. **Authority and holds (FR-004, Q12, Q16).** Resolve the feature with the
   existing `sdd_gates` ownership check from the PR's changed files. Find
   the approval receipt: an unedited write-access comment answering the
   approval question for the approved design revision, read with the
   `auto_continue` trust rule; none means stop. Apply the Q16 hold rule in
   preflight, convergence routing and `status_block.py`. The implement
   wrapper never sets `awaiting=agent` for a bounded repair.
7. **Defect-bound scope and delta (FR-005, FR-011, Q14).** Derive each
   defect's paths and checks from `tasks.md` at the approval commit and
   the hosted failure; the request may only narrow them. Enforce the
   shared-path rule, the single ledger transition and the unchanged other
   gates in `check_delta`, and read changed files with `lstat` inside the
   checkout only.
8. **Writer attempt and publication record (FR-006, FR-010, Q13).** Bind
   grants to run and attempt. Post the publication record comment just
   before the single `createCommitOnBranch` send, treat any earlier record
   as a used grant, reconcile against the remote commit and delta, and
   never push the repair checkout after a rejected, uncertain or invalid
   send. Validate existing local edits on resume.
9. **Explicit replies (FR-003, Q15).** Replace the line scanner with a
   whole-comment match: the trimmed body must be exactly one instruction.
10. **Trusted helper (FR-009, Q11).** Converge step 7 extracts the default
    branch's `tooling/ci` to a temporary directory (the `sdd-gates.yml`
    pattern) and runs `repair.py` from there; without the helper it stops.
11. **Verification resume and proof (FR-007).** Route `verification-due`
    to the ordinary full final pass. Write the canonical pass record from
    the converge wrapper, and validate it with one parser in `gates.py`
    that `sdd_gates.py` and the readiness and recovery reader in
    `ci_recovery.py` share. Apply the ordering and tree rules there.
12. **Status and stops (FR-008).** In `status_block.py` a recorded stop or
    unreconciled publication outranks a grant, superseded CI shows as
    unverified, Q16 non-blocking threads stay in Blockers. `sdd_gates.evaluate`
    defaults missing counts to unknown.
13. **Prompts and docs (FR-012).** Update the start, converge and implement
    sources, `.github/copilot-instructions.md` and `docs/process.md`
    (changed human steps from Q12 and Q15, CHANGELOG), and regenerate
    installed copies, skills and manifest digests.

## Alternatives rejected

- Clearing `awaiting=human`, changing a label or admitting blocked PRs to
  automatic recovery loses independent blockers and invites duplicate work.
- Requiring green merge gates before any correction recreates the deadlock.
  Accepting focused checks as final proof hides unrelated regressions.
- A new lock service, manual override token or workflow permission changes
  the trust boundary. When native ownership cannot be proved, stop instead.
- A branch-wide or reusable grant cannot distinguish selected defects from
  a subsequent regression. An instruction before the current question is
  not a reply to it.
- Checking the head only just before publishing leaves a race window (U1).
  A separate capability study before planning (Q4 B) was not chosen; the
  pre-edit check fails closed instead.
- Letting the newest conflicting reply win decides by timing. A reply that
  lists the replies it replaces (Q5 B) invites partial or mistyped lists;
  the fresh question carries the complete list instead.
- Running the verifier from the merge base (Q11 B) or the PR checkout (Q11 C)
  lets a branch change the code that checks it.
- Trusting the ledger approval commit (Q12 B) can't show that a person
  approved; disabling repairs without a confirmation route (Q12 C) removes
  the path for live-approved features.
- A ledger commit before sending (Q13 B) moves the authorized head; a local
  marker (Q13 C) is lost with the workspace.
- Allowing a shared path for any selected defect (Q14 B) or question-wide
  paths (Q14 C) lets one grant change another defect's outcome.
- Scanning prose for an instruction line (Q15 B) kept finding hidden forms.
- Blocking on every escalated thread (Q16 B) hides the independent repair
  path; ignoring review threads (Q16 C) can bypass a decision on the same
  outcome.
