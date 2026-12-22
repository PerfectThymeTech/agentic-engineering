# Implementation Plan: Preserve discovery answers and guide safe saves

**Branch**: `marvinbuss-274-cowork-design-gaps` | **Date**: 2026-12-22 | **Spec**: [#274](spec.md)

**Input**: `specs/274-preserve-discovery-answers/spec.md` on
`feature/cowork-architecture-workbench` at `eb92edf5`.

## Summary

Close the gaps the pilot exposed inside the existing cycle. Cowork stays the
user-facing experience and the Python helper stays the validator. Answers
reach the brief with their attribution, public sources show a title and
address before approval, a synced folder needs one Yes/No confirmation,
and a read-only session can hand over its approved work once. The save
engine, its recovery and the synced desktop fallback do not change.

## Technical Context

- **Language/Version**: Existing Python 3 standard library, Markdown Agent
  Skills and bundled JSON schemas. No new dependency, service or account.
- **Storage**: Existing registers, cycle record and private working copy.
  One new private file type, the [transfer set](data-model.md#transfer-set).
- **Testing**: `unittest`, golden runs, `validate-schemas.py --self-check`,
  `lint-artifacts.py --skills` and both `package-skills.py` layouts.
  [Quickstart](quickstart.md) names the commands. Repository CI runs
  `python3 -m unittest discover -s tooling/tests -v` but no Workbench tests,
  so local results go in the ledger.
- **Target platform**: Cowork for conversation; Windows and Linux for the helper.
- **Constraints**: 20,000 characters per skill entry and 20 companion files.
  `arch-orchestrator/SKILL.md` is near its limit, so detail goes in
  companion files. Offline disposable fixtures only.
- **Scale**: One project per cycle and one pending question.

## Constitution Check

Checked before research and again after design. No exception requested.

| Principle | Result |
| --- | --- |
| I. Specification Before Code | The spec and clarify gate are complete; no product code has changed. |
| II. Humans Own Intent and Decisions | Clarify answers came from the maintainer. Delegated and scripted responses can no longer count as a person's answer. Analysis and named approval still precede implementation. |
| III. Test-First, Verifiable Acceptance | Every implementation task starts with a failing regression. |
| IV. One Issue, One Feature, One Branch, One Pull Request | Only issue 274, its directory and its branch. No pull request until requested. |
| V. Separation of Duties | A separate reviewer and maintainer own review and merge. |
| VI. Secure by Default | Answers, pages and transfer files are untrusted data. Hostile input is tested; no service, credential or permission is added. |
| VII. Simplicity and Traceability | Standard library and existing functions only. Rejected options are in [research](research.md); requirements map to tasks. |

## Project Structure

### Documentation (this feature)

`specs/274-preserve-discovery-answers/` holds the spec, this plan,
[research](research.md), [data model](data-model.md),
[contract](contracts/workbench.md), [quickstart](quickstart.md), checklist,
ledger and task list.

### Source Code (repository root)

Under `cowork/architecture-workbench/`:

- `tools/workbench.py`: all validation changes.
- `schemas/question.schema.json`, `cycle.schema.json` and a new
  `transfer.schema.json`.
- `skills/arch-orchestrator/commit-modes.md`, `checkpoints.md`,
  `routing-table.md` and a short pointer in `SKILL.md`; `skills/arch-clarify/`,
  `skills/arch-research/`, `skills/arch-context/`,
  `skills/arch-onboarding/readiness-checklist.md` and
  `skills/_shared/interaction-standard.md`.
- `tests/test_discovery_answers.py` (new) plus directly affected assertions
  and helpers in the existing tests.
- `docs/operating-guide.md`, `docs/implementation-design.md`,
  `docs/platform-verification.md`, `README.md` and
  `CHANGELOG.md`.

**Structure Decision**: Extend the current helper and skills in place.

## Decisions

1. **Response type (FR-003, FR-004)**. `--response-source` accepts `human`,
   `delegated` or `scripted` and is required on the command line for every
   answer that carries content (choices 2, 3, 4 and 6). A delegated or
   scripted response is stored as an answer event only. The question becomes
   `unknown-verify`, so existing code keeps it open everywhere. It raises no
   depth, creates no evidence or assumption, closes no question and unblocks
   nothing. A person confirms it with the existing `--from-request` answer.
   Approval cards refuse both types. CP6 accepts `scripted` on test records
   only, as a proposal (decision 9).
2. **Brief (FR-001, FR-002, FR-005)**. `_handoff_documents` adds one answers
   section between known facts and open information, built from recorded
   answers. Proposals follow under their own label. The existing generated
   block and staleness check already protect authored text and detect drift.
3. **Sources (FR-006 to FR-008)**. One function turns the public sources
   behind a card into a title and address, reusing `_public_reference`. The
   card carries the same text in its message and as `sourceText`, and the
   digest covers both. Unsafe or untitled sources are listed as withheld,
   and `approve --checkpoint CP1` refuses to include them.
4. **Destination (FR-009, FR-010)**. A test record compares its own recorded
   location. Refusals name the expected and actual identity.
5. **Start check (FR-011, FR-012)**. Extend the existing one-hour
   `--mapping-evidence` file with `singleWriter`. Writes to real records need
   it. A test record in a synced folder needs the part of that evidence that
   applies to it. The existing calls before a lock or cycle change enforce it.
   It names the current cycle, so a completed save ends it.
6. **Transfer (FR-013 to FR-016)**. `transfer pack`, `show` and `apply` move
   one integrity-checked file into a private working copy opened by the normal
   `cycle start`. One named confirmation is bound to the summary's digest.
   `apply` reuses the rules that already guard sources, evidence and answers.
7. **Save choices (FR-017 to FR-020)**. One [table of access
   types](data-model.md#save-choice) in `commit-modes.md`, checked by tests.
   Folder and connector access are judged separately: an empty task folder
   does not rule out the connector, and created files do not make a save.
   Our one summary confirmation never replaces the platform's own approval
   prompts. A repeated download in the same conversation is not fresh proof. No publication code changes. `mediated check` still reports a
   direct save as unsupported.
8. **Version**. Keep the unreleased 2.0.0 candidate. The build ID changes,
   and the existing check refuses a pending cycle from another build (FR-021).
9. **Scripted CP6 response (FR-001, FR-004)**. Maintainer revision for review
   finding E5020900844. A scripted CP6 response on a test record is stored
   as an answer event only, with the card's existing digests. The card
   becomes `unknown-verify` and keeps the proposal. It is not `answered`,
   gets no `answer` and stays a pending gate. The finding keeps its
   disposition, and no approval, risk, deferral or unblocking is recorded.
   A person answers the **same card** without `question reopen`:
   `question ask` shows it again with the same ID and card digest while its
   finding and review are current, then `question answer
   --response-source human` records the answer. Only that human event can
   authorize `finding dispose`. A second scripted response on the card is
   refused. A person's Skip replaces the proposal and follows the normal
   skipped-gate rules. After a new review, the next CP6 card for the finding
   supersedes this one through the existing rule. A scripted choice 2 still
   routes a fix with `--disposition open` and appears in `scriptedRoutes`
   until a person answers the card, including while the card is shown again.
   Like other approval responses (FR-001), it stays out of the brief's
   answers and proposals and out of the `question summary` `proposals` list.
   It stays visible on the card, in `pendingGates` and, for a choice 2, in
   the review's `scriptedRoutes`. Other cards, response types and routes are
   unchanged. The maintainer confirmed the same card shown again (Q1: A) and
   this placement (Q2: A) in analyze round 3 on 2026-12-22.

## Rejected alternatives

[Research](research.md) has the full reasoning.

| Alternative | Why not |
| --- | --- |
| Store a delegated answer as answered, with a flag | It would still unblock decisions wherever `answered()` is used. |
| Assume `human` when the type is missing on the command line | It would quietly repeat today's problem. |
| A second start question or a stored start flag | Two answers to one question, or a write before the check. |
| A six-choice card for the start question | The maintainer chose Yes and No only. |
| Addresses inside the choices | Choices have fixed meaning, and one can cover several sources. |
| Reuse `cycle import` for transfer | It needs a full draft and gives no attribution per item. |
| Transfer by writing to the shared folder | It would bypass the private copy and the reviewed save. |
| Use the connector for a cycle save | It has no proven atomic replacement, exclusive lock or save of several files as one. |
| A new service or connector | Out of scope, and not needed. |
| Mark a scripted CP6 card `answered` (the first design) | A person can no longer answer it, and it reads like a completed checkpoint. |
| Make a person run `question reopen` after a scripted CP6 response | The maintainer chose the same card, with no reopen. |
| Keep a scripted CP6 card `asked` | It blocks every other card, and a review after the routed fix leaves a pending card that can't be shown or replaced. |

## Boundaries

- No live session, real record, installation, publication or merge.
- No claim that Cowork can write directly, that an upload completes a save or
  that a local check proves a cloud copy.
- The confirmation is a person's statement. Changed-file checks, ownership
  and recovery remain the technical protection.
