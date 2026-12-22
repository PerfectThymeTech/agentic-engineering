# Tasks: Checkpoint code review

**Input**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md),
[contracts/code-review.md](contracts/code-review.md), [research.md](research.md)

Each task is one commit with its failing tests written first. Unless a task
says otherwise, **Check** means `python3 -m unittest discover -s tooling/tests -v`
(`Harness checks` in `.github/workflows/ci.yml`) passes, including the named new
cases. No task changes a live setting, review or ruleset.

## Phase 1: Foundation

- [X] T001 Add the coverage rule in `tooling/ci/code_review.py` with tests in
  `tooling/tests/test_code_review.py` that use real temporary Git repositories
  (FR-004, FR-005). Implement [data-model.md](data-model.md)
  `CompletedReview.author`, `CompletedReview.state`, `CompletedReview.body`,
  `CompletedReview.commit_id`, `Coverage.head`, `Coverage.base`,
  `Coverage.result`, `LedgerChange.front_matter` and `LedgerChange.body`.
  Check: cases cover a clean merge with shifted lines, an edit inside a merge
  commit, a resolved conflict, allowed ledger changes, each kind of material
  ledger change (gate state, approval, edited or removed History, a second
  ledger), a `tasks.md` tick, a missing commit, and error and dismissed reviews.
- [X] T002 Add the request in `tooling/ci/code_review.py` with tests in
  `tooling/tests/test_code_review.py` and a fake `gh` (FR-003, FR-006, FR-007),
  following [the command contract](contracts/code-review.md#command) and
  [data-model.md](data-model.md) `RequestBudget.since`, `RequestBudget.count`,
  `RequestBudget.limit` and the `RequestOutcome` order. Check: draft, pending,
  covered, moved head, uncertain response, readiness request by a person or by
  the bot, a count reset by a new ready event, and a person's first request
  after a return to draft (not counted) each give the expected outcome and at
  most one mutation.

## Phase 2: User Story 1 - One review per completed increment (P1)

**Independent test**: replay one readiness and several bookkeeping pushes; one
automatic request exists.

- [X] T003 [US1] Add the replay of [SC-001](spec.md#measurable-outcomes) and
  duplicate events to `tooling/tests/test_code_review.py`, and document in
  `docs/setup.md` (default-branch ruleset) the optional *Review new pushes*
  switch, its proof and its revert from
  [the plan](plan.md#rollout-and-revert) (FR-001, FR-002, FR-010). Check: the
  replay makes exactly two automatic requests,
  `git diff main -- tooling/repo/rulesets/main.json` is empty (FR-010), and
  `.github/workflows/sdd-spec-review.md` differs from `main` only by the
  readiness guard of T017 (FR-008).

## Phase 3: User Story 2 - One recheck after a consolidated repair (P1)

**Independent test**: a triage round that pushed gives one request; one that
only replied gives none.

- [X] T004 [US2] In the finish job of `.github/workflows/sdd-review-triage.md`,
  make the notifier checkout full (no `sparse-checkout`, `fetch-depth: 0`) and
  add one step after it that runs the request only when `PUSHED_SHA` is set;
  recompile `.github/workflows/sdd-review-triage.lock.yml`. Test the step in
  `tooling/tests/test_gates.py`. Check: also
  `gh aw compile --validate --no-check-update` (CI's gh-aw version) leaves no
  diff; no push means no call, and a failed request leaves the job's result
  unchanged.
- [X] T005 [US2] Use the shared coverage and request in `tooling/ci/ci_recovery.py`
  and `tooling/ci/ci_recovery_github.py`, and make the recover job's checkout
  in `.github/workflows/sdd-triage-sweep.yml` full. While the code review is
  missing, skip only the `SDD gates` check
  ([research R5](research.md#r5-ci-recovery-would-deadlock)). Extend
  `tooling/tests/test_ci_recovery.py` and
  `tooling/tests/test_ci_recovery_github.py`. Check: a red SDD gates alone
  allows the code request; any other failed or missing check blocks it; a
  missing spec review and the final `verified` state still need every check;
  a coverage failure starts no CI repair; `pending` and `covered` add no request.

## Phase 4: User Story 3 - The final material revision is always reviewed (P1)

**Independent test**: a late material edit fails SDD gates; a bookkeeping-only
change passes.

- [X] T006 [US3] Load the reviews in `.github/workflows/sdd-gates.yml` and check
  coverage in `tooling/ci/sdd_gates.py`, using
  [the input and messages](contracts/code-review.md#sdd-gates-input)
  ([data-model.md](data-model.md) `Coverage.reviewed`, `Coverage.reason`), and
  update the check's description in `docs/process.md` (stage 8, checks)
  (FR-005, FR-009). Extend `tooling/tests/test_gates.py`. Check: covered passes;
  late edit, no review and missing input fail with their message; a running
  review gives the same message as a missing one; drafts, exempt pull
  requests, assessments and pull requests without a feature directory are
  unaffected; the merge queue uses the pull request's head; every other gate
  still fails on its own.
- [X] T007 [US3] In `tooling/ci/triage_sweep.py`, rerun SDD gates after a
  completed Copilot review on a ready pull request. Each sweep reruns the
  oldest failed or cancelled gates run from a pull request event whose latest
  attempt started before the latest completed Copilot review, until none is
  left (FR-005, [research R6](research.md#r6-refresh-after-a-clean-review)).
  Don't check labels, and dispatch nothing when no such run exists. Extend
  `tooling/tests/test_sweep_replay.py`. Check: a clean review after two red
  runs and a cancelled one causes one rerun per sweep, oldest first, until all
  three ran again, even after the first one passed and also without `sdd:`
  labels; a rerun that fails again isn't repeated for the same review, but is
  after a newer one; a draft, a running gates run, a moved head, a held run
  and no failed or cancelled run cause none.

## Phase 5: User Story 4 - A bounded number of automatic cycles (P2)

**Independent test**: a fourth automatic request is suppressed with one notice.

- [X] T008 [US4] Post the
  [budget notice](contracts/code-review.md#messages) from
  `tooling/ci/code_review.py`, once per ready cycle, and make
  `tooling/ci/ci_recovery_github.py` wait for the review instead of raising a
  second alert (FR-006). Extend `tooling/tests/test_code_review.py` and
  `tooling/tests/test_ci_recovery_github.py`. Check: triage and recovery
  together post one notice that mentions the maintainers; a new ready cycle can
  post another; a person's request is never blocked, and after a return to
  draft never counted; the head stays "review required".

## Phase 6: Documentation and final check

- [X] T009 Update `docs/process.md` (Copilot code review and review triage),
  `docs/setup.md` (Copilot code reviews and the sweep, including installs
  without `AGENTIC_WORKFLOWS` or Copilot code review), an upgrade note in
  `docs/versioning.md` that ready SDD pull requests now need a covering
  review, and an entry under **Unreleased** in `CHANGELOG.md` that says the
  same. Then follow [quickstart.md](quickstart.md). Check: its commands pass,
  and FR-011's seven scenarios map to named tests, recorded with
  `gates.py log`.

## Phase 7: Remediation of review round 1

**Independent test**: each escalated case from review round 1 has a failing
replay first, then passes.

- [X] T010 [US3] Block coverage on an outstanding Copilot change request in
  `tooling/ci/code_review.py`, with the SDD gates message from
  [the contract](contracts/code-review.md#messages) (FR-005), following
  [data-model.md](data-model.md) `ChangeRequest`. Extend
  `tooling/tests/test_code_review.py` and `tooling/tests/test_gates.py`.
  Check: an older clean review with a newer change request is "review
  required"; a later Copilot approval or a dismissal clears it; a later
  comment-only review doesn't; a later error review keeps the older coverage;
  a dismissed approval never counts; a reviewed commit that isn't an ancestor
  still fails.
- [X] T011 [US2] Bind triage's request to its round in
  `tooling/ci/code_review.py` (`--before`, `--after`) and pass the lock job's
  starting head and `PUSHED_SHA` from `.github/workflows/sdd-review-triage.md`,
  then recompile `.github/workflows/sdd-review-triage.lock.yml` with gh-aw
  v1.4.8 (FR-003), following [data-model.md](data-model.md) `RoundChange` and
  the `RequestOutcome` order. Extend `tooling/tests/test_code_review.py`,
  `tooling/tests/test_sweep_replay.py` and `tooling/tests/test_gates.py`.
  Check: a ledger-only round on a head that already lacks coverage gives
  `bookkeeping` and no request; a push by someone else before the first read
  gives `moved`; a missing starting head gives `unproven`; a material round
  requests once; a failed comparison counts as material.
- [X] T012 [US1] Serialize the two requesters per pull request: move triage's
  request into a `request_review` job and put it and the sweep's `recover` job
  in the concurrency group `sdd-code-review-pr-<N>` with
  `cancel-in-progress: false` and `queue: max` in
  `.github/workflows/sdd-review-triage.md` (recompiled lock) and
  `.github/workflows/sdd-triage-sweep.yml`; make `request` re-read its
  evidence before the notice and the request (FR-003, FR-006, FR-007). Extend
  `tooling/tests/test_code_review.py`, `tooling/tests/test_ci_recovery_github.py`
  and `tooling/tests/test_gates.py`. Check: a review or request that lands
  between the first read and the write prevents the request; two exhausted
  callers in turn post one notice; the readiness fallback with the native
  request already present gives `pending`; both workflows name the same group
  and neither gains a permission.
- [X] T013 [US3] Refresh SDD gates for ready fork pull requests after a
  completed Copilot review through check-only logic in
  `tooling/ci/triage_sweep.py` and, if needed, `.github/workflows/sdd-triage-sweep.yml`
  (FR-005, US3.4). Extend `tooling/tests/test_sweep_replay.py`. Check: a fork
  with a clean review reruns only its existing failed SDD gates run and
  dispatches no triage, wait or recovery; a fork with no eligible run, a
  draft fork and a moved head cause nothing; same-repository behavior is
  unchanged.
- [X] T014 Update `docs/process.md`, `docs/setup.md` and the **Unreleased**
  entry in `CHANGELOG.md` for change requests, round-bound requests, the shared
  group and fork refresh, then follow [quickstart.md](quickstart.md). Check:
  its commands pass, and the new cases are added to FR-011's mapping with
  `gates.py log`.

## Dependencies and delivery

T001 → T002 → T003 → T004 → T005 → T006 → T007 → T008 → T009. Phase 7 runs
T010 → T011 → T012 → T013 → T014 after them. T006 needs only
T001 and T007 only T001, but shared test files and documents make parallel
pushes unhelpful, so no task is marked `[P]`. The whole set ships in one pull
request: the blocking check (T006) without the recovery fix (T005) would
deadlock CI recovery. US3 is the smallest useful part on its own; US1's saving
starts only with the separately authorized ruleset switch.

## Phase 8: Convergence

- [X] T015 CRITICAL: Make triage's write-enabled `request_review` job check
  out and run only the default branch's `tooling/ci/code_review.py`, never the
  pull request's copy, in `.github/workflows/sdd-review-triage.md` and its
  lock, with a regression test in `tooling/tests/test_gates.py` per
  Constitution VI (contradicts)

## Phase 9: Remediation of review round 6

- [X] T016 [US4] Make `request` in `tooling/ci/code_review.py` stop with
  `blocked` while Copilot's change request is outstanding unless the live head
  proves a material repair since that request's commit (plan item 11, data
  model `Repair`), before `exhausted` and in the re-read before writing; let
  `request_review` in `tooling/ci/ci_recovery_github.py` treat `blocked` as no
  request (FR-003, FR-005). Extend `tooling/tests/test_code_review.py`. Check:
  with a change request outstanding, an unchanged head, a ledger-only head and
  an unproven head (missing or rewritten reviewed commit, failed comparison)
  give `blocked` with no request, no budget count and no notice, also at the
  limit; a triage round whose pushed commit isn't the head still gives
  `moved`; a proven material repair requests once, still subject to
  `pending`, `covered` and `exhausted`; coverage stays `review required`
  after that request. Say in `docs/process.md` and the **Unreleased** entry
  in `CHANGELOG.md` that automation re-requests during a change request only
  after a proven repair. Add the cases to FR-011's mapping with `gates.py log`.

## Phase 10: Remediation of spec review 6465362733

T017 and T018 don't depend on each other. T018's code was authorized and
committed before this phase; T017 waits for approval.

- [X] T017 [US1] Add the readiness guard (plan item 12,
  [contract](contracts/code-review.md#readiness-guard)) as a
  `safe-outputs.steps` script in `.github/workflows/sdd-spec-review.md` and
  recompile its lock (FR-001, FR-008). Test the workflow's own script in
  `tooling/tests/test_gates.py`. Check: with no Copilot request or review the
  proposal stays; a pending request, a completed review and a failed review
  each remove it; a failed read removes it with a warning; every other output
  is unchanged in all cases; without a proposal nothing is read or changed;
  the script's logins equal `COPILOT_REVIEWERS`; in the lock the step runs
  after detection and before the outputs are written, and the job's
  permissions equal `main`'s. Also
  `gh aw compile --validate --no-check-update` leaves no diff. Say in
  `docs/process.md` (stage 8) that the spec review requests Copilot only if no
  request is pending and no review exists. Add the **Unreleased** entry in
  `CHANGELOG.md` and the readiness cases to FR-011's mapping with
  `gates.py log`.
- [X] T018 [US2] Bind CI recovery's request and notice to the verified head,
  don't repeat an automatic request whose review failed (data model
  `FailedAttempt`), and rerun a fork's gates run only with proven ownership
  (plan item 13) in `tooling/ci/code_review.py`,
  `tooling/ci/ci_recovery_github.py`, `tooling/ci/triage_sweep.py` and
  `.github/workflows/sdd-triage-sweep.yml` (FR-003, FR-005). Extend
  `tooling/tests/test_code_review.py`,
  `tooling/tests/test_ci_recovery_github.py` and
  `tooling/tests/test_sweep_replay.py`. Check: a head that moved after
  verification gives neither a request nor a notice; a failed review of the
  live head isn't requested again and isn't coverage, while a person's
  request or a new material head works as before; a shared commit without
  links, another pull request's link and an unknown source cause no fork
  rerun; a manual run for one pull request reruns no other fork's gates. Say
  what a person does with an ambiguous fork run in `docs/setup.md`, add the
  **Unreleased** entry in `CHANGELOG.md`, and add the cases to FR-011's
  mapping with `gates.py log`.

## Phase 11: Remediation of review finding E5023292708

T019 waits for approval. It extends T007 and T013: their check that a pull
request without a failed or cancelled run gets no rerun still holds unless a
Copilot change request is outstanding.

- [ ] T019 [US3] Refresh SDD gates after a Copilot change request and after
  its dismissal (plan item 14) in `tooling/ci/triage_sweep.py`, for forks and
  same-repository pull requests, following [data-model.md](data-model.md)
  `GatesRefresh.since` and `GatesRefresh.run` (FR-005, US3.6). Write the
  failing cases first in `tooling/tests/test_sweep_replay.py`. Check, for a
  fork and a same-repository pull request: a change request after a passed run
  reruns the newest run once, and the next sweep reruns nothing, also after a
  later comment-only or error review; a newest failed or cancelled run from
  before the change request also reruns once; a newest run that started after
  it, an active run and a moved head cause none; a Copilot-started review run
  doesn't count as the newest; dismissing the change request reruns the failed
  run once; dismissing the approval that superseded it reruns the passed run
  once; a dismissed person's review changes nothing; a draft causes none and
  this refresh never dispatches a run. For a fork also: another pull request's newer
  run, or one that may be another's, is neither rerun nor hides the stale
  pass, and a manual run for one pull request reruns no other fork's gates.
  Existing refresh and coverage tests pass unchanged, and
  `python3 -m unittest discover -s tooling/tests` passes. Describe the refresh
  and its limits in `docs/setup.md` and `docs/process.md`, extend the
  **Unreleased** entry in `CHANGELOG.md`, and add the cases to FR-011's
  mapping with `gates.py log`.
