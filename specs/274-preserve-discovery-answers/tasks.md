# Tasks: Preserve discovery answers and guide safe saves

**Input**: [Plan](plan.md), [specification](spec.md), [research](research.md),
[data model](data-model.md), [contract](contracts/workbench.md) and
[quickstart](quickstart.md). Paths below are under
`cowork/architecture-workbench/` unless marked repository root. Run commands
from the repository root.

Write each task's failing regression first in `tests/test_discovery_answers.py`
and commit it with the fix and any directly affected existing assertions.
Every task runs the **focused check** and the **full check** from the
[quickstart](quickstart.md); both must pass:

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_discovery_answers.py -v`
- Full: `python -m unittest discover -s cowork/architecture-workbench/tests`

Tasks that change skills also run
`python cowork/architecture-workbench/tools/lint-artifacts.py --skills`, and
tasks that change schemas run
`python cowork/architecture-workbench/tools/validate-schemas.py --self-check`.
Both must report no problem. Record observed results in ledger history. The
Project checks job has no Workbench runner.

## Phase 1: Setup

The helper, packaging and test harness exist. No setup change is needed.

## Phase 2: Foundation

No separate infrastructure change is needed. Response types (T001) and source
references (T004) are delivered in their own stories and reused by User Story 4.

## Phase 3: User Story 1 - Find my answers in the brief (P1, MVP)

**Independent test**: Answer two synthetic rounds with mixed outcomes and
response types, prepare the brief and compare it with the recorded answers.

- [X] T001 [US1] Test and implement response types in `tools/workbench.py`, `schemas/question.schema.json`, `skills/arch-clarify/SKILL.md`, `skills/arch-clarify/question-contract.md`, `skills/arch-orchestrator/checkpoints.md`, `skills/arch-orchestrator/routing-table.md`, `skills/_shared/interaction-standard.md`, `docs/operating-guide.md`, `docs/implementation-design.md` and affected calls in `tests/` (FR-003, FR-004, FR-021). Apply [data-model.md](data-model.md) AnswerEvent.responseSource. Expect: a content answer without a type is refused; delegated and scripted ones stay open, create nothing and unblock nothing; a person can confirm them; source, decision and demo approvals refuse them; CP6 is unchanged; older events still validate; no documented content answer omits the type.
- [X] T002 [US1] Test and implement the answers and proposals sections in the generated brief in `tools/workbench.py`, with the behavior described in `docs/operating-guide.md` (FR-001, FR-002, FR-004, FR-005). Expect: each current answer appears once with full attribution in topic order between known facts and open information; skipped, deferred, replaced, out-of-scope and approval responses do not; older events show an unknown response source; markup and boundary text stay plain; authored bytes survive refresh; a changed answer makes the brief stale.
- [X] T003 [US1] Test and implement respondent, date, response type, status and proposals in the round summary in `tools/workbench.py` and `skills/_shared/interaction-standard.md` (FR-003, FR-004). Expect: the summary matches the brief, a round with only skipped questions has no findings and a proposal stays in its gap list.

## Phase 4: User Story 2 - See the source before I approve it (P1)

**Independent test**: Prepare source approvals and research-based questions
from synthetic sources and inspect every output format before the choices.

- [X] T004 [US2] Test and implement title and address on source-inclusion and research-based cards in `tools/workbench.py`, `skills/arch-research/SKILL.md`, `skills/arch-context/SKILL.md` and `skills/_shared/interaction-standard.md` (FR-006, FR-007, FR-008). Apply [data-model.md](data-model.md) SourceReference.sourceId, SourceReference.title, SourceReference.url, SourceReference.publisher and SourceReference.reason. Expect: the same source text in the native message, separate field, JSON, text and Markdown; a changed source changes the card digest; research shows its recorded consultation date; unsafe addresses never appear; private sources gain no link; a card with only withheld sources is refused.
- [X] T005 [US2] Test and implement refusal of an unsafe or untitled public source at CP1 inclusion in `tools/workbench.py` and `skills/arch-orchestrator/checkpoints.md` (FR-008). Expect: the refusal names the source ID and the problem without repeating the address, and no approval is recorded.

## Phase 5: User Story 3 - Start only in the right, ready folder (P1)

**Independent test**: Open matching, different and unverified synthetic
folders and compare every file before and after each refusal.

- [X] T006 [US3] Test and implement test-record locations and named mismatches in `destination` in `tools/workbench.py`, `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md` (FR-009, FR-010). Expect: only the record's own location passes and is labelled a test; another ID or location, a local-only location with a supplied address and a real record in personal storage are refused with a next step; no token-bearing address is repeated.
- [X] T007 [US3] Test and implement the one-question start confirmation in `tools/workbench.py`, `skills/arch-orchestrator/commit-modes.md`, `skills/_shared/interaction-standard.md`, `skills/arch-onboarding/readiness-checklist.md`, `docs/operating-guide.md` and the evidence helper in `tests/test_research_saves.py` (FR-011, FR-012). Apply [data-model.md](data-model.md) StartConfirmation.operator, StartConfirmation.observedAt, StartConfirmation.validUntil, StartConfirmation.localRoot, StartConfirmation.recordId, StartConfirmation.currentCycle, StartConfirmation.syncCurrent, StartConfirmation.singleWriter and the unchanged StartConfirmation.method, StartConfirmation.access and StartConfirmation.sharepointRoot. Expect: in a simulated synced folder, missing, No, expired or mismatched confirmation changes no file; a valid Yes starts and is reused for the hour until a save completes; it never overrides an owner, pending verification or recovery; a file changed after Yes still stops the save; a test record elsewhere is not asked.

## Phase 6: User Story 4 - Carry approved work out of a read-only chat (P2)

**Independent test**: Move a synthetic set into a fresh private working copy
and compare every item with the original.

- [X] T008 [US4] Test and implement `transfer pack` and `transfer show` in `tools/workbench.py` with `schemas/transfer.schema.json` (FR-013, FR-015, FR-016). Apply [data-model.md](data-model.md) TransferSet.format, TransferSet.id, TransferSet.createdAt, TransferSet.buildId, TransferSet.recordId, TransferSet.project, TransferSet.customer, TransferSet.initiative, TransferSet.baseCycle, TransferSet.baseDigest, TransferSet.baseFilesDigest, TransferSet.sources, TransferSet.evidence, TransferSet.questions, TransferSet.answers, TransferSet.open, TransferSet.counts and TransferSet.digest. Expect: the source record is unchanged; the summary lists every title, address, finding with its source, answer, respondent, response type, status and open item; private sources, unsafe addresses, a wrong record or cycle, an existing output and an output inside the record or a synced folder are refused.
- [X] T009 [US4] Test and implement `transfer apply` in `tools/workbench.py` and `schemas/cycle.schema.json` (FR-013, FR-014, FR-015, FR-016). Apply [data-model.md](data-model.md) TransferSet.transfers, AnswerEvent.respondedAt and AnswerEvent.transfer. Expect: one named confirmation includes the listed sources and grants nothing else; all fields and original times match; proposals stay proposals; an altered, incomplete, contradictory, repeated, outdated, misdirected or already answered set, a shared-record target and a failed replacement leave every file unchanged.
- [X] T010 [US4] Test and add the read-only transfer route, including a chat without Python, to `skills/arch-orchestrator/commit-modes.md`, a pointer in `skills/arch-orchestrator/SKILL.md` and an example in `docs/operating-guide.md` (FR-013, FR-016). Expect: a contract test finds the pack, show, confirm and apply order and the digest limit; the text says the one summary confirmation is separate from any platform approval prompt; the skill entry stays within its size limit.

## Phase 7: User Story 5 - Know how I can actually save (P2)

**Independent test**: Check the documented choice for each kind of access and
the result reported after created files.

- [X] T011 [US5] Test and implement the save-choice table in `skills/arch-orchestrator/commit-modes.md` and `docs/operating-guide.md`, with regressions in `tests/test_mediated.py` (FR-017, FR-018, FR-019, FR-020). Apply [data-model.md](data-model.md) SaveChoice.access. Expect: each kind of access has its own limits and next step; an empty task folder does not rule out the connector; before a sample is approved, the person sees the destination name and checks the card's details; matching created files, even with the manifest last, leave `mediated check` unsupported and `cloudVerified` false; the text says each file can need its own platform approval, a refused duplicate is not retried under another name and a repeated download in the same conversation is not fresh proof; no text treats uploads as a save or claims atomic replacement, an exclusive lock, one save of several files or fresh-session checks.

## Phase 8: Polish and full validation

- [X] T012 Test the complete [quickstart](quickstart.md) journey in `tests/test_discovery_answers.py` with the helper extracted from each package layout (FR-020, FR-021, FR-022). Expect: answer, brief, transfer, review, named save, reopening by a second participant and interrupted-save recovery pass in both; no answered question is asked again; a cycle from another build is refused; both build IDs match.
- [X] T013 Update `CHANGELOG.md`, `README.md`, `tests/README.md` and `docs/platform-verification.md` with the changed behavior, the pilot observation and the unverified live items, without any real identifier (FR-019, FR-022). Check: every [quickstart](quickstart.md) command, including golden runs, schemas, lint and both package layouts, passes and the documents claim no verified cloud save.

## Phase 12: Design revision - scripted CP6 response (FR-004)

Maintainer revision for review finding E5020900844. These tasks replace the
"CP6 is unchanged" expectation in T001 with
[plan decision 9](plan.md#decisions).

- [X] T021 [US1] Test and implement the scripted CP6 proposal in `tools/workbench.py` (`apply_answer`, `mark_asked`, `_cp6_response`, `_check_cp6` and `dispose_finding`), with regressions in `tests/test_discovery_answers.py` and the directly affected assertions in `tests/test_contracts.py` and `tests/test_mediated.py` (FR-004). Apply [data-model.md](data-model.md) AnswerEvent transitions for CP6. Expect: a scripted CP6 response on a test record leaves the card `unknown-verify` with a proposal, no `answer`, the finding's disposition and history unchanged, no approval, risk or unblocking, and the card still in `pendingGates`; the proposal is absent from the brief and from the `question summary` `proposals` list; a second scripted response on that card is refused; `question ask` shows the same card ID and digest again without `question reopen`; a person's choice 2, 3, 4 or 6 on that card then follows the normal CP6 outcome, and `finding dispose` binds to the person's event, never the scripted one; a scripted choice 2 with `--disposition open` still returns `scripted: true`, no approval, and keeps the finding in `scriptedRoutes` until a person answers, including while the card is shown again, after which the route is no longer listed and the scripted event stays in `answerEvents`; a person's Skip replaces the proposal and needs `question reopen` as before; a new review lets the next CP6 card for the finding supersede the old one; scripted CP6 outside a test record and every other card and response type behave as before.
- [ ] T022 [US1] Update `skills/arch-orchestrator/routing-table.md`, `skills/arch-orchestrator/checkpoints.md`, `skills/arch-clarify/question-contract.md`, `docs/operating-guide.md`, `docs/implementation-design.md` and `CHANGELOG.md` for the scripted CP6 proposal (FR-004). Expect: the text says a scripted CP6 response is a proposal on the same card, the person answers that card after it is shown again with no reopen, only a person's answer records a disposition and `scriptedRoutes` lists a route until then; skill lint reports no problem and no text says a scripted response answers or closes CP6.
- [ ] T023 Run every [quickstart](quickstart.md) command again, including the new CP6 row, both package layouts and the golden runs (FR-004, FR-021). Expect: all pass and both build IDs match. Record the results with `gates.py log`.

## Dependencies

- T001 before T002, T003 and T009. T002 before T003.
- T004 before T005 and T008. T008 before T009, T009 before T010.
- T006 before T007. T007 before T009 and T012.
- T010 before T011, because both edit `commit-modes.md`.
- T012 after T001 to T011. T013 last.
- Phase 12 follows every earlier task: T021 before T022, T022 before T023.

Stories 1, 2 and 3 do not depend on each other. No task is marked `[P]`:
nearly all of them edit `tools/workbench.py` or the same guidance file.

## Implementation strategy

Deliver User Story 1 first; it fixes the lost answers on its own. Then finish
the other P1 stories before transfer and save guidance. Make one commit per
task and keep the full check green after each. Do not run anything against a
real record or a live session.

## Phase 9: Convergence

- [X] T014 Show register text as plain content in every generated block of `tools/workbench.py`. Expect: a source title, finding, limitation, question, reason, option label or name that holds a block marker, HTML, a link or emphasis leaves one block, stays readable and refreshes unchanged; the recorded text is unmodified per FR-005 and the markup edge case (partial)
- [X] T015 Correct the CP1 order in `skills/arch-context/SKILL.md` and `skills/arch-orchestrator/checkpoints.md`: ask, record the answer, approve, then set the source status. Expect: a test runs the documented order end to end and finds the same order in the skill per FR-006, FR-007 (contradicts)
- [X] T016 Use one stricter public-address check for cards, approvals, transfers and the brief in `tools/workbench.py`. Expect: path, encoded and fragment parameters and private network names are withheld with a reason and never repeated; ordinary documentation pages, headings and encoded characters still pass; the brief withholds the same addresses without failing per FR-006, FR-008, FR-016, US2/AC3 (partial)
- [X] T017 Refuse repeated or contradictory transfer items in `tools/workbench.py` and list only answered questions as answered. Expect: the same source and statement twice in a set, or an answer already recorded with the same person, time and words, is refused as a whole; a question that stays open is not reported as answered per FR-015, FR-016 (partial)
- [X] T018 Recognize synced group libraries outside a `OneDrive` folder in `tools/workbench.py`. Expect: a location registered with the sync client on this PC, or a test record whose own location says it is synced, needs the start confirmation, and private outputs and working copies are refused in a registered location; other test records are not asked; no registered location appears in output per FR-011, FR-012 (partial)

## Phase 10: Convergence

- [X] T019 Compare synced locations without the Windows extended-length prefix in `tools/workbench.py`. Expect: a record in a registered or environment-named synced folder needs the start confirmation, and a confirmation file there is refused, also when the path starts with `\\?\` or is relative to such a working directory per FR-011, SC-008 (partial)

## Phase 11: Convergence

- [X] T020 Use the same path form when `tools/workbench.py` checks that the confirmation file is outside the record. Expect: a confirmation file inside the record is refused whether or not either path starts with `\\?\` per FR-011, plan: start confirmation (partial)
