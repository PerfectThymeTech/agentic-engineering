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
notice, the sweep doesn't write again. It records no tracking notice and
reports the race in the sweep summary, so the maintainer can remove the
stale notice (research R7, Q8: B). When it can't confirm the pull request
state after the write, it prints neutral guidance instead.

## Technical Context

**Language/Version**: Python 3.12 (standard library only, per the constitution's technology constraints)

**Primary Dependencies**: None new. Existing modules `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py`, `tooling/ci/notify.py` and `tooling/ci/status_block.py`

**Storage**: N/A. The PR body's status block and the existing `sdd:ready-tracked` record hold the notice

**Testing**: `unittest` in `tooling/tests/test_readiness.py` (offline GitHub fixtures `DraftFixture` and `SweepFixture`)

**Lint/Format and CI commands**: No dedicated Python linter or formatter is configured for this change; use `git diff --check` locally. `Harness checks` in `.github/workflows/ci.yml` runs `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py`, plus ShellCheck, PSScriptAnalyzer, actionlint and `gh aw compile --validate --no-check-update`, which this change doesn't touch. `Project checks` is a placeholder

**Target Platform**: GitHub Actions, the `SDD triage sweep` workflow on the default branch

**Project Type**: Repository automation scripts (CI tooling)

**Performance Goals**: No added API reads for eligible or ready pull requests, and no extra read in `publish_handoff` (the race report reuses its existing post-write read). An ineligible draft now gets the existing hold, repository, branch-tip and tracking-record reads before publication, because its notice must pass the same trust checks (R4, FR-007)

**Constraints**: No change to workflow permissions, tokens, trusted events, policy or merge controls (FR-007, SC-004). Publication keeps every existing trust check (default-branch checkout, same repository, status-region ownership). GitHub can't make the body PATCH conditional on the draft state. Each publication sends at most one body PATCH, and a race is reported, never cleaned up by a second write (R7, Q8: B)

**Scale/Scope**: Two decision sites, one new handoff reason, one write-free race report in `status_block.publish_handoff`, about ten regression tests and two documentation passages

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
| VII. Simplicity and traceability | Pass | One shared predicate, one manual reason and one write-free race report; no new state, label or workflow. Rejected alternatives are listed below |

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
└── status_block.py        # publish_handoff: report an `issue` handoff written as the PR became ready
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
GitHub offers no conditional write, and the maintainer chose no automatic
cleanup write (P260-a4, Q8: B). The fix (T005, research R7) stays inside
`publish_handoff` and only changes what is reported:

1. Writing is unchanged: the pre-write read must match, then at most one
   body PATCH, sent only when the body changes. An unchanged body sends
   none and keeps today's path. If the pull request is already ready at
   the pre-write read, nothing is written or printed (unchanged).
2. Once the `issue` PATCH has been attempted, including a PATCH call that
   raises, the call never writes the body again, never restores an
   earlier body or handoff and never records a tracking notice unless the
   post-write read confirms a draft exactly as today.
3. If the PATCH raised (applied or not), or the post-write read fails or
   returns unusable data (no boolean `draft`, a state other than open, a
   `body` that isn't a string, or no value for any other field the
   pre-write `revision()` snapshot compares apart from `updated_at`; a
   missing value never counts as a changed revision on either path below),
   the state is unknown (Q9: A): print only the neutral line from the
   contract. The `draft`, `body` and `updated_at` exclusion in step 4
   applies only to the ready-state comparison.
4. If the post-write read shows a ready pull request, print the race line
   only when both hold (Q10: A, Q11: A):
   - the live revision equals the pre-write `revision()` snapshot except
     `draft`, `body` and `updated_at` (number, state, labels, title, head
     repository and SHA, base SHA and ref unchanged), and
   - one shared region helper, also used by `with_handoff`, returns the
     exact handoff slice, separators included, and the live slice equals
     byte for byte the slice in the body this call wrote (this covers the
     `hold` and `return` renderings and CRLF bodies).

   Otherwise print the neutral line.
5. If the post-write read shows a draft, the existing draft path applies
   unchanged (Q12: A): a confirmed draft records the tracking notice. A
   changed revision, or a changed round even when the revision matches
   (a return to draft), raises and prints the text rendered at the
   pre-write read (the `issue` notice or its `hold` or `return`
   rendering); only a same-round hold change prints the re-rendered
   text. In none of these cases is a tracking notice recorded for the old
   round.

`disputed` and `uncertain` handoffs keep their behavior. Restoring or
removing a handoff (Q13) and counting a cleanup write (Q14) only applied
to a cleanup, so they don't apply here. Acceptance stays in the tasks
(Q14: A): T005 counts body PATCHes and requires at most one per
publication and no new tracking write on untracked and tracked pull
requests.

**Residual stale guidance.** After the race line, the `issue` notice stays
in the ready pull request's status until a maintainer removes it or a
later SDD gates status refresh rebuilds the block. That refresh never
copies the handoff from the body: it rebuilds it from the tracking record
(`status_block.tracked_notice`) only on `sdd:ready-tracked` pull requests,
and otherwise shows none. This call adds no notice there, and a stored
draft-only notice (including an earlier round's) isn't reconstructed for
a ready pull request (`notify.saved_handoff` renders the ready state, which
can't match), so the refresh normally drops the stale notice. Nothing
guarantees such a refresh runs soon: the sweep writes with `GITHUB_TOKEN`,
which starts no workflow, a `ready_for_review` refresh can run before the
PATCH lands, and the refresh skips ambiguous or moving pull requests. A
later sweep that still reads a ready pull request with an ineligible
issue stays silent; other later outcomes follow their existing rules. The
summary line is the only report, so the maintainer may see the stale
notice first.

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
| Reconcile the exact written handoff with a second, guarded PATCH | Without a conditional write it can still overwrite an edit made between its read and its write; the maintainer chose no automatic cleanup write (R7, Q8: B) |
| Record a tracking notice or print the draft `issue` text after an unconfirmed write | Neither the draft nor the race advice is known to be accurate (R7, Q9: A) |
| Only re-read again just before the PATCH | It narrows the window but can't close it (R7) |

## Complexity Tracking

No constitution violations.
