# Tasks: Enforce spec findings without inline threads

**Input**: [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/review.md), [research](research.md) and [quickstart](quickstart.md).

Each checkbox is one pushed commit. Write the test first within each
implementation task. T001 is the only intentional red commit. Paths are
repository-relative. Test commands below come from quickstart steps 1–3.
For each workflow change also run the applicable Harness checks from
`.github/workflows/ci.yml`: actionlint on non-lock workflows and
`python3 tooling/ci/check_action_pins.py` must pass. For each gh-aw source
change run `gh aw compile`, commit its generated `.lock.yml` alongside it
and confirm `gh aw compile --validate --no-check-update` leaves it unchanged.
Record observations in ledger history or on the PR, never in this file.

## Phase 1: Setup — reproduce #175

- [X] T001 Add `tooling/tests/test_spec_findings.py` using the existing
  `tooling/ci/sdd_gates.py` CLI with an offline complete ready ledger, no
  unresolved threads or lock, prior green, and a review snapshot file
  (`SPEC_REVIEW_SNAPSHOT`) for two same-head trusted body-only MAJOR items.
  `python3 -m unittest -v tooling.tests.test_spec_findings` must fail because
  the gate returns success instead of two actionable blockers, not because
  setup or imports fail. T002 restores green with this exact check.

## Phase 2: Foundation — evaluate review evidence

- [X] T002 Restore T001 by consuming the snapshot in `tooling/ci/sdd_gates.py`
  and implementing the pure scope, record and severity checks in
  `tooling/ci/spec_findings.py` (FR-001–005). Extend
  `tooling/tests/test_spec_findings.py` for all scope combinations, explicit
  empty sets, lower-severity advice vs change, contradictory verdicts,
  duplicate keys, truncation and hostile text. Follow `data-model.md`
  `Review target.repository ID`, `Review target.PR number`, `Review target.source branch`,
  `Review target.full head SHA`, `Review target.eligibility`, `Publication.verdict`,
  `Publication.count`, `Publication.finding list`, `Finding.intent`,
  `Finding.severity`, `Finding.requirement or location` and `Finding.rationale`.
  `python3 -m unittest -v tooling.tests.test_spec_findings` passes: two distinct
  rows, invalid evidence blocked, clean and excluded cases unchanged.

## Phase 3: US1 — see every change once (P1, MVP)

**Independent test:** Replay the published review with and without one mirror.
Count two blockers both times; keep advisory notes separate.

- [X] T003 [US1] Test then implement the v1 reader and history reconciliation
  in `tooling/tests/test_spec_findings.py` and `tooling/ci/spec_findings.py`.
  Follow `data-model.md` `Publication.attempt`, `Publication.GitHub review ID and URL`,
  `Publication.body digest`, `Publication.finding list`,
  `Publication.published inline IDs`, `Finding.PR-local stable ID`,
  `Finding.source review and local key`, `Finding.prior_id` and `Finding.optional thread root`.
  Verify one-to-one links to open findings on the same PR; retain omitted
  open items and reject unknown, duplicate, conflicting, closed or foreign IDs.
  `python3 -m unittest -v tooling.tests.test_spec_findings` passes for legitimate
  body-only items, matched, unrelated and missing mirrors, conflicting IDs,
  stale, edited, forged and replayed sources, incomplete pages and expired receipts.
- [X] T004 [US1] In `tooling/tests/test_gates.py` and `tooling/tests/test_spec_findings.py`
  cover the proposed and actual review. Update `.github/workflows/sdd-spec-review.md`
  and `tooling/ci/spec_findings.py` for detected-output validation, bot COMMENT,
  anchor fallback and read-back. Revalidate `data-model.md` `Finding.prior_id`
  before and after publication. Upload the contract's immutable attempt manifest
  before processing; in `start_triage` verify its origin, target, reservation,
  record digest, count and mirror keys and digests against the actual review
  before issuing a separate receipt. Test missing, mismatched and replayed
  manifests and invalid carry-forward links. Keep Copilot review independent.
  `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_spec_findings`
  passes: only a complete matching publication is usable, including overflow
  beyond 30 inline slots. Inspect the compiled review schema and step order.
- [X] T005 [US1] Test and wire live paginated collection to the gate in
  `tooling/ci/triage_sweep.py`, `tooling/ci/sdd_gates.py` and
  `.github/workflows/sdd-gates.yml` with `tooling/tests/test_gates.py` and
  `tooling/tests/test_spec_findings.py` (FR-001–005). Validate origin with
  trusted code, require the snapshot for eligible PRs and preserve thread
  and lock checks. Bind `data-model.md` `Review attempt.target` and
  `Publication.attempt` to the live source and render `Evaluation.target`,
  `Evaluation.blockers`, `Evaluation.advice` and `Evaluation.recovery`.
  `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_spec_findings`
  passes with count and revision first, safe ID/actor/action/index rows,
  fallback instructions and no double counting or skipped evidence.

## Phase 4: US2 — protect the revision being merged (P1)

**Independent test:** Replay overlapping push, review and queue events with
fake time. No earlier pass can authorize an unreviewed revision.

- [X] T006 [US2] Test and implement attempt reservation and required-run
  selection in `tooling/tests/test_sweep_replay.py`, `tooling/ci/triage_sweep.py`
  and `tooling/ci/spec_findings.py`. Follow `data-model.md`
  `Review attempt.target`, `Review attempt.request ID`, `Review attempt.trusted workflow ID`,
  `Review attempt.run ID and attempt`, `Review attempt.expected checkout`,
  `Evaluation.target` and `Evaluation.required run and attempt`. For replacement
  admission, match the current required PR and active queue checks to new
  attempts that failed for this reservation with no competing success.
  `python3 -m unittest -v tooling.tests.test_sweep_replay`
  passes for matching successes, failures, active runs, missing permission,
  same-SHA different PR, lost responses and a bounded retry with no duplicate dispatch.
- [X] T007 [US2] Cover pre-publication invalidation, late completions and
  queue membership in `tooling/tests/test_gates.py` and `tooling/tests/test_spec_findings.py`.
  Update `.github/workflows/sdd-gates.yml`, `tooling/ci/sdd_gates.py` and
  `tooling/ci/spec_findings.py` for the final live comparison, isolated
  concurrency and queued ledger vs reviewed PR head (FR-006–007;
  `data-model.md` `Evaluation.queue ref and SHA if applicable`, `Evaluation.snapshot digest`).
  Fail each pending reservation explicitly, binding the cause to its
  `data-model.md` `Review attempt.request ID`, `Evaluation.target` and
  `Evaluation.required run and attempt` for the coordinator to verify.
  `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_spec_findings`
  passes: stale, pending and ambiguous evidence cannot pass, including squash groups.
- [X] T008 [US2] Exercise `tooling/tests/test_sweep_replay.py` and
  `tooling/tests/test_gates.py` before wiring the serialized coordinator in
  `.github/workflows/sdd-triage-sweep.yml`, `tooling/ci/triage_sweep.py`,
  `.github/workflows/sdd-spec-review.md` and `.github/workflows/sdd-review-triage.md`.
  Route ready, push, explicit recovery and bot completion through the scheduling
  contract; retain fork, actor, round, token and protected-path constraints.
  Recheck the reservation and all live targets before replacement dispatch.
  Require T006–T007's completed failures and no competing success. Test
  queued, running, stale, unrelated, conflicting and ambiguous results:
  stop on unprovable admission and request a fresh event or queue rebuild.
  `python3 -m unittest -v tooling.tests.test_sweep_replay tooling.tests.test_gates`
  passes: one automatic review on the latest eligible head, no duplicate
  after triage or delayed events, no replacement before confirmed failures,
  effective rerun after publication and manual instructions on failure.

## Phase 5: US3 — act on findings without anchors (P1)

**Independent test:** Close one item with verified remediation and another
with a reasoned human rejection. Verify the history and 2 → 1 → 0 count.

- [X] T009 [US3] Add mixed thread/finding snapshot tests to
  `tooling/tests/test_triage_decisions.py`, then extend `tooling/ci/triage_decisions.py`
  and `tooling/ci/triage_sweep.py` for one index, stable IDs and the existing
  grouped command grammar (FR-003, FR-009; `data-model.md` `Disposition.finding`, `Disposition.actor`,
  `Disposition.action`, `Disposition.source snapshot`, `Disposition.source link`).
  `python3 -m unittest -v tooling.tests.test_triage_decisions` passes: stale,
  edited, unauthorized, ambiguous, blanket, replayed or reasonless selections
  authorize nothing; a valid named rejection works even for BLOCKING.
- [X] T010 [US3] Test triage-first handling in `tooling/tests/test_gates.py`
  and `tooling/tests/test_triage_decisions.py`; update `tooling/ci/triage_sweep.py`,
  `tooling/ci/triage_decisions.py` and `.github/workflows/sdd-review-triage.md`
  for threadless pre-check, lock, snapshot, routing, guarded safe outputs and
  keyed summary audit (FR-008–009; `data-model.md` `Disposition.finding`,
  `Disposition.source snapshot`, `Disposition.actor`, `Disposition.action` and
  `Disposition.source link`). `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_triage_decisions`
  passes: clear allowed fixes first; scope, protected changes, assessment
  verdict/evidence and exhausted limits escalate. No fabricated replies,
  autonomous dismissals or verification-only pushes.
- [X] T011 [US3] Test and reconcile actual outcomes in `tooling/tests/test_spec_findings.py`,
  `tooling/ci/spec_findings.py`, `tooling/ci/triage_sweep.py` and
  `tooling/ci/sdd_gates.py` per `data-model.md` `Disposition.finding`,
  `Disposition.reason or proof`, `Disposition.verified revision and time`
  and `Finding.prior_id`. Replay valid one-to-one same-PR links once;
  invalid links never transfer dismissals or erase unreferenced open items.
  `python3 -m unittest -v tooling.tests.test_spec_findings`
  passes for the full count sequence, matching-patch proof, handoff,
  withdrawal, invalid dismissal, partial publication, mirrored open threads,
  independent checks and same-head legacy recovery without erasing open items.

## Phase 6: Rollout and verification

- [X] T012 Document FR-010 in `docs/process.md`, `docs/setup.md`,
  `docs/assessment.md` and `CHANGELOG.md`. Walk through quickstart steps
  4–5 on paper: identify eligibility, required vs advisory policy, next
  actor, safe upgrade order, failed start and legacy re-review recovery
  without any extra permission or ruleset edit.

The [follow-up regressions](research.md#regression-evidence) precede final
verification. Keep T013's ID and execute in file order.

- [X] T014 [US2] First reproduce rejection of the #187 queue ref in
  `tooling/tests/test_spec_findings.py`, then correct membership checks in
  `tooling/ci/spec_findings.py` (FR-007; `data-model.md` `Review target.full head SHA`,
  `Evaluation.queue ref and SHA if applicable`). Run quickstart step 1's
  `python3 -m unittest -v tooling.tests.test_spec_findings`: the fixture
  passes with distinct head, parent and queue commit, independent of the
  current base SHA. Missing, ambiguous, malformed or mismatched live
  entry, PR head, ref or queue commit must block a queue evaluation.
- [X] T015 [US1] First reproduce missing receipt with #190's publisher
  reference in `tooling/tests/test_spec_findings.py`, then fix read-back
  and collection in `tooling/ci/spec_findings.py` (FR-002, FR-005;
  `data-model.md` `Publication.attempt`, `Publication.body digest`).
  Run quickstart step 1's `python3 -m unittest -v tooling.tests.test_spec_findings`:
  a matching structured fixture gets a verified receipt; reject arbitrary,
  foreign or repeated suffixes and incorrect bot, run, attempt, target
  or manifest. Preserve valid existing footer formats.
- [X] T016 [US2] First reproduce PR-only dispatch after queue entry and ref
  disappear in `tooling/tests/test_sweep_replay.py`. Persist and revalidate
  `data-model.md` `Review attempt.reserved check targets` in
  `tooling/ci/spec_findings.py` and `tooling/ci/triage_sweep.py` (FR-006–007).
  Run `python3 -m unittest -v tooling.tests.test_sweep_replay` (quickstart
  step 2): during polling, across sweeps and at admission, missing or changed
  targets, stale attempts, unrelated failures and competing successes stop
  dispatch with recovery. Only matching completed failures for all reserved
  targets permit one dispatch. Cover unchanged PR-only reservations too.
  Test the admission prerequisite in `tooling/tests/test_gates.py`: run
  `python3 -m unittest -v tooling.tests.test_gates.GateScriptsSourceTest`
  (quickstart step 2). With an eligible ready PR and no trusted reader,
  `.github/workflows/sdd-gates.yml` must fail without PR code fallback.
- [X] T013 Run [quickstart](quickstart.md) steps 1–4 after T014–T016.
  Replay 2 → 2 → 1 → 0 with gate
  exits, actionable instructions and bot silence. Verify normal hosted CI
  including `python3 -m unittest discover -s tooling/tests -v` and remaining
  Harness checks in `.github/workflows/ci.yml` pass with no generated drift.
  Record results, run and revision in ledger history or the PR. For T013
  and convergence report live GitHub enforcement as **not verified**;
  no live test PR or queue exercise. Keep rollout separate (step 5).

## Phase 7: US2 — install inactive, enforce only on opt-in (P1)

**Independent test:** [Installation regression](quickstart.md#installation-regression-phase-7)
for US2 scenarios 5 and 7–9. The completed structured tasks above apply
to active mode. Keep the branch draft; no deployment between tasks.

- [X] T017 [US2] First reproduce the unintended reader requirement for a
  ready PR and merge group in `tooling/tests/test_gates.py` using the
  pre-install `d9373d3` baseline. Exercise the workflow steps and CLI.
  Add routing failures to `tooling/tests/test_spec_findings.py`,
  `tooling/tests/test_sweep_replay.py` and `tooling/tests/test_triage_decisions.py`;
  explicitly enable both switches in existing active fixtures, including T016.
  Implement [activation](contracts/review.md#activation) as one consistent
  change (FR-001, FR-011; `data-model.md` `Review target.eligibility`).
  Update `tooling/ci/sdd_gates.py`, `tooling/ci/triage_sweep.py`,
  `.github/workflows/sdd-gates.yml`, `.github/workflows/sdd-triage-sweep.yml`,
  `.github/workflows/sdd-spec-review.md`, `.github/workflows/sdd-review-triage.md`
  and regenerate both sibling `.lock.yml` files. Expose the opt-in protocol
  in the workflow definitions and locks for T018. Cover native vs reserved
  prompts, triggers, helper loads, publication guards and finish routing.
  Run `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_spec_findings tooling.tests.test_sweep_replay tooling.tests.test_triage_decisions`
  (quickstart step 2) and the workflow checks above. Require baseline exits,
  both independent reviews, same-head suppression, triage, notices, lock
  and thread blockers with zero structured work when inactive. Reject
  stale structured inputs without consuming decisions or deleting history.
- [X] T018 [US2] First demonstrate stale or incompatible trusted support
  on an opted-in PR and queue in `tooling/tests/test_gates.py`,
  `tooling/tests/test_spec_findings.py` and `tooling/tests/test_sweep_replay.py`.
  Check the trusted revision and component compatibility per the
  [contract](contracts/review.md#activation) in `.github/workflows/sdd-gates.yml`,
  `tooling/ci/spec_findings.py` and `tooling/ci/triage_sweep.py` before
  success and dispatch (FR-001, FR-005–007; `data-model.md` `Evaluation.target`,
  `Evaluation.recovery`, `Review attempt.trusted workflow ID`).
  Run `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_spec_findings tooling.tests.test_sweep_replay`
  (quickstart step 2) and workflow checks above. Require actionable failure
  for each missing or mismatched component, mid-run revision changes,
  PR-supplied substitutes, missing evidence and failed reviews. Matching
  components retain T014–T016 and all active review behavior.
- [X] T019 [US2] Verify SC-001–005 using `quickstart.md` steps 1–4 and
  the installation regression, including silent 2 → 2 → 1 → 0 replay,
  both check targets, switches, exclusions, rollback and retained items.
  Walk `docs/setup.md`, `docs/process.md`, `docs/assessment.md` and
  `CHANGELOG.md` against both routes (FR-010): no implicit activation,
  stale green, lost finding or extra permission in the instructions.
  Require normal hosted CI at the implementation revision, including
  `python3 -m unittest discover -s tooling/tests -v` and pinned compilation
  without lock drift. Log revision, run, attempt and results in ledger
  history or the PR. Live GitHub enforcement: **not verified**. No separate
  test PR, queue exercise, merge or settings changes for convergence.

## Phase 8: US3 — retain findings across review attempts (P1)

**Independent test:** Lose a prior publication's artifacts between
reservations. A verified replacement may restore readiness only when the
authenticated reservation record proves complete coverage and every
outstanding finding is carried forward or verified disposed.

- [x] T020 [US3] Test then implement persistence of the complete outstanding
  change-finding set in the bot-owned reservation record (`data-model.md`
  `Outstanding-finding record`) and carry it in
  `Review attempt.complete outstanding-finding record` (`data-model.md`) at
  verified publication in
  `tooling/ci/spec_findings.py` and
  `tooling/ci/triage_sweep.py`, with regressions in
  `tooling/tests/test_spec_findings.py` and
  `tooling/tests/test_sweep_replay.py`. Bind the record to the verified
  receipt and live repository, PR, target and request; validate bot
  authorship, schema, explicit completeness, count and canonical digest.
  Carry every unresolved item across reservations, including an explicit
  complete empty set. Enforce the 65,000-byte reservation-comment bound
  without truncation. Test restoring complete history from verifiable
  publication evidence when the reservation record is unavailable. If
  restoration cannot establish completeness, require an authorized human's
  explicit, attributed reconciliation of the complete known set through #154
  triage and verify that the trusted coordinator persists the complete
  record before a fresh review. Reject unauthorized, unattributed or
  incomplete reconciliations; absent, malformed, unauthenticated, incomplete
  or over-capacity state remains blocked with recovery. Run
  `python3 -m unittest -v tooling.tests.test_spec_findings tooling.tests.test_sweep_replay`
  (quickstart history-retention regression): artifact loss preserves all
  previously verified open findings, complete publication evidence restores
  history, only an authorized complete reconciliation is persisted before
  re-review, and unauthorized, unattributed, partial or corrupted records
  never become an empty set.
- [x] T021 [US3] Test then separate historical retention from current
  publication readiness in `tooling/ci/spec_findings.py` and
  `tooling/ci/triage_sweep.py`, covering expired manifests and failed or
  partial earlier publications in `tooling/tests/test_spec_findings.py`
  and `tooling/tests/test_sweep_replay.py`. Allow a verified replacement to
  supersede unavailable attempts only when T020's authenticated record
  proves complete coverage and the replacement preserves or verifies every
  open item. Missing, incomplete, untrusted or over-capacity history and
  known findings absent from the record remain blocking. Run
  `python3 -m unittest -v tooling.tests.test_spec_findings tooling.tests.test_sweep_replay`
  (quickstart history-retention regression): complete history permits a
  valid replacement; incomplete history and unaccounted partial publications
  block with actionable reconciliation instructions unless the complete set
  is first restored from verifiable publication evidence or explicitly
  reconciled through authorized, attributed #154 triage and persisted by the
  trusted coordinator.
- [x] T022 [US3] Update `docs/setup.md` and
  `specs/175-gate-spec-findings/quickstart.md` for recovery from expired
  manifests, failed or partial publication, and missing or incomplete
  reservation history. Direct maintainers to restore the complete set from
  verifiable publication evidence first, then use authorized, attributed
  #154 reconciliation only if needed; a trusted coordinator must persist the
  complete set before fresh review, and unresolved completeness stays blocked.
  Manually verify the rollout heading, links, activation order and recovery
  steps against `contracts/review.md`: the procedure remains actionable and
  never directs users to activate enforcement, change settings or treat
  missing evidence as success.

## Dependencies and execution order

T001 → T002 → US1 (T003–T005) → US2 (T006–T008) → US3 (T009–T011)
→ T012 → T014 → T015 → T016 → T013. Keep task order within stories. US1 is the offline MVP,
not a deployable intermediate state. US2 uses its verified snapshots;
US3 needs both the identity and refresh paths. After T013 and renewed
approval, T017 → T018 → T019; run the independent mode cases in parallel,
not the pushes. The review-history decision reopens the design after
convergence: implement T020 → T021 → T022 only after fresh analysis and
explicit approval, then converge and rerun the full hosted CI verification.

## Parallel opportunities and implementation strategy

No independent `[P]` pushes: validators, workflows and fixtures overlap.
Within each story, run independent checks concurrently: US1 schema and
mirror cases, US2 scheduling and queue replays, US3 decision and evidence
cases. Validate each increment before the next. Release only the complete
contract with its compiled workflows, operator guidance and verified checks.

## Phase 9: Convergence

T023–T024 supersede the earlier recovery wording in completed T020–T022;
those tasks document work under the previous design, not approval of this
revision. Execute T023 before T024, only after renewed approval.

- [X] T023 [US3] Test then implement the revised `contracts/review.md`
  recovery and rendering contract in `tooling/ci/spec_findings.py`,
  `tooling/ci/triage_sweep.py`, `tooling/ci/triage_decisions.py` and affected
  workflows as needed. Follow `data-model.md`
  `Outstanding-finding record.repository and PR`,
  `Outstanding-finding record.predecessor record`,
  `Outstanding-finding record.verified receipt or authenticated retained evidence per finding`,
  `Outstanding-finding record.source target and request per finding`,
  `Outstanding-finding record.completeness marker`,
  `Outstanding-finding record.count`, `Outstanding-finding record.canonical digest`,
  `Outstanding-finding record.finding identities and source digests`,
  `Outstanding-finding record.mirror root IDs and digests`,
  `Outstanding-finding record.closure history and evidence`,
  `Outstanding-finding record.latest trusted coordinator edit`,
  `Disposition.source link` and `Disposition.reason or proof`.
  Verify the latest coordinator edit, retained mirror identities against live
  comments, and closure sources, actors and reason digests; reopen or block
  when proof is withdrawn. Do not truncate the 65,000-byte record. When both
  receipt and authenticated reservation are lost, block until original
  authenticated evidence is restored; retain verified recovery when
  sufficient trusted evidence survives. Use one pinned-publisher-compatible
  renderer before hashing and on read-back of reasons, review records and
  mirrors; retain original decision links and raw-reason digests.
  Implement pass-8 legacy boundaries: permit fresh-review replacement only
  with authenticated evidence of the original pre-structured revision and
  publication plus proof that no later structured history or open finding
  is discarded; missing records, age or an empty listing are insufficient.
  Treat a reservation edit as lookup aid only and require independent
  verification of the exact current record and its repository, PR, revision,
  request, run and attempt binding. Do not accept bot authorship, editor
  metadata, timestamp or recomputable digest as proof.
  Reconcile the review-triage source merge and regenerate both affected
  lock files with the pinned gh-aw compiler; verify no merge markers or
  generated drift (preserve #223). Accept the exact pinned caller marker
  `[gh-aw-workflow-call-id]: # "<percent-encoded-owner/repo/sdd-spec-review>"`
  only with valid run and attempt validation; reject foreign, extra,
  malformed, truncated or mismatched forms.
  Cover receipt and reservation loss, valid surviving evidence, unverified
  editor and recomputed digest, live mirror mismatch, withdrawn or incomplete
  closure evidence, edited or conflicting reviews, persistence failure,
  replay and over-capacity; include underscores, team mentions, code spans
  and altered publisher text in
  `tooling/tests/test_spec_findings.py`, `tooling/tests/test_sweep_replay.py`
  and `tooling/tests/test_triage_decisions.py`. Run
  `python3 -m unittest -v tooling.tests.test_spec_findings tooling.tests.test_sweep_replay tooling.tests.test_triage_decisions`
  and record results in ledger history: sufficient verified evidence preserves
  findings and mirror routing, invalid or incomplete history blocks, and
  identical publisher-rendered content round-trips without accepting edits.
  (US3/AC3, FR-003, FR-005, FR-008–009)

- [X] T024 [US3] Update `docs/setup.md` for the revised recovery
  contract after T023. Describe required original evidence, latest-edit and
  mirror/closure verification, coordinator read-back, failure and escalation
  paths, the deferred alternative provenance mechanism and retention limits;
  never direct a maintainer to activate enforcement or infer completeness.
  Check its recovery procedure against `contracts/review.md` and
  `quickstart.md`: unavailable or unverifiable evidence stays blocked.

## Phase 10: Convergence

The pass-10 decision supersedes the legacy fresh-review clause in completed
T023; T026 applies the revised fail-closed boundary. T025's receipt-backed
recovery remains in scope.

- [X] T025 [US3] First test a listed-but-expired historical manifest with a
  still-valid authenticated receipt and complete retained coverage in
  `tooling/tests/test_spec_findings.py` and
  `tooling/tests/test_sweep_replay.py`, then update
  `tooling/ci/spec_findings.py` to recover from the receipt after verifying
  its source review, publishing run and attempt, target, complete coverage,
  live mirrors and closures. Do not fail solely because the corresponding
  manifest expired when the receipt and retained evidence suffice; expired
  or missing receipts, mismatched bindings, incomplete coverage or conflicting
  history must remain blocked. Run the targeted finding and sweep suites and
  record results in ledger history. (FR-005, FR-007; partial)

- [X] T026 [US3] First test irreconcilable legacy history in
  `tooling/tests/test_spec_findings.py` and `tooling/tests/test_sweep_replay.py`:
  a fresh review, bot identity, timestamps and a complete-looking listing
  must not replace missing history or clear known findings. Then make any
  necessary changes in `tooling/ci/spec_findings.py`,
  `tooling/ci/triage_sweep.py` and `docs/setup.md` so the result remains
  blocked with explicit instructions to restore original authenticated
  evidence. Do not assume evidence exists or add an alternative verifier.
  Preserve known findings and T025's receipt-backed recovery when sufficient
  authenticated evidence survives. Run
  `python3 -m unittest -v tooling.tests.test_spec_findings tooling.tests.test_sweep_replay`;
  the legacy cases remain blocked with recovery diagnostics and the T025
  recovery regression passes. Record results in ledger history.
  (FR-010, SC-004, US3/AC3)

## Phase 11: Convergence

For each task, reproduce the failure offline first, run the affected suites
from quickstart step 2 and record results in ledger history. Keep enforcement
off and follow the workflow and lock checks above.

- [X] T027 [US2] Require verified persistence before gate success in
  `tooling/ci/spec_findings.py` and `tooling/ci/triage_sweep.py`. Replay PR
  and queue evaluations in `tooling/tests/test_spec_findings.py` and
  `tooling/tests/test_sweep_replay.py` before and after coordinator read-back.
  Missing, prior-only, over-capacity or failed writes must block, even for a
  clean review. Refresh both checks after independently verifying the saved
  current coverage, findings and closures, without redispatching the review.
  (FR-005–007, plan step 3, T020; contradicts)
- [X] T028 [US1] Verify candidate run origin before classifying missing
  artifacts in `tooling/ci/spec_findings.py`. In
  `tooling/tests/test_spec_findings.py`, show that a copied footer pointing
  to a demonstrably unrelated CI run cannot block or satisfy a valid review;
  genuine missing history and uncertain provenance must still block.
  (FR-005, US1/AC1; partial)
- [X] T029 [US3] Authenticate retained fix audits against their recorded
  revision separately from current applicability in `tooling/ci/triage_sweep.py`
  and `tooling/ci/spec_findings.py`. Replay a push after a persisted fix in
  `tooling/tests/test_spec_findings.py`: preserve verified history, reopen
  for verification without current proof, and never credit withdrawn evidence
  or an unrelated green check. (FR-007–008, T023; partial)
- [X] T030 [US3] Reconstruct verified mirror completions consistently in
  `tooling/ci/triage_sweep.py` during dispatch, preparation and output checks.
  In `tooling/tests/test_sweep_replay.py`, dismiss an escalated mirrored
  finding then process a second finding: unchanged evidence must preserve
  the selection; changed or missing decision or reply evidence must not
  receive credit. (FR-008–009, T010; partial)
- [X] T031 [US3] Match the pinned publisher's mention boundaries, team
  slugs and code spans in `tooling/ci/spec_findings.py`. Exercise `foo_@suffix`,
  `@org/team.name` and adjacent code spans through review, mirror and dismissal
  round trips in `tooling/tests/test_spec_findings.py` and
  `tooling/tests/test_triage_decisions.py`. Require exact rendered content,
  original decision links and raw reason digests; reject altered text.
  (FR-002, FR-009, T023; partial)
- [X] T032 [US1] Keep reserved review advice body-only in
  `.github/workflows/sdd-spec-review.md` and `tooling/ci/spec_findings.py`.
  Regenerate `.github/workflows/sdd-spec-review.lock.yml` with the pinned
  compiler. In `tooling/tests/test_spec_findings.py` reject advisory mirrors
  before publication, show visible advice with zero blockers and retain
  independent unresolved-thread checks. (FR-004, US1/AC3; partial)
- [X] T033 [US3] Preserve restoration guidance across a head change in
  `tooling/ci/spec_findings.py` and `tooling/ci/triage_sweep.py`. Replay a
  push with irreconcilable prior history through the sweep and required PR
  and queue checks in `tooling/tests/test_sweep_replay.py` and
  `tooling/tests/test_spec_findings.py`. Show the current revision and
  original-evidence restoration steps instead of only suggesting re-review;
  retain known findings without accepting stale evidence or dispatching
  a replacement. Preserve receipt-backed recovery. (FR-010, SC-004, T026; partial)

## Phase 12: Convergence

- [X] T034 [US3] Replay loss or expiry of a previously verified, covered
  receipt while its manifest remains readable in `tooling/tests/test_spec_findings.py`
  and `tooling/tests/test_sweep_replay.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py`, distinguish this loss from a new partial
  publication. Without independently authenticated coverage, preserve the
  reservation and findings, prevent replacement dispatch on retry or push,
  and show original-evidence restoration steps at the current head in the
  sweep and required PR and queue checks. Keep verified receipt-backed
  recovery and ordinary failed-start recovery. (FR-005, FR-007, FR-010; partial)
- [X] T035 [US3] In `tooling/tests/test_spec_findings.py`, persist a verified
  fix, push and persist its reopening, then link that open finding by
  `prior_id` in another review. In `tooling/ci/triage_sweep.py` and
  `tooling/ci/spec_findings.py`, authenticate the historical audit against
  its original publication lineage and mirrors, not the later linked row.
  Preserve the audit and one actionable finding until current verification;
  reject withdrawn proof and links to closed items without transferring
  credit to a recurrence. (FR-007–008, T029; partial)

## Phase 13: Convergence

- [X] T036 [US3] First replay a retry and a push after the last covered
  reservation's manifest expires or disappears **before** a replacement
  exists in `tooling/tests/test_spec_findings.py` and
  `tooling/tests/test_sweep_replay.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py`, allow recovery for replacement from
  the surviving authenticated receipt only after verifying the original
  target, request, revision, run, attempt, source, coverage, mirrors and
  closures. Persist and read back the complete record, preserve open items
  and allow one eligible dispatch. Never pass a new head on the old review.
  Missing or expired receipts, conflicting bindings and incomplete history
  must still block without replacement. Run the finding and sweep suites
  and record results in ledger history. (FR-005, FR-007, T025, T034; partial)

## Phase 14: Convergence

- [X] T037 [US3] First replay loss of a covered receipt after saving a
  pending replacement, both during polling and across sweeps, in
  `tooling/tests/test_sweep_replay.py` and `tooling/tests/test_spec_findings.py`.
  In `tooling/ci/triage_sweep.py` and `tooling/ci/spec_findings.py`, reverify
  the carried history against authenticated receipts, sources, bindings,
  mirrors and closures at final dispatch admission. A pending snapshot or
  matching reservation alone is not proof. Missing, expired or conflicting
  evidence must preserve known findings, block dispatch and give restoration
  instructions. With intact evidence, retain one eligible dispatch after
  all required PR and queue failures, without crediting a stale review.
  Run the finding and sweep suites and record results in ledger history.
  (FR-005, FR-007, T023, T034, T036; partial)

## Phase 15: Convergence

- [X] T038 [US3] First replay loss of the entire reservation comment before
  a replacement with surviving verified publication history in
  `tooling/tests/test_spec_findings.py` and `tooling/tests/test_sweep_replay.py`.
  In `tooling/ci/triage_sweep.py` and `tooling/ci/spec_findings.py`, reconstruct
  complete coverage, open findings, mirrors and closures from authenticated
  publications and dispositions before saving a replacement. Persist and
  read back the recovered record, then reverify it at admission. Allow one
  eligible replacement only after the required PR and queue failures. Never
  credit the old head, duplicate a review or infer empty history from a
  missing reservation. Block with restoration guidance if evidence is
  incomplete or conflicting. Preserve first-review scheduling. Run the
  finding and sweep suites and record results in ledger history.
  (FR-005, FR-007, T020, T023, T037; partial)

## Phase 16: Convergence

- [X] T039 [US2] CRITICAL: First replay loss of the reservation after a
  clean review and successful PR and active queue checks, with both intact
  and expired receipts, in `tooling/tests/test_sweep_replay.py`. In
  `tooling/ci/triage_sweep.py` and `tooling/ci/spec_findings.py`, refresh
  stale required successes even when recovery or deduplication prevents a
  replacement. Recheck live targets and attempts; require non-green results
  with actionable recovery while evidence is missing. Do not dispatch a
  review, infer a disposition or repeatedly rerun unchanged failures.
  Run the sweep and finding suites and record results in ledger history.
  (FR-005, FR-006, US2/AC2, T007, T008, T038; partial)
- [X] T040 [US2] First replay loss of the reservation after dispatch but
  before publication in `tooling/tests/test_sweep_replay.py`. In
  `tooling/ci/triage_sweep.py` and `tooling/ci/spec_findings.py`, check
  for prior requests and active attempts for the same repository, PR and
  full head before automatic scheduling. A missing publication must not
  cause a second automatic dispatch. On ambiguous or failed dispatch,
  block with manual recovery guidance. Preserve first reviews, new-head
  scheduling and deliberate retries subject to verified history and all
  required failures. Run the sweep and finding suites and record results
  in ledger history. (FR-007, US2/AC6, T006, T008, T038; partial)

## Phase 17: Convergence

- [X] T041 [US2] CRITICAL: First replay successful PR and queue checks
  followed by a damaged reservation and unavailable receipt in
  `tooling/tests/test_sweep_replay.py`. In `tooling/ci/triage_sweep.py`
  and `tooling/ci/spec_findings.py`, invalidate stale successes when the
  reservation exists but cannot be parsed, validated or restored. Recheck
  live targets, attempts and evidence before rerunning; keep recovery
  actionable, preserve known findings and avoid dispatch or repeated
  reruns of unchanged failures. Verify the sweep and finding suites and
  record results in ledger history. (FR-005, FR-006, US2/AC2, T039; partial)
- [X] T042 [US2] First replay loss of the reservation and PR evaluation
  after dispatch with a surviving active queue evaluation in
  `tooling/tests/test_sweep_replay.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py`, reconcile prior requests across the
  required targets before automatic scheduling. Verify queue membership,
  ref, SHA, repository, PR, full reviewed head and attempt; do not use a
  queue SHA as the reviewed head. Block a duplicate or ambiguous request
  with manual recovery guidance while preserving legitimate first reviews,
  new heads and authorized retries. Verify the sweep and finding suites and
  record results in ledger history. (FR-007, US2/AC3, US2/AC6, T040; partial)
- [X] T043 [US3] Compare `CHANGELOG.md`, `docs/assessment.md` and
  `docs/process.md` with the recovery procedure in `docs/setup.md`.
  Correct guidance that suggests a fresh review for unverifiable legacy
  history. Distinguish retrying a failed start from restoring original
  authenticated evidence. Verify all four guides preserve known findings
  and require irreconcilable history to stay blocked; record the walkthrough
  in ledger history. (FR-010, US3/AC3, T012, T026; contradicts)

## Phase 18: Convergence

- [X] T044 [US2] CRITICAL: First replay loss of verified history, confirmed
  PR and queue failures, independent successful reruns after restoration,
  then the same loss again in `tooling/tests/test_sweep_replay.py`. In
  `tooling/ci/triage_sweep.py`, do not let a refresh for an earlier attempt
  suppress invalidation of a newer stale success on the same run. Recheck
  live targets and attempts, preserve bounded retries on lost responses
  and unchanged failures, and do not dispatch a review. Run the sweep and
  finding suites and record results in ledger history.
  (FR-006, US2/AC2, T006–T008; partial)
- [X] T045 [US2] First replay loss of the reservation and all evaluation
  artifacts before publication while the dispatched review is still active
  in `tooling/tests/test_sweep_replay.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py`, check for overlapping review attempts
  even when no evaluation survives. Never infer the PR head from the
  default-branch run SHA. If a duplicate cannot be excluded, block with
  reconciliation instructions. Verify one mock dispatch, no duplicate,
  and preserved first reviews, unrelated targets, new heads and authorized
  retries. Run the sweep and finding suites and record results in ledger
  history. (FR-007, US2/AC6, T040, T042; partial)
- [X] T046 [US3] First replay a malformed reservation with unavailable
  publication evidence through the actual PR and queue gate summary in
  `tooling/tests/test_spec_findings.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py`, distinguish unverified history from a
  failed start. Require the check itself to give the revision and original
  evidence restoration instructions, not a fresh-review shortcut. Preserve
  known findings, verified recovery and genuine failed-start guidance.
  Run the gate, sweep and finding suites and record results in ledger
  history. (FR-005, FR-010, SC-004, T026, T041; partial)

## Phase 19: Convergence

- [X] T047 [US2] CRITICAL: First replay verified history loss with an
  intact dispatched reservation and one missing PR or active queue run
  in `tooling/tests/test_sweep_replay.py`. In `tooling/ci/triage_sweep.py`
  refresh the other target's independently verified stale success in
  either direction, even when the missing run cannot be evaluated. Keep
  live target and attempt rechecks, bounded retries and explicit recovery
  for unavailable checks. Never shrink the required set, admit a review
  on partial evidence or dispatch on history loss. Run the sweep and
  finding suites and record results in ledger history.
  (FR-006, US2/AC2–3, T039, T044; partial)
- [X] T048 [US3] First replay deletion of a previously verified inline
  mirror with an intact reservation through the PR and queue summaries
  in `tooling/tests/test_spec_findings.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py` distinguish lost retained mirror or
  disposition evidence from a failed start or new partial publication.
  Keep known findings blocked and direct maintainers to restore original
  authenticated evidence at the reviewed revision, not request a fresh
  review. Verify recovery after restoration and unchanged failed-start
  guidance. Run the gate, sweep and finding suites and record results in
  ledger history. (FR-005, FR-010, SC-004, T023, T046; partial)

## Phase 20: Convergence

- [X] T049 [US2] CRITICAL: First replay verified history loss with an
  intact dispatched reservation and an unreadable evaluation artifact on
  an identifiable successful PR or queue attempt in
  `tooling/tests/test_sweep_replay.py`. In `tooling/ci/triage_sweep.py`
  distinguish failure to select a unique run from failure to read its
  evaluation. Refresh each independently identified stale success once
  per attempt, including the one with unreadable evidence. Recheck live
  targets and attempts, never rerun an ambiguous run or use an unreadable
  evaluation for admission, and preserve restoration guidance. Run the
  sweep and finding suites and log results in ledger history.
  (FR-006, US2/AC2–3, T044, T047; partial)
- [X] T050 [US2] CRITICAL: First replay a pending replacement with an
  unchanged reserved PR and queue target set but one missing required
  run in `tooling/tests/test_sweep_replay.py`. In `tooling/ci/triage_sweep.py`
  invalidate the surviving stale success in either direction despite
  the unavailable sibling. Preserve bounded retries, explicit recovery,
  live rechecks and the entire reservation across sweeps. Never dispatch
  until every target has a verified current failure for this reservation;
  changed targets or competing results must still stop admission. Run
  the sweep and finding suites and log results in ledger history.
  (FR-006–007, US2/AC2–3, T016, T047; partial)
- [X] T051 [US3] First replay a lost retained dismissal after a push
  through both PR and queue summaries in `tooling/tests/test_spec_findings.py`.
  In `tooling/ci/spec_findings.py` and `tooling/ci/triage_sweep.py`, recheck
  prior closures for recovery diagnostics before reporting a stale
  reservation. Require restoration of missing authenticated evidence at
  the new PR head, not a fresh review. Restored evidence must preserve
  history without granting the old review or fix credit on a new head.
  Keep failed-start guidance distinct. Run the gate, sweep and finding
  suites and log results in ledger history.
  (FR-005, FR-007, FR-010, US3/AC3, T033, T048; partial)

## Phase 21: Convergence

- [X] T052 [US2] CRITICAL: First replay a failed publishing-run lookup
  after verified PR and queue successes in `tooling/tests/test_sweep_replay.py`.
  In `tooling/ci/triage_sweep.py`, refresh each independently identified
  stale success even when the dispatched review run cannot be read.
  Recheck live targets, reservation and attempts; skip ambiguous runs,
  bound retries across sweeps and preserve history. Report recovery
  without dispatching another review. Run the sweep and finding suites
  and log results in ledger history.
  (FR-006–007, SC-002, US2/AC2–3, T044, T049; partial)
- [X] T053 [US3] First replay unavailable run metadata and a malformed
  structured body for a previously verified publication through PR and
  queue summaries in `tooling/tests/test_spec_findings.py`. In
  `tooling/ci/spec_findings.py` and `tooling/ci/triage_sweep.py`, distinguish
  unreadable covered evidence from a failed start. Require the maintainer
  to restore access or original authenticated evidence at the affected
  revision, not request a fresh review. Verify that restoring evidence
  preserves findings without crediting a stale head. Run the gate, sweep
  and finding suites and log results in ledger history.
  (FR-005, FR-007, FR-010, SC-004, US3/AC3, T048, T051; partial)

## Phase 22: Convergence

- [ ] T054 [US3] First replay loss and restoration of a carried receipt
  while a replacement is pending, across sweeps and both PR and queue
  summaries in `tooling/tests/test_spec_findings.py` and
  `tooling/tests/test_sweep_replay.py`. In `tooling/ci/spec_findings.py`
  and `tooling/ci/triage_sweep.py`, distinguish missing carried history
  from ordinary waiting in the required checks. Refresh stale diagnostics
  and name the affected head and maintainer restoration step. Preserve
  findings and reserved targets; never count a history failure as dispatch
  authorization. After restoration require matching pending failures and
  final history verification before one dispatch. Run the gate, sweep
  and finding suites and log results in ledger history.
  (FR-005–007, SC-004, US3/AC3, T037, T046; partial)
