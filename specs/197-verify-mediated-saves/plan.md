# Implementation Plan: Verify agent-mediated OneDrive saves

**Branch**: `marvinbuss-cowork-live-architecture-simulation` | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Issue #197. Add an opt-in connector-mediated path, not a change
to the previous stabilization scope.

## Summary

Keep Cowork as the caller of approved file operations. Add a separate
`mediated` helper interface for capability checks, byte comparison and an
ordered publication contract. Use real Workbench-generated synthetic C000
and C001 trees for controlled rehearsals. An isolated local copy may be
used to compute expected bytes, never as proof of the remote result.

The observed connector cannot presently prove version-bound read-back,
conditional replacement, durable ownership and recovery. The shipped
live entry must name missing capabilities and stop before writing. No
configuration flag, local evidence file or CLI command can unlock a
verified cloud result. The successful path is exercised only as a labelled
rehearsal until a trusted runtime boundary exists.

## Technical Context

- **Language and dependencies:** Python 3 standard library and existing
  Workbench skills. No new runtime, network client, installation or host.
- **Storage:** OneDrive remains the intended private test record. Local
  synthetic base, generated candidate and read-back trees are separate
  temporary directories. Persist the original request and observed progress
  in the test harness to exercise restart; never rely on task scratch to
  recover a real publication.
- **Testing and lint:** `unittest`, schema checks, Workbench skill lint
  and `git diff --check` as listed in [quickstart.md](quickstart.md).
  Repository CI runs `python3 -m unittest discover -s tooling/tests -v`;
  run the Workbench tests separately because that selector excludes them.
- **Platform and scale:** Cowork and local Windows/Linux Python. One project
  and one writer per attempt. Compare files in chunks, one ordered pass
  per inventory; no connector calls implicit in validation.
- **Constraints:** Preserve existing direct, draft and output-only paths.
  No production data, permission expansion, publication of private details,
  new backend or installation into a live account.

## Constitution Check

Before research and after design: I and IV, issue-linked isolated feature;
II, clarification recorded and implementation remains gated; III, tests
first for every story; V, separate reviewer and human confirmation, no
self-approval; VI, least privilege, strict input checks, no new dependencies;
VII, reuse validators and publication order. No exception requested.

## Project Structure

### Documentation (this feature)

`specs/197-verify-mediated-saves/` contains the specification, checklist,
ledger, this plan, [research](research.md), [data model](data-model.md),
[contract](contracts/mediated.md), [validation guide](quickstart.md) and
the task list generated next.

### Source Code (repository root)

All implementation paths below are relative to `cowork/architecture-workbench/`.

- `tools/workbench.py`: independent parser branch, capability refusal,
  exact byte comparison, validated expected inventory and reconciliation.
  Reuse `validate_tree`, `_ready`, `commit_groups`, `_digest`, existing
  review, summary and publication checks. Do not replace direct commit
  callbacks or implement a second general-purpose sync engine.
- `tests/test_mediated.py`: controlled connector observations, temporary
  test records using `tests/support.py`, local positive and negative cases.
- `skills/arch-orchestrator/SKILL.md`, `skills/arch-orchestrator/commit-modes.md`:
  route explicit requests before the default fallback; preserve explicit
  draft and output-only restrictions. Use a status-first response.
- `docs/operating-guide.md`, `README.md`: scope, evidence limits and
  operator actions. No new schema for existing records or packaging change.

### Delivery and acceptance

1. Fail closed at an untrusted or incomplete capability boundary (US1).
2. Prepare and check ordered candidate files, distinguishing matching bytes
   from a proven save; verify review and confirmation conditions (US2).
3. Reconcile resumed observations against the original request, reject
   collisions, then document and exercise both paths (US3).

An unresolved live prerequisite is a reported limitation, not a passing
live acceptance test. The release cannot claim verified cloud persistence
from local rehearsals. No production rollout is part of this feature.
