# Implementation Plan: Ready converged SDD bug drafts automatically

**Branch**: `copilot/fix-sdd-bug-draft-prs` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/260-ready-bug-drafts/spec.md`

## Summary

The triage sweep's readiness step accepts only closing issues labelled
`sdd:feature`. Bug-form issues carry `bug`, so converged cloud bug fixes
are skipped and the sweep returns without a word. The fix adds one shared
request-type rule (`sdd:feature` or `bug`, never with `assess:idea`) that
both `candidate()` and `sweep()` use. A converged draft whose closing issue
fails the rule then gets a new **Manual action required** handoff kind,
`issue`, through the existing trusted publication path (sweep summary, PR
status and tracking notice) instead of silence.

If a maintainer marks the draft ready while the sweep is writing that
notice, the sweep removes only the exact handoff it just wrote and keeps
every other edit (research R7). When it can't confirm that cleanup, it
writes nothing more and tells the maintainer in the sweep summary.

## Technical Context

**Language/Version**: Python 3.12 (standard library only, per the constitution's technology constraints)

**Primary Dependencies**: None new. Existing modules `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py`, `tooling/ci/notify.py` and `tooling/ci/status_block.py`

**Storage**: N/A. The PR body's status block and the existing `sdd:ready-tracked` record hold the notice

**Testing**: `unittest` in `tooling/tests/test_readiness.py` (offline GitHub fixtures `DraftFixture` and `SweepFixture`)

**Lint/Format and CI commands**: No dedicated Python linter or formatter is configured for this change; use `git diff --check` locally. `Harness checks` in `.github/workflows/ci.yml` runs `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py`, plus ShellCheck, PSScriptAnalyzer, actionlint and `gh aw compile --validate --no-check-update`, which this change doesn't touch. `Project checks` is a placeholder

**Target Platform**: GitHub Actions, the `SDD triage sweep` workflow on the default branch

**Project Type**: Repository automation scripts (CI tooling)

**Performance Goals**: No added API reads beyond the issue labels the sweep already reads

**Constraints**: No change to workflow permissions, tokens, trusted events, policy or merge controls (FR-007, SC-004). Publication keeps every existing trust check (default-branch checkout, same repository, status-region ownership). GitHub can't make the body PATCH conditional on the draft state, so a race is reconciled after the write, only for bytes this call owns (R7)

**Scale/Scope**: Two decision sites, one new handoff reason, one guarded cleanup in `status_block.publish_handoff`, about eight regression tests and two documentation passages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
| --- | --- | --- |
| I. Specification before code | Pass | Clarified spec with FR-001 to FR-009 |
| II. Humans own intent and decisions | Pass | Eligibility rule, notice scope and wording came from human answers (P260-c1). Merging stays human |
| III. Test-first | Pass | The first task is a failing regression test that reproduces the silent skip |
| IV. One issue, one feature, one branch, one PR | Pass | Issue #260, `specs/260-ready-bug-drafts/`, PR #262. Restores FR-001 and FR-005 of `specs/182-promote-cloud-drafts` without editing that directory |
| V. Separation of duties | Pass | No self-review; readiness isn't approval |
| VI. Secure by default | Pass | No permission, token or trigger change. The `bug` label needs triage access to change after the form sets it. Idea assessments stay excluded |
| VII. Simplicity and traceability | Pass | One shared predicate, one manual reason and one guarded cleanup; no new state, label or workflow. Rejected alternatives are listed below |

Post-design re-check: still passes. The design adds no dependency, permission or new publication path.

## Project Structure

### Documentation (this feature)

```text
specs/260-ready-bug-drafts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── readiness-eligibility.md
├── checklists/requirements.md
├── questions.md
├── gates.md
└── tasks.md             # /speckit-tasks output
```

### Source Code (repository root)

```text
tooling/ci/
├── readiness.py           # eligible_request(labels): shared request-type rule
├── readiness_github.py    # candidate() and sweep() use the rule; sweep publishes the `issue` handoff
├── notify.py              # MANUAL_REASONS["issue"]
└── status_block.py        # publish_handoff: reconcile an `issue` handoff written as the PR became ready
tooling/tests/
└── test_readiness.py      # regression coverage (FR-008)
docs/
├── setup.md               # Cloud draft readiness: eligible issue types, new notice
└── process.md             # Automatic readiness paragraph and Manual action examples
```

**Structure Decision**: Change only the existing readiness tooling, its
tests and the two maintainer documents. `tooling/ci/` holds gate scripts,
so this PR's own draft gets the existing `scripts` manual handoff; a
maintainer readies it, as for any gate-script change.

## Publication race design

Review threads E5009379866 and E5009459585 describe one race. A draft
becomes ready between `publish_handoff`'s pre-write read and its body
PATCH, so the draft-only `issue` advice lands on a ready pull request.
The fix (T005, research R7) stays inside `publish_handoff`:

1. Writing is unchanged: the pre-write read must match, then the PATCH.
2. If the original kind is `issue` and the post-write read shows a ready
   pull request, check ownership: open, same repository, head and closing
   issue, one status region, one handoff region, and that region equal
   byte for byte to the one this call wrote.
3. Replace only that region with the pre-write body's handoff region (or
   none). Re-read and write only if the revision hasn't moved since the
   post-write read; re-read after the write and require the cleaned body.
4. Never record a tracking notice for the round; print nothing on a
   verified cleanup.
5. On any failed check or error, write nothing more and print one
   summary-only **Manual action required** line asking the maintainer to
   remove the notice if it's still there. If the pull request is a draft
   again, the existing draft fallback applies.

`disputed` and `uncertain` handoffs are never reconciled or suppressed.

## Rejected alternatives

Details and evidence are in [research.md](research.md).

| Alternative | Reason rejected |
| --- | --- |
| Fix only `sweep()` | `candidate()` would still reject bug issues before reservation (R1) |
| Duplicate the label set in `sweep()` and `candidate()` | The two copies could drift (R1, FR-002) |
| Accept `sdd:triage` or other phase labels | Bug issues keep `sdd:triage` when intake doesn't run, so phase labels prove nothing (R2, Q1) |
| Drop the label check | Idea assessments must stay excluded (R2, FR-007) |
| Summary-only notice, like the fork path | FR-004 requires the PR status too (R3) |
| A new non-manual handoff state | Q3 chose **Manual action required** (R3) |
| Publish at the label check | It would bypass the trusted-checkout checks (R4, FR-007) |
| Conditional PATCH with `If-Match` | GitHub applies the PATCH despite answering 412 (R7) |
| Conditional GraphQL `updatePullRequest` | The mutation has no precondition input (R7) |
| Restore the whole pre-write body | It would overwrite concurrent edits (R7) |
| Remove any `issue` handoff on a ready PR | It could remove a notice this call didn't write or a person edited (R7) |
| Leave the body and only warn in the summary | The ready row requires the PR status unchanged when cleanup is verifiable (R7) |
| Only re-read again just before the PATCH | It narrows the window but can't close it (R7) |

## Complexity Tracking

No constitution violations.
