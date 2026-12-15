# Implementation Plan: Review evidence and decisions

**Branch**: `marvinbuss-review-evidence-and-decisions` | **Date**: 2026-12-15 | **Spec**: [#154](spec.md)

**Input**: [Clarified feature specification](spec.md#clarifications)

## Summary

Use the existing triage round to capture named checks for the starting
revision, then distinguish the pushed result in the round report. Use the
serialized, default-branch sweep as the sole writer of the mobile decision
index. A human comment is the decision; neither a rendered ID nor a bot
message grants authority. Validate it from live data before dispatch and
again in the existing workflow before acting and publishing.

## Technical Context

**Language/Version**: Python 3 standard library and the existing Bash and
GitHub Script workflow steps; no service or new runtime.

**Primary Dependencies**: GitHub CLI, Actions, gh-aw v1.4.8 (the version in
CI), existing pinned actions and safe outputs. Use the existing `gh` helpers.

**Storage**: GitHub threads and PR comments, plus the current attempt's
short-lived thread snapshot. No new credentials, database or external service.

**Testing**: `unittest` with fixture responses and extracted workflow steps.
CI runs `python3 -m unittest discover -s tooling/tests -v`,
`python3 tooling/ci/check_action_pins.py`, ShellCheck on harness scripts,
PSScriptAnalyzer on tooling, actionlint on ordinary workflows, and
`gh aw compile --validate --no-check-update`. See [quickstart](quickstart.md)
for targeted commands. No new formatter or package dependency.

**Target Platform**: Existing GitHub-hosted Ubuntu jobs and GitHub Mobile.

**Project Type**: Shared template review automation, not an application.

**Performance Goals**: Reuse fetched pages and permission lookups per run.
No polling for a future green result; avoid no-op writes and dispatches.

**Constraints**: No new token scope, network host, agent tool, workflow job,
runner launch for handoff, automatic delegation or PR body edits. No execution
of branch code with workflow credentials. Keep restoration and push dependency.

**Scale/Scope**: Paginated threads, replies and PR comments on same-repository
ready PRs. Reject selections exceeding the 30-reply safe-output cap. If the
index cannot fit or be read completely, disable grouped decisions visibly
and direct people to inline replies rather than authorizing a partial view.

## Constitution Check

Before research and after design: I and IV, one dedicated shared-harness
issue and owned specification; II, five live choices, implementation still
gated on explicit approval; III, tests before or with each increment; V,
separate review and human merge unchanged; VI, trusted default-branch
logic, no wider permissions, hostile-input tests; VII, reuse current jobs
and comments. No exception required.

## Project Structure

### Documentation (this feature)

`specs/154-review-evidence-decisions/` owns the [research](research.md),
[data model](data-model.md), [interaction contract](contracts/triage.md),
[quickstart](quickstart.md), spec, checklist, questions, plan, tasks and ledger.

### Source Code (repository root)

- `.github/workflows/sdd-review-triage.md` and generated
  `.github/workflows/sdd-review-triage.lock.yml`: capture starting head,
  read repository CI and gate jobs under existing Actions access, deliver
  evidence to the agent and append it to the matching attempt's summary.
  Keep missing results explicit. Pass only a numeric grouped response ID as
  a dispatch hint. Pre-check and lock route the hint to the strong tier;
  it cannot supply a decision. With the existing read-only agent token,
  load trusted decision code from the repository default branch outside
  the PR checkout in isolated mode. Re-read PR state and validate against
  the snapshot before the agent and again after it. Gate grouped publication
  on successful validation and the existing attempt and detection guards.
- `tooling/ci/triage_sweep.py` and `tooling/ci/triage_decisions.py`: reuse
  paginated thread, lock, role, blocklist, timeline and dedupe rules. Read
  original PR comments, compute the canonical snapshot, render/update only
  the bot-owned index, validate a complete selection, dispatch with source
  ID and actual actor. Keep grouped decisions separate from inline comments.
  Share validation with the agent step. For historical completion, verify
  the trusted triage acknowledgment against the actual human source and
  target; an escalation or handoff never counts as a verified resolution.
  Gates keep using the sweep's counts. No change to PR status rendering.
- `.github/agents/review-triager.agent.md` and workflow instructions:
  separate local and remote proof; name the landed fix, check and limits;
  link the actual decision on every selected thread. Reuse the escalation
  prefix for a blocked handoff, with original branch, decision, revision
  and inline recheck. Do not repeat it or spend another round on a push.
- `tooling/tests/test_gates.py` and `tooling/tests/test_triage_decisions.py`:
  exercise actual workflow steps, sweep, validation and lifecycle with
  mocked GitHub data. Update `docs/process.md` and `CHANGELOG.md` (Unreleased).

**Structure Decision**: Keep one writer for the index in the existing
concurrency group; the existing issue-comment and activity triggers suffice.
Keep round reports immutable apart from the existing finish annotation.
Do not duplicate a human comment into synthetic inline instructions: it
would obscure authorship and permit a stale text copy. Do not trust short
SHAs, check names alone or the green state of a previous head. Do not
provision another environment or loosen the sandbox. See [research](research.md)
for rejected alternatives and evidence.
