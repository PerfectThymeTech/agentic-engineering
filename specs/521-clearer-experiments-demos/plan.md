# Implementation Plan: Experiments and demos with fewer and clearer questions

**Branch**: `marvinbuss-cowork-clearer-questions` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #521](https://github.com/PerfectThymeTech/agentic-engineering/issues/521)

Paths below are relative to `cowork/architecture-workbench/`.

## Summary

The start of a cycle can switch experiments and demos on. The cycle carries that to the
project, also through an upload. Everything else is text: what stands above a card, what is said after an
experiment, and commands that can be run as they stand.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: One optional field in `cycle.json`

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: All skill texts together must not get longer. Base is #523, and #516 has to
be merged first, because both change `arch-orchestrator` and `arch-clarify`. #519 changes the
pages; this change stays out of them.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers each point of the issue |
| II. Humans own decisions | Pass: a person approves this design. In the product, the approvals of plan, storyboard and media stay |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #521 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: both stay off until a person switches them on; customer data can't be switched on this way |
| VII. Simplicity | Pass: one option and one field |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface, data","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","current scope"]}

Rationale: The setting lives in the project, and Cowork usually can't write the project. A command that changes it directly would need its own step on the PC. The cycle already reaches the project with one confirmation, so it takes the setting along.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most two at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. The new texts are followed once with the real helper in a temporary folder. Another session does the live test.

Flow: The person asks for an experiment and a video. If one of them is off, one question asks whether to switch it on. The cycle starts. After the card for whether, the next one is the approval of the plan, with the plan above it. Then come three lines with the result, and later the approval of the storyboard.

Layout: A table with four rows above the approval of a plan, one row per scene above the approval of a storyboard, three lines after an experiment ([contracts/cli.md](contracts/cli.md)).

Reading order: First what the person reads, then the card that needs it.

Accessible use: Tables and labelled lines only. No color or icon carries meaning.

### 1. Switch on (FR-001 to FR-003)

- `cycle start --enable spike|demo`, repeatable. `start_cycle` stages the working copy as
  today, sets `capabilities.<name>.enabled` there and stores `enabled` in the cycle, only for
  what is off. The base stays untouched, so its digests still match.
- `_enabled_by_cycle(base, entry)` returns the permissions that the working copy must have: those of the
  base plus the entries of the cycle. `_preflight` compares with it instead of with the base.
  Every other difference is refused as today.
- `_overlay` (import, stage, check of a draft) applies the entries to the new working copy before
  `_preflight`, like `_take_over_meeting`.
- The marker of the working copy keeps the list from the start. `_preflight` refuses a cycle whose
  list differs from it, so nothing can be switched on later by an edit. A draft written by hand has
  no marker until its import, which stores the list there.
- `--enable` with `--resume` is refused with the way out. With `--draft-only`, the result
  has the entries for a draft written by hand.
- `short_summary` and the summary of the cycle get one line, "Switched on for this project:
  demos", only if the cycle has an entry.
- The reasons of both gates name the option instead of the manifest key.

### 2. One choice for prototype and video (FR-006, FR-010)

- `VARIANTS["demo"]`: new labels for choices 3 and 4, same codes. `CONSEQUENCES` says that the
  person approves the storyboard and tries the prototype before the video.

### 3. The texts (FR-004, FR-006 to FR-009)

| File | Change |
| --- | --- |
| `arch-spike`, `arch-demo` | The table above the card, the three lines, the types and choices |
| `arch-orchestrator/SKILL.md` | Step 2: ask once and start with `--enable`. Steps 5 and 8 leave the question to the two skills, so the text gets shorter |
| `arch-clarify/SKILL.md` | The two labels |
| `interaction-standard.md` | The Yes or No question joins the two that exist |
| `arch-context`, `arch-adr`, `checkpoints.md` and seven short mentions | `--root <work>`, or no `workbench.py` in front of a mention |
| `docs/operating-guide.md`, `docs/implementation-design.md`, `CHANGELOG.md` | The same in the guide, the design and the log |

### 4. Every command runs (FR-009)

A test reads every command in the skills. Written with `workbench.py`, it goes through the
helper's own parser with example values, so a missing or unknown argument fails. A short
mention is compared by name and options, which extends the check from #516 to all commands.

## Compatibility and rollback

- `enabled` is optional, and the codes stay. Old questions keep their words, because only the
  codes are checked.
- A draft from an earlier package can't be mixed with this one; that rule exists.
- Reverting restores the earlier words. A project that was switched on stays on, as if the owner
  had edited it.
