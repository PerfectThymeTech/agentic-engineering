# Implementation Plan: Keep SDD pull request metadata current

**Branch**: `marvinbuss-pr-summaries-and-squash-titles` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Issue #155, including the squash input contract of #142.

## Summary

Extend the existing status renderer and its PR command rather than introduce
a second writer. Generate the four-line summary from `gates.py status
--format json`, the current base-to-head change set and the continuation
and thread signals already available. Link checks filtered to the exact head;
do not copy conclusions. Collapse the existing detailed gate table under
the evidence and open questions. Keep assessment rendering separate.

Use the same generator for creation and refresh. A new feature body retains
the author's intent and checklist, has the existing status markers and
explicit ownership of its final issue reference. Generate a scoped title
at creation and preserve authored titles; older marked PRs get only a preview
inside the block. Re-read live PR metadata just before a necessary update
and skip detected conflicts. See [contract](contracts/pr-metadata.md).

## Technical Context

**Language/Version**: Python 3 standard library, Markdown and ordinary Actions YAML.

**Primary Dependencies**: Existing Git, `gh`, ledger CLI, `auto_continue`,
SDD gates workflow and pinned Spec Kit sync. No new package or service.

**Storage**: Existing tracked artifacts and the PR itself; no ledger migration.

**Testing**: Python `unittest` with temporary feature directories and fake GitHub
responses. CI runs `python3 -m unittest discover -s tooling/tests -v`,
`python3 tooling/ci/check_action_pins.py`, ShellCheck on Bash files and
`gh aw compile --validate --no-check-update` for agentic locks. No Python
formatter is required; check the patch with `git diff --check`.

**Target Platform**: GitHub-hosted Linux, cloud agent and workstation checkouts.

**Project Type**: Shared framework CLI and existing workflow.

**Performance Goals**: One bounded check lookup and at most one metadata
write per refresh, zero writes for an identical proposal. No polling.

**Constraints**: Only existing same-repository, non-queue refreshes; add
`checks: read` to read checks, no new write access. Maintain the old command
line and non-blocking workflow step. No review logic or merge changes.

**Scale/Scope**: One feature per PR. Bound evidence links and explicitly note
truncation or unavailability. Never produce a partial write to fit a size limit.

## Constitution Check

Before research and after design: I and IV, one issue-linked dedicated
framework change, not an unrelated product change; II, three recorded
answers, no implementation before analysis and approval; III, regression
tests before or with each change; V, no self-review or merge; VI, least
privilege, validate untrusted text and links and test hostile inputs; VII,
one renderer and no new persistence. No exception needed. Independent review
and CI remain requirements for merging, not outcomes of this design.

## Project Structure

### Documentation (this feature)

`specs/155-refresh-pr-metadata/` contains [research](research.md),
[data model](data-model.md), [contract](contracts/pr-metadata.md),
[quickstart](quickstart.md), the spec and gate records. Tasks follow planning.

### Source Code (repository root)

- `tooling/ci/status_block.py`: composition, creation preview, evidence reads
  and guarded writes. Reuse `sdd_gates.py` issue parsing, the ledger CLI and
  existing continuation logic.
- `.github/workflows/sdd-gates.yml`: supply review counts to the refresh step
  and read access to checks. Keep workflow token and skip conditions.
- `tooling/speckit/extensions/agentic/commands/speckit.agentic.pr.md`:
  creation, safe refresh and no-write fallback. Use Spec Kit sync for the
  matching generated command and skills only.
- `tooling/tests/test_pr_state.py`: exercise renderer and mocked I/O.
  `.github/copilot-instructions.md`, `docs/process.md` and `CHANGELOG.md`:
  align agent rules, human instructions and Unreleased notes.

**Structure Decision**: Keep author text outside automation. Reject a rewritten
body, heuristic legacy migration, snapshots of check outcomes, a second
workflow and a mandatory title gate; each either risks data loss or staleness
or changes adopter requirements. [Research](research.md) records the trade-offs.
