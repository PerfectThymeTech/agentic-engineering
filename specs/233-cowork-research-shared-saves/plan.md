# Implementation Plan: Cowork research and shared saves

**Branch**: `marvinbuss-cowork-research-and-shared-saves` | **Date**: 2026-12-18 | **Spec**: [#233](spec.md)

**Input**: `specs/233-cowork-research-shared-saves/spec.md` on the Cowork
baseline `8dae94f7`.

## Summary

Extend one Workbench cycle from opening a colleague's location through
research, repeatable lead questions, a reviewed provisional handoff and
verified local publication. Ship the roles and helper together as a 2.0.0
candidate because routing and question contracts change. Do not install it.

## Technical Context

- **Language/Version**: Existing Python 3 standard library, Markdown Agent
  Skills and bundled JSON schemas. No new service, dependency or account.
- **Storage and host**: Cowork reads approved context and public sources
  when available. The local helper operates on private work and an authorized
  single-writer folder, not URLs. Use the current manifest and registers.
- **Testing**: `unittest` on Windows and Linux; `lint-artifacts.py --skills`,
  `validate-schemas.py --self-check`, `package-skills.py` and extracted
  helpers. [Quickstart](quickstart.md) names commands. Repository CI runs
  `python3 -m unittest discover -s tooling/tests -v` and action pin and
  workflow checks; it does not replace these Workbench tests.
- **Scale and constraints**: One project per cycle, one pending question,
  five to ten slots per round, 13 role archives and one fallback. Respect
  20,000 characters per skill entry and 20 companion files. Use synthetic
  tests only and never assume remote write, tenant policy or web access.

## Constitution Check

Before research and after design: issue-linked scope, human-confirmed
interaction, tests with each change, standard-library tools, no framework
edits, least privilege and independent review retained. Analysis and named
human approval are still required before implementation. A separate reviewer
and maintainer own review and merge. No exception requested.

## Project Structure

### Documentation (this feature)

`specs/233-cowork-research-shared-saves/` contains [research](research.md),
[data model](data-model.md), [contracts](contracts/workbench.md), quickstart,
spec, checklist, questions, ledger and task list.

### Source Code (repository root)

Under `cowork/architecture-workbench/`:

1. Reuse `tools/workbench.py` identity, readiness, work markers, checks and
   summary. Expose a read-only destination check; route first-time and
   returning participants in `skills/arch-onboarding` and `arch-orchestrator`.
   Generate a meaningful pre-meeting pack for an explicit sparse discovery
   save. Limit the missing-context-view exception to this verified case.
2. Add `skills/arch-research/SKILL.md`, integrate the existing web-public
   source and evidence records, role registry, spike routing, review and
   options guidance. Keep public evidence separate from customer readiness.
3. Extend the cycle and question contracts in `schemas/`, question helper,
   `skills/arch-clarify`, discovery, meeting and shared interaction guidance.
   Explicitly record continuation and preserve existing checkpoints.
4. Prepare one preflighted private draft folder for transfer. Reuse import,
   lock and confirmation. Bind original file state to publication, compare
   each write and recheck the resulting inventory before the manifest.
   Preserve partial recovery and label local-only results.
5. Keep role versions, `tools/package-skills.py`, examples, operating guide,
   README, changelog and `docs/architecture-workbench.md` aligned. Use
   `tests/` for focused regressions and one combined synthetic journey.

**Structure Decision**: One integrated cycle with one shared build identity;
no parallel save engine. Reject replacing the record with a ZIP (breaks
resume), using a path as shared identity (device-specific), making public
docs customer facts (unearned maturity), resetting counts after five (loses
history), and globally relaxing diagrams or approval (weakens real designs).
See research for the rejected remote batch routes.
