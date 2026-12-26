# Tasks: Reuse verified SDD decisions

**Input:** [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/decisions.md) and [quickstart](quickstart.md).

## Phase 1: Setup

Use the existing Python 3 `unittest` harness. No installation, project
initialization or setup commit is needed. Each task is one push: write its
tests first, observe the missing behavior locally, then make them pass in
the same task. Paths below are repository-relative. The focused checks
come from the quickstart and `.github/workflows/ci.yml` Harness checks.
After any `tooling/speckit/` push, verify the Spec Kit sync output for that
revision before continuing; do not hand-edit generated copies.

## Phase 2: Foundation — record integrity

- [X] T001 Define the read-only reconciliation boundary in `tooling/speckit/extensions/agentic/scripts/python/decisions.py` with tests in `tooling/tests/test_sdd_decisions.py`.
  Implement [contract input and output](contracts/decisions.md#reconciliation-boundary)
  and validate [data-model.md](data-model.md) Choice (feature, Q number,
  scope, premises, consequences, prerequisites, options), Coverage (links,
  finding identity, location and severity), Evidence (authority, revision,
  rationale and applicability) and Reply (author, source, stage, revision
  and named answers). Require an independent analysis inventory of the
  scanned revision, pass and complete finding IDs captured before grouping.
  Distinguish an empty scan from missing input. Reject malformed structure;
  never execute input, mutate artifacts or imply gate success. Keep the
  entry point disconnected from the loops until T006.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions` passes valid
  round trips and rejects missing inventories, malformed, cross-feature
  and hostile input.

## Phase 3: US1 — answer related questions once (P1)

**Independent test:** Group equivalent choices, answer across display groups,
restart after a partial reply and inspect the remaining list.

- [X] T002 [US1] Test and implement stable choice matching and grouped reply handling in `tooling/tests/test_sdd_decisions.py` and `tooling/speckit/extensions/agentic/scripts/python/decisions.py` (FR-001–003, FR-007).
  Preserve all requirement and finding links, allocate above historical
  IDs, handle legacy collisions conservatively and apply only named,
  independent answers against the presented options. Preserve omissions
  and reject stale, ambiguous and blocked parts without losing valid ones.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions` shows six
  clarify and eleven analyze items answerable across groups, one prompt
  per equivalent choice, stable IDs after reordering and idempotent replay.
- [X] T003 [US1] Test and render the [decision list](contracts/decisions.md#one-list-per-stage) in `tooling/tests/test_pr_state.py` and `tooling/ci/status_block.py` (FR-002–003, FR-007).
  Use ready IDs for counts and reply examples, link the full list including
  blocked and sourced sections, and handle oversized lists without silent
  truncation. Escape untrusted text. Preserve legacy and assessment behavior;
  show approval instructions alone for a sole implementation approval.
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest`
  passes for nonconsecutive IDs, context-only entries, long lists, hostile
  markup, approval and existing fixtures.

## Phase 4: US2 — verify a settled choice (P1)

**Independent test:** Compare matching human and rule evidence to stale,
inapplicable, ambiguous, quoted and conflicting sources.

- [X] T004 [US2] Test and enforce evidence checks in `tooling/tests/test_sdd_decisions.py` and `tooling/speckit/extensions/agentic/scripts/python/decisions.py` (FR-004–006, FR-010).
  Require attributable feature answers or human approval of the exact
  binding technical rule, including in other project documents. Check
  scope, premises, rationale, original link and approved revision. Respect
  constitution precedence. Preserve every finding and escalate unresolved
  judgment, exceptions, unverifiable authority and conflicts.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions` shows each
  verified match once as context, never as consent; failed verification,
  silence, issue instructions and a newer conflicting source do not settle it.

## Phase 5: US3 — resume safely after change (P1)

**Independent test:** Replace a premise across restart, retain a separate
answer and surface a new severe finding before separate approval.

- [X] T005 [US3] Test and implement [state transitions](data-model.md#transitions) in `tooling/tests/test_sdd_decisions.py` and `tooling/speckit/extensions/agentic/scripts/python/decisions.py` (FR-008–011).
  Keep superseded references, invalidate only the affected dependency
  closure, surface cycles and missing prerequisites, and account for each
  new, changed or recurring finding regardless of label reuse.
  Recheck the original inventory on restart. Require a disposition and
  source link for every original ID; compare exact ID sets, not counts.
  Stop on omissions, unknown IDs, conflicting dispositions or stale
  revision/pass, even when all grouped decisions appear settled.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions` preserves
  unrelated decisions, rejects stale options and never treats a citation,
  risk, batch reply or past approval as remediation or final approval.
- [X] T006 [US3] Activate all three stories together in the live and resumed loops with source contract tests first in `tooling/tests/test_sdd_decisions.py` (FR-001–011).
  Put the shared policy and record layout in `tooling/speckit/extensions/agentic/templates/questions-template.md`.
  In that extension's `commands/speckit.agentic.start.md` and
  `commands/speckit.agentic.status.md`, align resumption and read-only
  reporting. In `tooling/speckit/presets/agentic-sdd/commands/speckit.clarify.wrap.md`
  and `speckit.analyze.wrap.md` require source verification, reconciliation
  before reply application and after full scans, and the same list in
  both modes. Override conflicting core limits; preserve visual questions,
  budgets, read-only analysis, human-only risk decisions, failed-fix
  escalation, mandatory HIGH/CRITICAL remediation, fresh passes, gate
  resets and separate approval of the current design.
  Persist partial answers and direct reply links for the current round;
  link historical evidence via versioned spec or ledger entries, not as
  current replies. Advance the round when republishing changed prompts.
  Align `.github/copilot-instructions.md` in the SDD developer section,
  `docs/process.md`, `tooling/speckit/extensions/agentic/README.md` and
  `tooling/speckit/presets/agentic-sdd/README.md` in this push.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions tooling.tests.test_validator_tasks tooling.tests.test_sdlc_duration.HumanWaitTest`
  passes for shared policy, step ordering, attribution and safeguards.
  CI agent-rule checks must remain green. Inspect synced skills for the
  same guidance and compare their committed SHA-256s to the Copilot
  manifest as described in the preset README.

## Phase 6: Cross-cutting validation

- [X] T007 Exercise the production reconciler and status reader in a restart replay in `tooling/tests/test_sdd_decisions.py` following `specs/174-reuse-sdd-decisions/quickstart.md` (SC-001–004).
  Compare the same live and resumed inputs with the pinned baseline,
  including partial, duplicate, conflicting, superseded and new choices.
  Replay a scan of F1 and F2 across restart: mapping only F1 must identify
  missing F2 and block advancement. One verified decision covering both
  must retain both dispositions and source links with no repeated prompt.
  Check: the quickstart commands pass; verify the isolated repeat goes
  from 2/2/2 to 1/1/1 prompts/answers/messages with no lost findings or
  bypassed gates. Report measured counts and coverage on the pull request.

## Dependencies and delivery

T001 → T002 → T003 → T004 → T005 → T006 → T007. The US1 list is the
first testable slice; do not activate reuse before US2 evidence checks
and US3 invalidation are in place. No parallel pushes: the stages share
the reconciler, fixtures or their output contract. Read-only checks can
run together within each story: listing and reply examples (US1), rule
and human cases (US2), and continuous and restarted runs (US3).

## Phase 7: Convergence

- [X] T008 Preserve an unambiguous reopened choice ID beside a same-label variant per FR-001 and FR-008 (partial).
  Add a restart regression in `tooling/tests/test_sdd_decisions.py` before
  correcting matching in `tooling/speckit/extensions/agentic/scripts/python/decisions.py`.
  Give Q1 and Q2 the same label, scope and consequences but distinct
  requirements and premises. Change only Q1's premise and reorder the scan.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions` shows Q1
  ready under its original ID, Q2 still settled, Q3/Q4 blocked on their
  original chain and Q1/Q3/Q4 history superseded. Preserve exact matches
  first and never guess between ambiguous or legacy records.
- [X] T009 Consolidate identical finding references across equivalent choices per FR-001 and FR-009 (partial).
  Add a regression in `tooling/tests/test_sdd_decisions.py` before fixing
  grouping in `tooling/speckit/extensions/agentic/scripts/python/decisions.py`.
  Check: `python3 -m unittest tooling.tests.test_sdd_decisions` shows one
  choice with both requirement links and one disposition and source per
  F1/F2 when two phrasings cite the same records. Still reject duplicate
  scan IDs, conflicting records, multiple distinct choices claiming the
  same finding, stale coverage and omissions on restart.

## Phase 8: Convergence

- [X] T010 Preserve a published choice ID when an equivalent historical alias is superseded per FR-001 and FR-007 (partial).
  Add a restart regression in `tooling/tests/test_sdd_decisions.py`: with a
  superseded Q1 and an equivalent published Q2, retain Q2 and apply its
  named reply. Preserve conservative handling of genuinely ambiguous IDs.
- [X] T011 Apply an explicitly verified correction to one conflicting historical source per FR-006 and FR-008 (partial).
  Add a restart regression in `tooling/tests/test_sdd_decisions.py`: when a
  correction supersedes one of two conflicting sources and agrees with the
  other, retain the agreeing evidence and settle the choice. Continue to
  surface any remaining conflicts and invalidate affected dependents.
- [X] T012 Bind presentations and replies with an immutable presentation ID per FR-007 and FR-008 (consolidated).
  Replan and test presentation identity as a contract boundary before
  changing reconciler behavior. Add restart regressions in
  `tooling/tests/test_sdd_decisions.py` for both (1) a partial named reply
  to unchanged choices followed only by an unrelated revision, where the
  valid partial answer survives, and (2) a changed option mapping or meaning
  republished at the same revision, where the late letter is stale or
  ambiguous and surfaced rather than interpreted against the new options.
  Preserve T010 and T011, stable IDs, independent valid replies and
  superseded history. Implement `presentation_id` in
  `tooling/speckit/extensions/agentic/scripts/python/decisions.py`, the
  shared contract and published/resumed questions. Verify source sync:
  run Spec Kit sync and confirm the installed
  `.specify/extensions/agentic/scripts/python/decisions.py` and relevant
  wrapper/skill files match their committed source hashes. Do not bundle
  unrelated triage or harness work.

## Phase 9: Convergence

- [X] T013 Validate immutable presentation IDs against the complete frozen ready set per FR-007, FR-008 and the presentation contract (partial).
  Add restart regressions in `tooling/tests/test_sdd_decisions.py` for an ID
  reused after ready-set membership changes, including an A→B→A list, and
  ensure ambiguous replies do not settle choices. Preserve valid independent
  partial answers and unchanged lists across unrelated revisions. Correct
  `tooling/speckit/extensions/agentic/scripts/python/decisions.py` and its
  persisted presentation projections as needed, then verify the installed
  copy through Spec Kit sync. Check: `python3 -m unittest
  tooling.tests.test_sdd_decisions` passes the new regressions and existing
  presentation-ID and restart cases.
