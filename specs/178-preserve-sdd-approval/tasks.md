# Tasks: Preserve SDD approval for proven editorial changes

**Inputs:** [Plan](plan.md), [specification](spec.md), [data model](data-model.md),
[comparison contract](contracts/approval.md) and [quickstart](quickstart.md).
Paths below are repository-relative. Work only after explicit approval.

Each task is one independently green push. For each functional change, write
its tests first, demonstrate the expected failure locally and make them pass
in the same task. Extend one shared case table in `tooling/tests/test_reapproval.py`.
Use the [quickstart focused checks](quickstart.md#focused-checks) from the
root. Record observed results only in ledger history, research or the PR.

## Phase 1: Setup

- [X] T001 Start only after [PR #224's first approval](plan.md#first-approval-on-pr-224): verify the direct human `@copilot approve <full R>` reply against [the contract](contracts/approval.md#request-and-answer) and confirm `gates.md` already records full R, reply ID, verified approver and D in history. Stop on missing or uncertain evidence. Extend the temporary repository fixture in `tooling/tests/test_reapproval.py` with distinct design, request, recording and candidate commits, a squash queue, all design files and synthetic PR records. Test the fixture's distinct trees and identities without changing production behavior.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) passes, including a recording commit whose text differs from the requested revision.

## Phase 2: Foundations

- [X] T002 Test and implement request and answer verification in `tooling/ci/approval.py` using `tooling/tests/test_reapproval.py` and the contract's two linkage forms (FR-001, FR-006). Enforce the [data-model.md](data-model.md#inputs) constraints across approval history: `Request.repository`, `Request.pr`, `Request.issue`, `Request.feature`, `Request.pass`, `Request.R`, `Request.D`; `Answer.ID`, `Answer.pr`, `Answer.author_id`, `Answer.login`, `Answer.account_type`, `Answer.permission`, `Answer.created_at`, `Answer.updated_at`, `Answer.command`, `Answer.R`, `Answer.notice_id`, `Answer.notice_time`; `Approval.approved_by`, `Approval.approval_request`, `Approval.approval_reply`.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) resolves only the named D; missing, edited, stale, duplicated, conflicting, unauthorized or replayed evidence fails closed. Pending and withdrawn states cannot gain approval.
- [X] T003 Test and implement the candidate inventory in `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py` (FR-001, FR-003, FR-006). Enforce [data-model.md](data-model.md#inputs) `Artifact.path`, `Artifact.mode` and `Artifact.bytes` for the working tree, PR and queue. Use literal Git paths and validated revisions, no following symlinks or trusting partial history.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) sees untracked, renamed, nested and deleted contracts and model changes; absent required files, invalid inputs and unsafe paths block.

## Phase 3: US1 — Retain the original decision (P1)

**Independent test:** Two safe edits preserve the same D and person; the
same text without a verified answer never authorizes work.

- [X] T004 [US1] Test and implement the ordered, two-sided paragraph comparison in `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py` (FR-002, FR-003). Cover every allowed prose rule and contrast each with the protected contexts, quote boundaries, meaningful spaces, mixed edits and structural changes in the contract.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) retains reflows, within-word apostrophes and matching quote pairs but rejects changed words, measurements, commands, examples, code, identifiers and tables.
- [X] T005 [US1] Test and render the [data-model.md](data-model.md#inputs) fields `Result.decision`, `Result.D`, `Result.next_action`, `Result.earliest_gate`, `Result.differences` with `Difference.path`, `Difference.old_location`, `Difference.new_location`, `Difference.change` and `Difference.rule` in `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py` (FR-007). Keep validation separate and escape and bound display text.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) shows the decision first, then exact rules, locations and changes; hostile input cannot inject a workflow command or active markup.

## Phase 4: US2 — Catch material changes (P1)

**Independent test:** A changed limit during reflow, a removed negation in
an earlier commit or a contract-only edit blocks under the old approval.

- [X] T006 [US2] Test and compose all file decisions and earliest reset in `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py` per [data-model.md transitions](data-model.md#state-transitions) (FR-003, FR-005, FR-006). Default to review for unsupported differences. Exercise resets against the existing ledger CLI in temporary repositories.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) reports separate number and negation failures, changed intent, constraints, risk and acceptance criteria, mixed files and model-only changes. Reset clears active attribution, preserves history and reopens started downstream work without creating approval.

## Phase 5: US3 — Finish approved work without expanding it (P2)

**Independent test:** Compare a tick and exact source-bound append with an
added export requirement under the same source and a reordered task list.

- [X] T007 [US3] Test and implement ordered task comparison and fixed follow-up generation in `tooling/ci/approval.py` with `tooling/tests/test_reapproval.py` (FR-004, FR-005, FR-009). Enforce [data-model.md](data-model.md#inputs) `Task.phase`, `Task.ID`, `Task.tick`, `Task.instruction`, `Task.continuations`, `Task.source` and `Task.verification`, including earlier appends across passes. Generate and compare the [fixed inline clause](contracts/approval.md#appended-work) verbatim from the uniquely linked approved check and expected outcome at D.
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart) permits only real ticks and exact appends; missing or ambiguous matches require review. Reject moved details, deletion, duplicate IDs, notes, omitted or altered checks or outcomes, invalid sources, extra text and scope expansion. External evidence is unaffected.

## Phase 6: Integration and validation

- [X] T008 Test and wire approval-only notice links and request deduplication in `tooling/ci/notify.py`, `.github/workflows/sdd-gates.yml` and `tooling/tests/test_gates.py` (FR-001). Recheck live head, emit D and R only for a valid pinned request and preserve all other notices. Coordinate shared gate edits with #185.
  Check: `python3 -m unittest tooling.tests.test_gates.NotifyTest -v` (quickstart) identifies one notice per request without stale or duplicate links. Run the quickstart CI pin and workflow lint checks; expect no errors.
- [X] T009 Test the full fixture oracle first, then connect `tooling/ci/approval.py` agent CLI and `--apply`, `tooling/ci/sdd_gates.py` and `.github/workflows/sdd-gates.yml` to the same evaluator (FR-001–009). Collect complete authenticated evidence through session reads and the workflow's read step, check head stability and isolate temporary inputs. Replace old drift exceptions and update their direct consumers in `tooling/tests/test_reapproval.py`, `tooling/tests/test_validator_tasks.py` and `tooling/tests/test_gates.py` together. Check this PR's own verified request and answer before enabling enforcement; no grandfathering.
  Check: run `python3 -m unittest tooling.tests.test_reapproval -v`, the other two quickstart focused commands and CI pin and workflow lint checks. Every fixture yields the expected decision, attribution, reasons, action and resets across agent, PR and queue; only the agent mutates state. Queue-only changes block. Draft, assessment, exemption, review and current validation behavior remain independent.
- [X] T010 Test agent guidance first in `tooling/tests/test_validator_tasks.py` and `tooling/tests/test_agent_rules.py`. Update `.github/copilot-instructions.md`'s managed block, `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md` and the specify, clarify, plan, tasks, analyze, implement and converge sources in `tooling/speckit/presets/agentic-sdd/commands/` (FR-001–009). Publish pinned requests, verify replies before recording references and call the guard on resume, design edits, before work and convergence handoff. Require T007's [fixed inline clause](contracts/approval.md#appended-work) copied verbatim from the uniquely linked approved check and expected outcome at D. Reject extra or altered text and stop for human review without a unique match. Preserve pre-approval resets, human questions and #160 evidence destinations.
  Check: `python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_agent_rules tooling.tests.test_reapproval -v` (CI unittest discovery subset) passes; all source entry points use the shared decision and none unconditionally retain additions or reset approved editorial changes.
- [X] T011 Document the allowlist, exact approval and recovery steps, separate validation and a mixed-edit report in `docs/process.md`. Check generated `speckit-*` skills and `.specify/integrations/copilot.manifest.json` after Spec Kit sync, without hand-editing generated files (FR-007–009).
  Check: follow [quickstart.md](quickstart.md) and the committed-byte comparison in `tooling/speckit/presets/agentic-sdd/README.md`. Expect matching hashes, generated guard instructions, the documented retained and blocked reports and all existing CI checks green.

## Phase 7: Review revision — US1 and US2 (P1)

Start only after [fresh human approval under trusted SDD](plan.md#authority-to-build-2026-12-18).
Use that independent authority for this build, not the proposed verifier's
retention result. No runtime proof is waived. Preserve T001–T011 as
history, not proof of the corrections. For each task write
failing tests first and restore green in that push. Use the shared
[fixture oracle](contracts/approval.md#shared-fixture-oracle) across agent,
PR and queue. Run the [quickstart](quickstart.md#review-rechecks) pin and
workflow lint checks on each workflow change.

- [X] T012 [US1] In `tooling/ci/status_block.py` and `tooling/tests/test_pr_state.py`, link pending approval to the verified question and instructions at R instead of a generic short reply (FR-007, SC-004).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` reports a stable R link after later pushes, no guessed command or link on uncertainty, and unchanged non-approval prompts and author text.
- [X] T013 [US2] In `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py`, use one standalone command grammar and the unedited, uniquely linked writer rule for competing settlements. Bind each answer to its own request (FR-001, FR-006).
  Check: `python3 -m unittest tooling.tests.test_reapproval` reports that an earlier comment edited after the short answer, a third request's SHA and conditional approval naming B cannot settle B; a valid standalone answer for B settles only B.
- [X] T014 [US1] In `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py`, classify ambiguous imperative or command-like text before typography and soft-wrap exceptions. Align positive examples in `docs/process.md` with declarative US1 prose (FR-002, FR-003, SC-001, SC-002).
  Check: `python3 -m unittest tooling.tests.test_reapproval` reports review for apostrophe or wrap changes to `Copy user's file.`, exact treatment for commands and retention for declarative controls including the revised story 1 sentence.
- [X] T015 [US2] In `.github/workflows/sdd-gates.yml`, `tooling/ci/approval.py`, `tooling/ci/sdd_gates.py`, `tooling/tests/test_gates.py` and `tooling/tests/test_reapproval.py`, implement [data-model.md](data-model.md#inputs) `Authority.account_id`, `Authority.login` and `Authority.state` in both readers and the evaluator (FR-001, FR-006, FR-008).
  Check: `python3 -m unittest tooling.tests.test_reapproval tooling.tests.test_gates.GateScriptsSourceTest` reports handoff after a 404, timeout or malformed lookup, continued collection of valid roles and review for missing relevant authority. Unrelated discussion and confirmed non-writers do not decide.
- [X] T016 [US2] In `.github/workflows/sdd-gates.yml`, `tooling/ci/sdd_gates.py`, `tooling/ci/approval.py`, `tooling/tests/test_gates.py` and `tooling/tests/test_reapproval.py`, enforce [data-model.md](data-model.md#inputs) `Ledger.revision`, `Ledger.path`, `Ledger.mode` and `Ledger.bytes` before candidate execution and verify integrity after each helper and at handoff (FR-006, FR-008, FR-009, SC-003).
  Check: `python3 -m unittest tooling.tests.test_reapproval tooling.tests.test_gates.GateScriptsSourceTest tooling.tests.test_gates.SddGatesTest` reports original-claim evaluation before any candidate code, then review for replacement, removal, inconsistent helper results or approved-to-pending mutation in either PR or queue. Unchanged ledgers preserve draft, assessment, exemption, readiness and review gates; preserve separate reader and evaluator steps with no credential reaching evaluation.

## Phase 8: Installation under existing checks

T001–T016 remain the completed development history. The
[staged delivery decision](contracts/approval.md#delivery-boundary) replaces
earlier live-wiring instructions, not their safeguards. After fresh human
approval, start with T020, the next free ID. It precedes the remaining
tasks in file order because each subsequent push needs the existing checks.
Keep T017–T019 stable. No activation task is authorized.

- [X] T020 Restore the existing mandatory no-argument gate and approval drift behavior in `tooling/ci/sdd_gates.py` and `.github/workflows/sdd-gates.yml` in one independently green push. Pin trusted main, preserve Phase 7 protections and keep the explicit evaluator and credential-isolated reader integration in non-triggering fixtures under `tooling/tests/fixtures/`. Keep live SDD instructions on the trusted existing process in `.github/copilot-instructions.md`, `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md` and `tooling/speckit/presets/agentic-sdd/commands/`; use Spec Kit sync for generated files. Reconcile `tooling/ci/status_block.py`, `tooling/ci/notify.py`, `docs/process.md`, `docs/setup.md`, `tooling/tests/test_gates.py`, `tooling/tests/test_reapproval.py`, `tooling/tests/test_pr_state.py`, `tooling/tests/test_validator_tasks.py` and `tooling/tests/test_agent_rules.py` with both interfaces (FR-008–010, SC-003, SC-005).
  Check: run the [installation checks](quickstart.md#installation-checks), pinned actionlint, action pins and committed skill hash checks. Prove the same mandatory passes and blockers with old and installed trusted main, no new live enforcement or candidate fallback, no weaker drift rules and no activation on file presence. Document and verify that even a trusted executable cannot justify future activation without independently trusted workflow wiring. Expect the isolated evaluator to block unverifiable claims independently.

## Phase 9: Review revision — US3 (P2)

- [X] T017 [US3] In `tooling/ci/approval.py` and `tooling/tests/test_reapproval.py`, enforce [data-model.md](data-model.md#inputs) `Task.ID` independently on D and the full candidate using the gate-recognized grammar before identical, tick and append shortcuts (FR-004, FR-005, SC-002).
  Check: `python3 -m unittest tooling.tests.test_reapproval tooling.tests.test_convergence` reports no retention for top-level, nested or cross-phase duplicates on either side, including identical and tick-only input. Unique real ticks, reopenings and exact appends retain approval.

## Phase 10: Review revision — decision window, history and installation validation

- [X] T018 Implement [data-model.md](data-model.md#inputs) `Approval.C`, `Boundary.kind`, `Boundary.event_id`, `Boundary.push_id`, `Boundary.repository_id`, `Boundary.ref`, `Boundary.before`, `Boundary.head`, `Boundary.time` and `Coverage.source`, `Coverage.interval`, `Coverage.guarantee` under the [decision window contract](contracts/approval.md#publication-and-recording) in `tooling/ci/approval.py`, the staged evaluator in `tooling/ci/sdd_gates.py` and the non-triggering reader fixture from T020. Update `tooling/tests/test_reapproval.py`, `tooling/tests/test_gates.py` and `docs/process.md` with both boundaries, the complete-coverage requirement, the pre-recording distinction, separate build authority and recovery. Do not change the live workflow route (FR-001, FR-006–010, SC-003, SC-004).
  Verify each competing notice against a real originating request using [data-model.md](data-model.md#inputs) `Request.repository`, `Request.pr`, `Request.feature`, `Request.pass`, `Request.R` and `Request.D`. Require a full revision-specific answer on ambiguous linkage.
  Check: `python3 -m unittest tooling.tests.test_reapproval tooling.tests.test_gates.GateScriptsSourceTest tooling.tests.test_convergence -v` (quickstart.md) verifies that the first pending-to-approved C remains fixed through later log commits and pauses, and that page exhaustion, elapsed time or Git timestamps without a complete-coverage guarantee return `review required` and require fresh, revision-specific human approval. Pre-recording disputes, later withdrawals, missing or ambiguous boundaries, unverified coverage and unknown competing identities block retention even with fresh build authorization.
- [X] T019 [US2] In `tooling/ci/approval.py`, `tooling/tests/test_reapproval.py` and `docs/process.md`, check [data-model.md](data-model.md#inputs) `History.revisions` and `History.first_material` against D for the entire active window, including C and merge results. Preserve the earliest reset, offending SHA and path through reversions. Distinguish proven removal of a required artifact from unavailable evidence (FR-001, FR-005–010, SC-001–005).
  Check: `python3 -m unittest tooling.tests.test_reapproval -v` (quickstart.md) reports the affected reset for each proven deletion or reverted material edit, review for an incomplete walk or unproven push coverage, and retention only for safe histories with verified boundaries and complete-coverage guarantees. Verify a new decision starts a distinct window. Run the quickstart installation and review rechecks; record same-head mandatory checks, isolated evaluation and independent blockers separately in the ledger or PR. Missing runtime proof still blocks retention. No activation or waiver.

## Dependencies and delivery

After renewed approval, run T020 → T017 → T018 → T019. T018 consumes
the staged snapshots; T019 uses the verified window to complete the
shared verification matrix. See the [per-thread mapping](research.md#local-review-batch-12-open-threads-at-6792dec).

T001 → T002 → T003 → US1 (T004–T005) → US2 (T006) → US3 (T007) →
T008 → T009 → T010 → T011. US1 is the first demonstrable comparison,
not a release gate. Keep the new comparison internal until all exception
and blocking cases are ready. No parallel pushes: each story extends the
same evaluator and fixtures. Independent case preparation can pair reflow
with quotes in US1, number with negation in US2 and ticks with ordering
in US3. Installation requires convergence, independent review and human
merge. Activation requires a separate reviewed change after installation.
