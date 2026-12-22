# Tasks: Authorize bounded CI repairs

**Input:** [Spec](spec.md), [plan](plan.md), [contract](contracts/repair.md)
and [quickstart](quickstart.md). Paths are repository-relative. Each task
is a separate, independently checked commit. T002-T010 and T012-T021
write their regressions first, observe the expected failure and restore
green in that same task. T001 adds characterization tests that pass on the
current code. T011 and T022 document and validate. Revision 2
([plan items 5-13](plan.md#revision-2-review-on-265-clarify-round-2))
corrects the T001-T011 implementation in place. Record observations in ledger history or the
PR, never in this list.

For each change under `tooling/speckit/`, include the matching generated
`.specify/` and `.github/skills/speckit-*` outputs and manifest from
`.github/workflows/speckit-sync.yml` in that change. Run the generation
and smoke steps from the quickstart and verify final bytes, not hand edits.

## Phase 1: Setup

**Goal:** Make the deadlock reproducible without invoking a live writer.

- [X] T001 Build the pass-4 fixture and clean control from `specs/252-authorize-bounded-repairs/research.md` in `tooling/tests/test_repair.py`.
  Exercise the existing comparison, unanswered wait, recovery and relay
  guards with two real synthetic failures; assert no implicit grant, no
  completed comparison and no automatic writer, not the misleading wording.
  Check: `python3 -m unittest tooling.tests.test_repair -v` (quickstart)
  distinguishes evidence routing from authority, including a clean control.

## Phase 2: Foundational safeguards

**Goal:** No consumer may treat a pending repair as completion.

- [X] T002 Add ledger and merge regressions to `tooling/tests/test_gates.py`, then implement `Ledger.repair` and history transitions from [data-model.md](data-model.md) in `tooling/speckit/extensions/agentic/scripts/python/gates.py` and `tooling/speckit/extensions/agentic/templates/gates-template.md` (FR-002, FR-007).
  Invalidate proof on entry, preserve old ledgers, approvals, counters and
  unrelated waits. Reject unknown states, lost records and contradictory
  convergence claims. Include the generated companions described above.
  Check: `python3 -m unittest tooling.tests.test_gates.GatesLedgerTest -v`
  (quickstart) passes for both legacy and repair states.
- [X] T003 Test entry-point refusals in `tooling/tests/test_auto_continue.py`, `tooling/tests/test_ci_recovery.py` and `tooling/tests/test_readiness.py`, then guard `tooling/ci/auto_continue.py` and `tooling/ci/ci_recovery.py` including the readiness caller (FR-004, FR-007).
  Exclude malformed or outstanding repair work from auto-recovery and
  readiness. Allow ordinary verification only after human holds clear.
  Check: `python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_ci_recovery tooling.tests.test_readiness -v`
  (quickstart) shows no second writer, promotion or recovery-limit reset.
- [X] T012 Test `tooling/tests/test_gates.py`, `tooling/tests/test_readiness.py` and `tooling/tests/test_ci_recovery.py` first, then add the canonical full-pass record and one shared validator in `tooling/speckit/extensions/agentic/scripts/python/gates.py` used by the merge check, `tooling/ci/sdd_gates.py` and the readiness and recovery reader in `tooling/ci/ci_recovery.py`, with generated companions (FR-007, SC-004).
  The record carries ordinal, type, `next`, approval, head, base, tree and
  hosted check runs and attempts. It counts only after the latest entry
  into `verification-due`, before the return to `none`, with no other
  repair record between, and while only the feature ledger differs from
  the assessed tree. Check: `python3 -m unittest tooling.tests.test_gates tooling.tests.test_readiness tooling.tests.test_ci_recovery -v`
  (quickstart 5) rejects free-form `next=eligible` text, older proof and
  another tree on the PR, queue and readiness paths, and accepts the
  canonical record on the assessed tree.
- [X] T013 Test `tooling/tests/test_gates.py` and `tooling/tests/test_repair.py` first, then require consumption or disproval evidence for every outstanding defect before `verification-due` and limit a repair commit's ledger change to the single `repair` transition and appended history in `tooling/speckit/extensions/agentic/scripts/python/gates.py` and `tooling/ci/repair.py`, with generated companions (FR-002, FR-005).
  Parse repair records only from the ledger's `## History` section.
  Check: `python3 -m unittest tooling.tests.test_gates tooling.tests.test_repair -v`
  (quickstart 5) refuses a bare transition, gate rewrites, hold clearing
  and a repair chain placed outside `## History`.

## Phase 3: User Story 1 - Decide what may be repaired (P1)

**Goal:** Replace an unexplained wait with a specific decision.
**Independent test:** Replay the first quickstart scenario and compare the
accepted selection with the original human reply.

- [X] T004 [US1] Extend `tooling/tests/test_repair.py` first, then build the read-only question and evidence checks in `tooling/ci/repair.py` (FR-001, FR-002).
  Apply [data-model.md](data-model.md) `Obligation.identity`,
  `Obligation.failures`, `Obligation.scope`, `Question.id` and
  `Question.target`. Bind to the post-bookkeeping head and current run;
  distinguish missing facts, transient failures and disputed reviews from
  reproduced defects. Deduplicate unchanged questions and preserve unrelated
  decisions. Treat PR comments and run data as untrusted. Check: `python3 -m unittest tooling.tests.test_repair -v`
  (quickstart) yields one current question or a named investigation stop,
  and rejects forged or impersonated questions, crafted evidence and hostile
  run or job names without treating them as a question or defect.
- [X] T005 [US1] Test and implement original reply verification and conflict replacement in `tooling/tests/test_repair.py` and `tooling/ci/repair.py` per [data-model.md](data-model.md) `Decision.source` and `Decision.selection` (FR-003, FR-006).
  Apply the contract grammar, original PR permissions and chronology. For
  conflicting replies, require a fresh question listing every conflicting
  reply and stating that answering replaces them; accept only a new named
  answer to it. Check: `python3 -m unittest tooling.tests.test_repair -v`
  (quickstart) accepts precisely named subsets once; refusal, silence,
  cross-PR, edited, superseded, quoted or duplicate-ID replies never grant.
  Conflicts stay blocked until answered, including replies to older
  questions, an incomplete list and a further conflict.
- [ ] T014 [US1] Test `tooling/tests/test_repair.py` first, then read the failed run, latest attempt, job, step and tested revisions from GitHub in `tooling/ci/repair.py` at question, preflight and publish time, retire disproved defects without a grant, bind questions to their repair episode and resolve the feature from the PR's own changed files (FR-001, FR-002, FR-004).
  Check: `python3 -m unittest tooling.tests.test_repair -v` (quickstart 5)
  shows a changed upstream result disproving one of two defects without
  changing the request or head, refuses an earlier-episode question and
  another approved feature, and keeps the remaining defect outstanding.
- [ ] T015 [US1] Test `tooling/tests/test_repair.py` and `tooling/tests/test_pr_state.py` first, then accept only a comment whose entire trimmed body is one instruction line in `tooling/ci/repair.py` and the status reader in `tooling/ci/status_block.py` (FR-003).
  Check: `python3 -m unittest tooling.tests.test_repair tooling.tests.test_pr_state.StatusBlockTest -v`
  (quickstart 5) accepts the one-line reply and refuses the same instruction
  with prose, quotes, code, HTML attributes, comments or reference
  definitions.

## Phase 4: User Story 2 - Repair only named failures (P1)

**Goal:** Bound the original writer, changed outcomes and publication.
**Independent test:** Replay selection and interruptions from the quickstart
with zero, one and two authorized defects.

- [X] T006 [US2] Add competing-writer, capability and drift fixtures to `tooling/tests/test_repair.py`, then implement fresh GitHub observations, the pre-edit capability check and preflight in `tooling/ci/repair.py` (FR-004, FR-006).
  Before the first edit and on resume, prove [data-model.md](data-model.md)
  `Writer.identity` and `Writer.capability` (the publication route rejects
  a changed head); otherwise stop before editing. Verify original approval
  and intervening revisions using existing attribution and drift helpers.
  Recheck before writes and publication, including authority, outstanding
  work, applicable stops and limits. Check: `python3 -m unittest tooling.tests.test_repair -v`
  (quickstart) stops before edits without proven identity or changed-head
  rejection, and rejects missing pages, stale head/base/attempt, scope
  drift, unverifiable owners, concurrent work and exhausted limits.
- [X] T007 [US2] Test first in `tooling/tests/test_repair.py` and enforce [data-model.md](data-model.md) `Result.delta` and `Result.publication` in `tooling/ci/repair.py` (FR-005, FR-006).
  Check task matching, actual edits, negative controls, matching failure
  and success, generated consistency, publication through the proven route
  with the starting head as expected head, and observed consumption.
  Check: `python3 -m unittest tooling.tests.test_repair -v` (quickstart)
  rejects added changes, weak tests, stale digests and replay. The race
  test moves the head between the last check and publication and expects
  rejection, no consumption and no retry. Only a verified unused grant
  survives the interruption control.
- [ ] T016 [US2] Test `tooling/tests/test_repair.py` first, then require the PR approval receipt and apply the applicable-hold rule in `tooling/ci/repair.py` preflight, and bind grants to the writer's run and attempt (FR-004, FR-006).
  The receipt is an unedited write-access comment answering the approval
  question for the approved design revision, in the forms and order of
  [data-model.md](data-model.md) `Approval receipt`. Open `questions.md` decisions
  and escalated threads on a permitted path or naming a selected defect
  block; uncertainty blocks. The same fresh writer check runs before the
  question, stop and publication record comments are posted. Check:
  `python3 -m unittest tooling.tests.test_repair -v`
  (quickstart 5) stops on a missing or live-only approval, an applicable or
  uncertain decision, a new attempt of the same run and a question request
  from an unverified writer, and proceeds with
  an unrelated thread recorded as a blocker.
- [ ] T017 [US2] Test `tooling/tests/test_repair.py` first, then derive each defect's paths and checks from `tasks.md` at the approval commit and the hosted failure, enforce the shared-path rule, and read changed files only as regular files inside the checkout in `tooling/ci/repair.py` (FR-005, FR-011).
  Check: `python3 -m unittest tooling.tests.test_repair -v` (quickstart 5)
  stops a D1-only grant on a file D2 also uses, refuses agent-supplied
  extra paths, symlinks, escaping paths and protected-path variants, and
  refuses a generated file whose bytes differ from those derived from its
  committed source, whatever digest the request supplies, and records
  local runs as unverified evidence.
- [ ] T018 [US2] Test `tooling/tests/test_repair.py` first, then post the publication record comment before the single send, treat any earlier record as a used grant, reconcile against the remote commit and delta, and validate existing local edits on resume in `tooling/ci/repair.py` (FR-006, FR-010).
  Check: `python3 -m unittest tooling.tests.test_repair -v` (quickstart 5)
  stops when the record can't be posted, refuses reuse from a fresh
  workspace after a recorded send, never retries and allows only a
  validated resume of the same attempt's unused grant.

## Phase 5: User Story 3 - Distinguish repair from completion (P1)

**Goal:** Keep every unrelated blocker visible and require fresh proof.
**Independent test:** Feed the status and gate readers stale successes and
disputed locks, followed by clean current evidence on the correct targets.

- [X] T008 [US3] Test `tooling/tests/test_convergence.py` and `tooling/tests/test_gates.py` first, then enforce the repair-to-verification boundary in `tooling/ci/sdd_gates.py` and the merge check in `tooling/speckit/extensions/agentic/scripts/python/gates.py` with its generated copies (FR-007).
  `tooling/speckit/extensions/agentic/scripts/python/convergence.py` stays
  unchanged; its tests pin the existing full-assessment behavior. Reuse
  ordinary full assessment, audit intervening repair transitions,
  preserve independent reviews and queue checks, and refuse proof from
  previous inputs. Check: `python3 -m unittest tooling.tests.test_convergence tooling.tests.test_gates -v`
  (quickstart) rejects stale, focused-only and disputed-history evidence
  on PR and queue paths without blocking an unaffected clean control.
- [X] T009 [US3] Test `tooling/tests/test_pr_state.py` first and render the repair decision, Next and Blockers rows and linked evidence in `tooling/ci/status_block.py` (FR-002, FR-008).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest -v`
  (quickstart) distinguishes each contract state including stale observations,
  shows both rows before details and preserves unrelated authored text.
  Hostile repair fields render as plain text and cannot add mentions,
  links, HTML, commands or table cells.
- [ ] T019 [US3] Test `tooling/tests/test_pr_state.py` and `tooling/tests/test_gates.py` first, then in `tooling/ci/status_block.py` rank a recorded stop or unreconciled publication above a current grant, show superseded CI as unverified, treat a question as current only when head, base and tested revision match, and list non-blocking threads in Blockers, and make missing counts unknown by default in `tooling/ci/sdd_gates.py` `evaluate` (FR-008).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_gates.SddGatesTest -v`
  (quickstart 5) shows the stop with a current grant, the unverified
  superseded result, a stale question after only the tested revision moved
  and an omitted-count call failing closed.

## Phase 6: Integration and validation

**Goal:** Connect the safe path only after its guards exist.

- [X] T010 Integrate the question, explicit reply and conflict replacement, pre-edit capability check, task handoff and fresh full reassessment in `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md`, `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md`, `tooling/speckit/presets/agentic-sdd/commands/speckit.implement.wrap.md` and `.github/copilot-instructions.md` (FR-001 through FR-008).
  Start with end-to-end offline and prompt regressions in
  `tooling/tests/test_repair.py` and `tooling/tests/test_agent_rules.py`.
  Include generated companions. Check: `python3 -m unittest tooling.tests.test_repair tooling.tests.test_agent_rules -v`
  (quickstart) exercises the legacy stop through recheck, no premature
  work or lost blockers, an uncertain publication and a clean final control.
- [ ] T020 Start with regressions in `tooling/tests/test_repair.py` and `tooling/tests/test_agent_rules.py`, then update `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md`, `tooling/speckit/presets/agentic-sdd/commands/speckit.implement.wrap.md`, `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md` and `.github/copilot-instructions.md` with generated companions (FR-007, FR-009, FR-010, FR-012).
  Run `repair.py` from an extracted default-branch `tooling/ci` and stop
  without it; push nothing after a rejected, uncertain or invalid send;
  route `verification-due` to the full final pass; write the canonical pass
  record; keep holds in the implement handoff; describe one-line replies.
  Check: `python3 -m unittest tooling.tests.test_repair tooling.tests.test_agent_rules -v`
  (quickstart 5) covers the missing helper, the no-push stop and a
  committed `verification-due` ledger reaching the full pass without a
  second decision, with sources and generated bytes in sync.
- [ ] T021 Test the prompt-to-helper handoff end to end in `tooling/tests/test_repair.py` first, then reconcile `tooling/ci/repair.py`'s command line with T014-T020 (FR-001 through FR-012).
  Check: `python3 -m unittest tooling.tests.test_repair -v` (quickstart)
  replays the legacy stop through a one-defect repair, an uncertain send
  and verification with the trusted helper, and a clean final control.
- [ ] T022 Update `docs/process.md` and the `CHANGELOG.md` Unreleased entry for the changed human steps (approval confirmed on the PR, one-line replies) and the path staying unavailable until merged, then validate `specs/252-authorize-bounded-repairs/quickstart.md` (SC-001 through SC-005).
  Check: compare examples with `contracts/repair.md`, run `python3 -m unittest discover -s tooling/tests -v`
  and the remaining quickstart Harness checks; expect consistent examples,
  passing tests and lints, no generated drift and no change to permissions.
- [X] T011 Document decision syntax including conflict replacement, limits, the pre-edit capability stop, other manual stops and separate verification in `docs/process.md` (FR-008), add a `CHANGELOG.md` Unreleased entry that names the new maintainer repair decision as a changed human step under `docs/versioning.md`, and validate `specs/252-authorize-bounded-repairs/quickstart.md` scenarios (SC-001 through SC-004).
  Check: compare examples with `contracts/repair.md`, confirm the changelog
  entry states the changed human step, run `python3 -m unittest discover -s tooling/tests -v`
  and the remaining quickstart Harness checks; expect consistent examples,
  passing tests and lints, no generated drift and no change to permissions.

## Dependencies and implementation strategy

T001 precedes T002 and T003. T004 then T005 form the first read-only
decision increment. T006 then T007 require those decisions. T008 and T009
use the completed safeguards; both precede T010, then T011. No parallel
writers: the shared fixture, generated outputs and one-owner contract
require serialized changes. Revision 2: T012 and T013 precede T014-T019;
T014 precedes T015-T018; T016-T018 run in that order; T019 follows T015 and T016;
T020 follows T012-T019, then T021, then T022. Independent read-only checks can compare
refusal versus selection (US1), scope versus ownership (US2), and status
versus queue outcomes (US3). No increment is permission to ship alone.
