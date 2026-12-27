# Implementation Plan: Save a cycle whose answers end the sparse context

**Branch**: `marvinbuss-fix-sparse-handoff` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #381](https://github.com/PerfectThymeTech/agentic-engineering/issues/381)

## Restored requirement

[FR-003 of issue 233](../233-cowork-research-shared-saves/spec.md#FR-003): a
cycle that began with minimal design information can be committed after the
ordinary checks.

## Constitution Check (before design)

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) names the requirement and the failing example |
| II. Humans own decisions | Pass: implementation waits for approval; no approval rule changes |
| III. Test-first | Pass: T001 records the failing test before the fix |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: no access or trust check changes; synthetic test data |
| VII. Simplicity | Pass: one existing command is allowed again; no new command, option or field |

## Bounded change

Code changes are only in `cowork/architecture-workbench/tools/workbench.py`.

1. **Allow a refresh.** `assess --handoff` works again while this cycle has
   created no decision point. If the evidence still fits the stored handoff,
   it changes nothing. Otherwise it updates mode, sparse flag and time, and
   ends the early-brief state when the context is no longer sparse. After the
   first new decision point it is refused.
2. **One test for "outdated".** A handoff is outdated when its sparse flag
   differs from the evidence, or when the evidence now supports a first design
   and the stored mode doesn't. A stored mode may otherwise stay behind a
   richer context.
3. **One message that works.** Every place that needs the refresh says: "the
   recorded mode and sparse flag no longer match the evidence: run
   `assess --root <work> --handoff`, then continue". With new decision points
   it instead says to restore current evidence or discard the cycle. This
   covers the last review, preflight, handoff and commit, which share one
   check. An outdated discovery snapshot of an early brief uses it too.
4. **Check before the first decision point.** Adding it with an outdated
   handoff is refused. Otherwise the cycle could never be saved, because the
   handoff is fixed from then on.
5. **Keep a recorded question stop valid.** If the first-call limit ended the
   questions, that limit still counts after the refresh.
6. **Resume.** `resume` names the refresh as the next step, unless a card,
   round or round decision is pending.
7. **Guidance.** `arch-orchestrator/SKILL.md`, `modes.md`, `commit-modes.md`,
   `docs/operating-guide.md`, `docs/implementation-design.md` and
   `CHANGELOG.md` describe this order: handoff after discovery, clarification,
   handoff again if the context changed, then options or review.

`_compatible_build` stays unchanged, so a cycle that is already stuck in an
earlier build is still refused.

### Opposite direction

| Cycle | Evidence withdrawn, context becomes sparse |
| --- | --- |
| No new decision point | The refresh stores the sparse discovery state; the cycle can be saved |
| New decision point | Refused until current evidence is restored or the cycle is discarded |

**Known limit**: a cycle that already asked more than eight questions while it
was not sparse still fails the existing question limit if it becomes sparse
later. Restoring the evidence resolves it. This is today's behavior.

## Alternatives rejected

- **Refresh silently when the clarification ends**: the stored mode decides
  whether a first design is allowed, so it would change without a visible
  step, and evidence can also change outside the clarification.
- **Accept any richer context in the final check**: the record would keep a
  false mode, and a first design could rest on a sparse handoff.
- **Record the handoff only after the clarification**: the question limit and
  the early brief depend on the handoff before it.

Rationale: The refresh reuses the command that the failing message already
names, keeps the stored state true and leaves every protection in one place.

Checks: The named test fails before the fix with the reported message and
passes after it. Then the full Workbench suite, `lint-artifacts.py --skills`,
`validate-schemas.py --self-check` and
`package-skills.py --layout both --check-only` run locally, because CI has no
Workbench runner. No package is built or installed.

Evidence: {"track":"lightweight","reason":"Internal repair of one documented requirement","required":["spec","ledger","scope","expected outcome","requirement link","plan","rationale","checks","tasks","reproducer and linked fix","failed reproduction","passing regression","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
