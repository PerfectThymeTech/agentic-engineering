# Implementation Plan: Experiments and demos with fewer and clearer questions

**Branch**: `marvinbuss-cowork-clearer-questions` | **Date**: 2026-12-30, continued on 2026-12-31 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #521](https://github.com/PerfectThymeTech/agentic-engineering/issues/521)

Paths below are relative to `cowork/architecture-workbench/`.

## Summary

The start of a cycle can switch experiments and demos on. The cycle carries that to the
project, also through an upload. Everything else is text: what stands above a card, what is said after an
experiment, and commands that can be run as they stand.

The second part (design item 5) takes a clear request as the answer to "whether". Design items 1 to 4
are merged with #527 and don't change, except for the wording of the question in step 2 of the
orchestrator.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: One optional field in `cycle.json`

**Testing**: `unittest`. `Project checks` in CI runs all Workbench tests; the few Windows tests only if `tests/README.md` asks for them.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: All skill texts together must not get longer. Base is #523, and #516 has to
be merged first, because both change `arch-orchestrator` and `arch-clarify`. #519 changes the
pages; this change stays out of them.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers each point of the issue |
| II. Humans own decisions | Pass: a person approves this design. In the product, the approvals of plan, storyboard and media stay, and only a person's own words in the conversation count as a request |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #521 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: both stay off until a person asks for them; customer data can't be switched on this way |
| VII. Simplicity | Pass: one option and one field |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface, data","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","current scope"]}

Rationale: The setting lives in the project, and Cowork usually can't write the project. A command that changes it directly would need its own step on the PC. The cycle already reaches the project with one confirmation, so it takes the setting along.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most two at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. The new texts are followed once with the real helper in a temporary folder. Another session does the live test.

Flow: The person asks for an experiment and a video. If one of them is off, the cycle starts with it switched on, and one sentence says so. The first card is the approval of the plan, with the plan above it. Then come three lines with the result, and later the approval of the storyboard.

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

### 5. A clear request is the answer (FR-004, FR-005)

- `apply_answer`: for a question with the variant `spike` or `demo` that isn't a rule or risk (CP3), isn't
  open as a card and wasn't transferred, `from_request` is allowed with choice 2, 3 or 4 and the person's
  words. Everything else is refused with the message of today. The words go into `quote` of the event.
- `_opted_in` takes this reason besides the card, but only if the answer has an event with the words, a
  person (or the test agent) as its source and no mark of a transfer from another chat. An import copies registers without `apply_answer`, so the gates check it again.
  Everything else that they check stays, so CP4, CP7a and CP7b don't change.
- `question_budget` counts these answers as answered from a request, not as a shown card.
- One optional field in `question.schema.json`.
- The words come from the conversation. The helper can't see that, so the skills say it, and `--evidence`
  stays refused for these questions.

| File | Change |
| --- | --- |
| `arch-spike`, `arch-demo` | A clear request is the answer, with the command. The demo asks for the video after the prototype if the request didn't name one |
| `arch-orchestrator/SKILL.md` | The rule for optional work; step 2 starts with `--enable` after a clear request and asks only if the wish is unclear |
| `checkpoints.md`, `question-contract.md` | The sentences that reserve this for the owner, and the ban on `--from-request` for gates |
| `interaction-standard.md` | The Yes or No question about switching on is only for an unclear wish |
| `docs/implementation-design.md`, `docs/design-gaps.md` | The owner's decision with its date in sections 9.4, 13.6, 17.1, 19.1 and 27.2, the change log entry R9, the contract list, principle P8 and gap R10 |
| `docs/operating-guide.md`, `CHANGELOG.md` | The same in the guide and the log |

- A Yes to the question about switching on isn't a request. Steps 5 and 8 of the orchestrator then still run the
  skill, which shows its card for whether.
- The commands in the skills say that the words are quoted for the shell, so that quotation marks and signs stay as
  they were written.

## Compatibility and rollback

- `enabled` is optional, and the codes stay. Old questions keep their words, because only the
  codes are checked.
- A draft from an earlier package can't be mixed with this one; that rule exists.
- `quote` is optional. Saved projects have no such answer and stay valid.
- To take item 5 back, restore the texts and let `apply_answer` refuse requests again, but keep `quote` and
  `_clearly_requested`: projects with a stored request then stay valid as they are. A complete revert would make their
  experiments and demos fail `lint`.
- Reverting items 1 to 4 restores the earlier words. A project that was switched on stays on, as if the owner
  had edited it.
