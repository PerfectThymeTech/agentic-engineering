# Tasks: Recover required CI after SDD convergence

**Input**: [Plan](plan.md), [spec](spec.md), [research](research.md),
[data model](data-model.md), [contract](contracts/recovery.md) and
[offline acceptance guide](quickstart.md).

**Tests**: Write the failing deterministic case first within each behavior
task. Push it green with the implementation and task tick. Paths are from
the repository root. The focused commands below are from `quickstart.md`;
Harness checks in `.github/workflows/ci.yml` discover these tests. No
external actions, settings changes or new issues during validation.

## Phase 1: Setup (trusted configuration)

**Goal**: Make an opt-in policy executable and testable without any I/O.

- [X] T001 Test opt-in and invalid, missing and zero limits first in `tooling/tests/test_ci_recovery.py`; implement strict independent enablement and bounded settings in `tooling/ci/ci_recovery.py` (FR-001, FR-007, FR-011; [data-model.md](data-model.md) Policy, contract Trusted inputs).
  Implement [data-model.md](data-model.md#constrained-fields) `Policy.enabled`, `Policy.retries`, `Policy.repairs`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` passes with continuation both on and off, invalid inputs blocked and no network access.
- [X] T002 Test the contract example, renamed project workflows, direct jobs, mapped summaries, duplicate and hostile policy cases first in `tooling/tests/test_ci_recovery.py`; implement exact trusted policy parsing in `tooling/ci/ci_recovery.py` (FR-002, FR-003, FR-011; [data-model.md](data-model.md) Policy, `contracts/recovery.md`).
  Implement [data-model.md](data-model.md#constrained-fields) `Policy.path`, `Policy.target`, `Policy.required`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` accepts the documented example but never treats a wildcard, framework workflow or ambiguous contributor as authority.

## Phase 2: Foundational (eligibility and durable ownership)

**Goal**: Ensure all work is attributable, authorized and deduplicated before wiring any action.

- [X] T003 Test valid and invalid PR snapshots first in `tooling/tests/test_ci_recovery_github.py`; implement bounded paginated reads in `tooling/ci/ci_recovery_github.py` and pure eligibility in `tooling/ci/ci_recovery.py`, reusing `auto_continue.py` and sweep helpers for ledger, completed tasks, questions, branch sessions, manual requests, triage and review precedence (FR-001, FR-005, FR-011; [data-model.md](data-model.md) Snapshot).
  Implement [data-model.md](data-model.md#constrained-fields) `Snapshot.owner`, `Snapshot.gates`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` rejects forks, drafts, ambiguous ownership, partial evidence, open gates, active sessions, manual work and #164 handoffs.
- [X] T004 Test forged, restored, lost, competing and cross-PR state first in `tooling/tests/test_ci_recovery.py` and `tooling/tests/test_ci_recovery_github.py`; implement authenticated bounded state with independent GitHub edit history and signed count verification before and after each write, guarded initialization, reservation and final revalidation in `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py`. Register `sdd:ci-tracked` in `tooling/repo/labels.txt` and update the label inventory in `docs/setup.md` together (FR-005, FR-007, FR-011; [data-model.md](data-model.md) Persistent PR state).
  Implement [data-model.md](data-model.md#constrained-fields) `State.binding`, `State.retries`, `State.repairs`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` shows no duplicate write or reset across pushes, lost receipts, label removal and invalid signatures. Compare label count to setup inventory.

## Phase 3: User Story 1 - Retry transient failures (Priority: P1, MVP)

**Independent test**: One platform job and its required summary fail; the retry passes without a second action or agent.

- [X] T005 [US1] Test mismatched identities, head versus merge, base drift, stale successes, manual partial attempts and duplicate names first in `tooling/tests/test_ci_recovery_github.py`; join workflow, required check, suite, run and attempt-specific jobs and prove the declared revision in `tooling/ci/ci_recovery_github.py` and `tooling/ci/ci_recovery.py` (FR-002–004, FR-011; [data-model.md](data-model.md) Check evidence and Incident).
  Implement [data-model.md](data-model.md#constrained-fields) `Evidence.identity`, `Evidence.revision`, `Evidence.attempt`, `Incident.key`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` rejects wrong events, untrusted workflow changes and stale merge evidence, retaining only the current attributable failure.
- [X] T006 [US1] Test transient and manual retry sequences first in `tooling/tests/test_ci_recovery_github.py`; implement guarded failed-job requests, dependency grouping, prior-attempt reconciliation and confirmed passing outcomes in `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py` (FR-003–005, FR-007; [data-model.md](data-model.md) Transitions).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` records one retry for a custom-named workflow, none for an equivalent manual retry, no independent passing jobs or agent requests.

## Phase 4: User Story 2 - Repair and verify (Priority: P1)

**Independent test**: Start at a failed equivalent retry, simulate duplicate observers and a corrective push, and withhold one review.

- [X] T007 [US2] Test persistent and conflicting step evidence and bounded trusted handoff first in `tooling/tests/test_ci_recovery_github.py`; implement the narrow repair decision and evidence-linked relay in `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py`. Add repair-specific follow-up instructions inside `.github/copilot-instructions.md` and test them in `tooling/tests/test_agent_rules.py` (FR-005–009, FR-011).
  Implement [data-model.md](data-model.md#constrained-fields) `Evidence.failure`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` and `python3 -m unittest discover -s tooling/tests -p 'test_agent_rules.py' -v` pass with one in-scope request, no infrastructure repair, no duplicated rules or approval bypass.
- [X] T008 [US2] Test changed revisions, missing, active and stale reviews first in `tooling/tests/test_ci_recovery_github.py`; implement fresh CI and review verification, one-time missing requests and findings precedence in `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py` (FR-003, FR-005, FR-008–009; [data-model.md](data-model.md) Transitions).
  Implement [data-model.md](data-model.md#constrained-fields) `State.reviews`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` proves no review request before passing CI, no repeated requests and no verified status based on older evidence.

## Phase 5: User Story 3 - Stop and notify (Priority: P1)

**Independent test**: Advance a fake clock across both deadlines and replay identical blockers across multiple observations.

- [X] T009 [US3] Test clock boundaries, budget exhaustion, unavailable runners, uncertain writes, no corrective progress and scope changes first in `tooling/tests/test_ci_recovery.py`; implement deterministic terminal reasons, next actions and count preservation in `tooling/ci/ci_recovery.py` (FR-007–009; [data-model.md](data-model.md) Transitions).
  Implement [data-model.md](data-model.md#constrained-fields) `State.deadline`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` stops at both deadlines and never exceeds lifetime limits, retries an uncertain write or interrupts active work.
- [X] T010 [US3] Test status edits, hostile job text, denied writes and repeated alerts first in `tooling/tests/test_ci_recovery_github.py`; implement safe mobile rendering, distinct-stop mentions via notification helpers and sanitized operator fallback in `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py` (FR-009–011).
  Implement [data-model.md](data-model.md#constrained-fields) `State.alerts`.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` shows one updated comment, one separate alert per stop and no raw log, secret, unintended mention or PR-body edit.

## Phase 6: Integration and documentation

- [X] T011 Add full fake transport replay first in `tooling/tests/test_ci_recovery_github.py` and sweep regressions in `tooling/tests/test_gates.py`; wire a separate protected default-branch recovery job after the sweep in `tooling/ci/triage_sweep.py` and `.github/workflows/sdd-triage-sweep.yml`, with its own per-PR serialization, environment-only signing key, fresh triage and #164 guards and no PR-context waiters. Cover disabled and enabled behavior without setting any live option (FR-001–012).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v`, `python3 -m unittest discover -s tooling/tests -p 'test_auto_continue.py' -v`, `python3 tooling/ci/check_action_pins.py` (quickstart), sweep cases from `tooling/tests/test_gates.py` and pinned actionlint from `.github/workflows/ci.yml` pass with unchanged continuation and triage behavior.
- [X] T012 Document setup, workflow and evidence contract, costs, limits, manual recovery, upgrades and rollback in `docs/setup.md`, `docs/process.md` and `docs/versioning.md`; validate the sample against `tooling/tests/test_ci_recovery.py` and the offline scenarios in `specs/165-automatic-ci-recovery/quickstart.md` (FR-012).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` passes and the sample works offline; manually confirm no setup step enables recovery by default and every blocker has a remedy.

## Dependencies & Execution Order

T001 → T002 → T003 → T004 → US1 (T005 → T006) → US2 (T007 → T008)
→ US3 (T009 → T010) → T011 → T012. Tests share fixtures and production
modules, so no `[P]` commit is safe. Independent replay cases can run in
parallel: US1 head/merge, US2 current/stale reviews, US3 runner/permission
failures. Do not expose a partial recovery path in the sweep.

## Implementation Strategy

First deliver the offline retry MVP, then the repair and stop paths, then
the default-off integration. Keep each task independently green. Observe
the repository's one-phase session boundary and converge before completion.

## Phase 7: Convergence

- [X] T013 Require the repaired-head path in `tooling/ci/ci_recovery_github.py` to apply the same job-level retry proof as `tooling/ci/ci_recovery.py` before requesting reviews or verifying. First replay a failed contributor followed by a skipped contributor and successful summary in `tooling/tests/test_ci_recovery_github.py`. Neither a skipped nor an omitted failed job is a pass (F1, HIGH) per FR-003, FR-008 and SC-003 (partial).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) rejects the false verification and still accepts an actual successful retry.
- [X] T014 Reconcile a later verified manual retry on a stopped head in `tooling/ci/ci_recovery_github.py` without authorizing new automated work, resetting counters, clearing uncertain writes or repeating alerts. First replay a runner stop, unchanged duplicate and then a successful manual retry in `tooling/tests/test_ci_recovery_github.py` (F2, HIGH) per FR-004 and FR-009 (partial).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) shows the fresh manual result with no new retry, repair request or duplicate alert.
- [X] T015 Refresh the signed status and clear stale waiting deadlines in `tooling/ci/ci_recovery_github.py` when an already verified repaired head goes pending and then passes again. First replay that sequence and a duplicate completion in `tooling/tests/test_ci_recovery_github.py` (F3, MEDIUM) per FR-010 and SC-005 (partial).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) shows verified rather than waiting, with no stale timer or repeated edit.
- [X] T016 Include the verified job link for successful manual retries when there is no automatic reservation, using trusted numeric evidence in `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py`. First extend the manual retry replay in `tooling/tests/test_ci_recovery_github.py` (F4, MEDIUM) per FR-010 (partial).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) links the actual retried job and attempt without raw job text, stale evidence or phantom spend.

## Phase 8: Review remediation

Use the [updated contract](contracts/recovery.md) and preserve fixes already
published by review triage. Verify the actual branch before editing. Do not
grant permissions, configure secrets, activate recovery or run live probes.

- [X] T017 Test identity separation and mid-queue opt-out first in `tooling/tests/test_ci_recovery_github.py` and `tooling/tests/test_gates.py`. In `tooling/ci/ci_recovery_github.py` and `.github/workflows/sdd-triage-sweep.yml`, route live variable reads only to the protected `SDD_CI_VARIABLES_TOKEN`, strip all non-selected credentials, reject missing/denied/reused identities and exclude the continuation handoff alongside the review waiter. Preserve `statuses: read`. Correct `docs/setup.md`, `docs/versioning.md` and `CHANGELOG.md` in the same commit (FR-001, FR-005, FR-011–012; [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/167#discussion_r4934572021)).
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v`, `python3 -m unittest discover -s tooling/tests -p test_continuation_wait.py`, `python3 -m unittest discover -s tooling/tests -p test_gates.py -k TriageSweepTest` and `python3 tooling/ci/check_action_pins.py` (quickstart), plus pinned actionlint from `.github/workflows/ci.yml`. Only the reader may read Variables; opted-out, stale and internal dispatches perform no work.
- [X] T018 Verify review-triage coverage of revoked approver access and approved tracked repairs paused during convergence. In `tooling/tests/test_ci_recovery_github.py` reproduce any uncovered cases before correcting `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py`. Keep unfinished untracked work idle, respect human gates and preserve existing deadlines and spent budgets, including later manual attempts (FR-001, FR-005, FR-009–010; [data-model.md](data-model.md#constrained-fields) `Snapshot.gates`, `State.deadline`).
  Settle passing retries at repaired-head verification as well as normal retry clearance, preserving the lifetime count.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) reports lost access to operators, keeps a paused tracked repair bounded, and never starts a duplicate or ages a new manual attempt from a settled retry.
- [X] T019 Verify the inherited-base decision with offline ancestry and repair regressions in `tooling/tests/test_ci_recovery_github.py` before filling any attribution gaps in `tooling/ci/ci_recovery_github.py`. Require evidence for the original failed contributor on a new repaired run, not just a summary (FR-003, FR-005, FR-008; [data-model.md](data-model.md#constrained-fields) `Evidence.revision`, `Evidence.failure`).
  Cover two repair rounds and require every originally failing contributor since the last verified head, grouped by workflow, to pass on the final head.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) accepts proven inherited history, rejects unproven or base-only progress, and prevents skipped or missing repaired jobs from counting as verified.
- [ ] T020 Verify effective required checks and review history in `tooling/tests/test_ci_recovery_github.py`, adding missing failing fixtures first. In `tooling/ci/ci_recovery.py` and `tooling/ci/ci_recovery_github.py` read active base rulesets independently, reconcile current head and merge results by provider and context, retain head-only obligations and respect per-reviewer supersession. Stop on missing evidence or uncertain classic protection. Document verification prerequisites in `docs/setup.md` (FR-003, FR-008, FR-011; [data-model.md](data-model.md#constrained-fields) `Evidence.identity`, `State.reviews`).
  Cover change requests on earlier commits: only dismissal or that reviewer's approval clears a request; both independent bot reviews must still be fresh.
  Check: `python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v` (quickstart) blocks absent or ambiguous requirements and unresolved change requests, accepts proven superseding results and does not repeat reviewer requests.
