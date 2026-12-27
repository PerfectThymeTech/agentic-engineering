# Implementation Plan: Detect oversized SDD features

**Branch**: `copilot/detect-oversized-sdd-features` | **Date**: 2026-12-18 | **Spec**: [#103](spec.md)

## Summary

Measure each generated plan, then include one advisory `SIZE` in ordinary
analysis when a fixed limit is exceeded. The agent proposes outcomes from
the specification, not batches of tasks. Check the proposal against the
parent criteria before offering a split. Reconcile the human's delivery
choice separately from implementation approval.

## Technical Context

- **Runtime and hosting:** Python 3 standard library and the existing Spec
  Kit Markdown preset on local clients, Copilot and GitHub-hosted Linux.
  No application framework, packages, network service or credentials.
- **Storage:** Read existing artifacts; use JSON only in memory or over
  stdin/stdout. Persist evidence in questions and ledger history, not a new store.
- **Scale:** One feature per run. Scan task lines once, check ownership by
  criterion ID and order slices by dependencies. No display or session cap
  on the inventory. Ordinary plans need no proposal.
- **Checks:** `.github/workflows/ci.yml` runs `python3 -m unittest discover -s tooling/tests -v`
  for the harness. No Python or Markdown formatter is configured; use
  `git diff --check`. ShellCheck and PSScriptAnalyzer cover scripts not
  changed here. Project checks have no application build. See [quickstart](quickstart.md).

## Constitution Check

Before research and after design: passes I–VII. #103 is the dedicated
harness change. Test behavior first, retain human decisions, independent
review, CI and human merge. A threshold cannot waive a Principle IV
conflict. Each accepted slice has its own issue, feature, branch and PR.
Treat input as data, require source evidence and give the helper no write
authority. No exceptions.

## Project Structure

### Documentation (this feature)

[Research](research.md) explains the existing loops. The [model](data-model.md)
and [contract](contracts/size.md) define the handoff and its validation.
`tasks.md` sequences implementation after approval.

### Source Code (repository root)

1. **Measure (FR-001–002).** In `tooling/speckit/extensions/agentic/scripts/python/size.py`
   reuse task and section syntax from `gates.py` without changing progress.
   Return measurements, exceeded dimensions and locations. Reject
   incomplete inputs; don't infer smallness from a parse error.
2. **Propose (FR-003–005, FR-008).** In the same read-only helper check
   proposed slices against an independently inventoried set of parent
   requirements and criteria. Derive parallel groups from prerequisites.
   The analyst verifies independence, ownership and integration checks
   against the spec and plan, including shared files or contracts.
3. **Reconcile (FR-006).** Use `decisions.py` for source checks, stable IDs,
   invalidation and scan coverage. Narrowly distinguish continuing
   checkpoint choices from failed fixes as specified in the contract.
   Keep the generic verification and risk rules intact.
4. **Connect (FR-001–008).** In `tooling/speckit/presets/agentic-sdd/commands/`
   replace the conversion suggestion in `speckit.tasks.wrap.md` with
   measurement. In `speckit.analyze.wrap.md` remeasure on every pass before
   grouping, present the verified proposal and handle the choice between
   passes. Update `docs/process.md` and `CHANGELOG.md`. Use Spec Kit sync
   for generated copies, never hand-edit them.
5. **Verify.** Exercise the CLI, decision replay and source wrappers with
   `tooling/tests/test_feature_size.py` and `test_sdd_decisions.py`.
   Check the rendered decision and end-to-end paths in the quickstart.

## Alternatives rejected

- Remaining-task counts miss completed work; story IDs miss repeated phases.
- A prompt during generation duplicates analysis and bypasses reconciliation.
  A separate store or epic PR gives #177 a second source of truth.
- Task conversion cannot infer independently deliverable outcomes or
  substitute for explicit human selection. Keep the standalone tool separate.
- Suppressing recurring findings hides coverage. Reasking for every count
  change contradicts Q3. Keep current measurements separate from the
  verified basis of the answer.
