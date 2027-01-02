# Implementation Plan: Stabilize Cowork handoff

**Branch**: `feature/cowork-architecture-workbench` | **Date**: 2026-12-15 | **Spec**: [#169](spec.md)

## Summary

Restore the existing workflow on the Workbench branch. Use the PC helper
as the single transfer authority and preserve the three-round cap. A person
must still make every real decision. Reproduce the regressions before fixes,
then run a separate verification of the exact distributable.

## Technical Context

- **Language and dependencies**: existing Python 3 standard library for a
  portable offline CLI; Markdown skills and existing JSON schemas for both
  packages. No new services, packages or hosted state.
- **Storage and scale**: one local numbered record tree per project, one
  pending cycle, up to three reviews, twelve roles. Disposable working
  copies only in tests. Preserve idle legacy history and build isolation.
- **Platform and testing**: Windows and Linux, unittest, existing schema
  self-check, artifact/skill lint and golden evaluator. [Quickstart](quickstart.md)
  lists the commands to run locally and on a Linux runner. Native interaction
  and model identity require separate observation, never a CI proxy.
- **Performance**: bounded local contention, not distributed locking. Limit
  work to the current record and its applicable history. Do not hold a
  local mutex while waiting for a person.

## Constitution Check

Before research and after design: issue, focused specification and human
clarification recorded; analysis and implementation approval still required.
Test first, no customer data, synthetic examples only, no new dependencies,
no shared framework edits. This is branch work only; no PR, merge, release,
installation or claim of independent review. Separate reviews and CI remain
required before any future merge. No constitutional exception requested.

## Project Structure

### Documentation (this feature)

[Research](research.md), [data model](data-model.md), [handoff contract](contracts/handoff.md),
[quickstart](quickstart.md), [tasks](tasks.md), [ledger](gates.md) and [answers](questions.md).

### Source Code (repository root)

Under `cowork/architecture-workbench/`:

1. `tools/workbench.py` and `schemas/`: reuse the import overlay and
   preflight on a disposable tree, before review exhaustion and on the
   actual exported draft. Preserve historical reviewed material and verify
   each receipt; recheck changed evidence without rewriting older rounds.
2. Reuse question, selection, approval and finding paths for typed blockers
   and bound answer events. Serialize local read/modify/write operations
   around a stable OS lock; retain the manifest as the recovery marker.
3. Reuse the native card presenter and add explicit Skip handling. Generate
   bounded sections from current registers, verify them without silently
   editing transfer inputs, and validate view sources and local links.
   Unsupported semantics and visual quality require reviewer judgment.
4. `skills/`, `tests/`, `tools/package-skills.py`, operator docs, README,
   changelog and `docs/architecture-workbench.md` at repository root:
   align both layouts, scripts, scenarios, negative controls and guidance.

## Complexity Tracking

Use a single helper rather than a separate handoff validator (drift);
revision-specific evidence rather than ignoring item hashes (stale fixes);
local OS exclusion rather than a second persistent ownership ledger
(orphan recovery); generated sections rather than replacing whole documents
(manual content loss). See [research](research.md) for the evidence.
