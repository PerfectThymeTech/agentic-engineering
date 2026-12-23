# Implementation Plan: Decide review findings from direct GitHub replies

**Branch**: `283-direct-review-decisions` (cloud: `copilot/decide-review-findings-direct-replies`) | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/283-direct-review-decisions/spec.md`

## Summary

Replace the #215/#241 round-start rule with one direct-link rule
(clarify P283a, Q4: A). Every trusted triage reply on a finding states,
in a line it already knows how to write, which decision it acted on:
the existing inline recheck line `Decision E<root>: [decision](<url>)`,
the existing grouped audit line, the existing handoff receipt, the
existing explain link, or the new `Decision E<root>: none`. A single
Python function, `finding_state`, in the trusted harness
(`tooling/ci/triage_sweep.py`), then gives each finding one state:
*needs a human*, *needs follow-through* (with its decision) or
*handled*. It never reads lock history.

Gates, the sweep, CI recovery, the triage pre-check, the locked snapshot
and publication all call that one function (Q5: A). The JavaScript copy
in the pre-check and the Python copy in the snapshot are removed. So
are `lock_times`, `decisive_boundaries` and the second label-history
read (`LABELS_QUERY`). The live `sdd:review-triage` label stays for
mutual exclusion and cleanup. The #253 lock-sequence checks stay only
in preparation, publication and recovery (Q1: C).

Legacy findings resolve only through the three existing link lines
(Q2: A). A decision edited after a reply linked it makes the finding
*needs a human* (Q3: C). The design is in
[research.md](research.md), the entities in
[data-model.md](data-model.md), the rule in
[contracts/decision-rule.md](contracts/decision-rule.md) and the proof
in [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Python 3 (standard library only; GitHub-hosted `ubuntu-latest` provides 3.12) for the harness. YAML/Markdown for the gh-aw workflow source. JavaScript leaves the pre-check (Q5).

**Primary Dependencies**: The existing `gh` CLI calls (REST and GraphQL) made by `tooling/ci/triage_sweep.py`; gh-aw (the version pinned in `.github/workflows/aw.json` / CI) to recompile `sdd-review-triage.lock.yml`. No new dependency.

**Storage**: None. State is read from existing GitHub objects: review threads and comments, PR issue comments, the decision index comment and the live label. No new store or identifier (FR-001).

**Testing**: `python3 -m unittest discover -s tooling/tests -v` (CI job *Harness checks*). The new synthetic matrix goes in `tooling/tests/test_triage_decisions.py`. Workflow-extraction tests in `tooling/tests/test_gates.py` run the snapshot and the pre-check step offline with stubbed `gh`.

**Linting**: CI runs `actionlint` and `gh aw compile --validate --no-check-update` (lock files must be current), plus `shellcheck` for repo scripts.

**Target Platform**: GitHub Actions on GitHub-hosted Linux runners and Copilot cloud agent sessions.

**Project Type**: CI harness (CLI scripts plus workflows) inside a process template.

**Performance Goals**: Zero lock-history requests for attribution at any lock-event count (SC-002). Read volume otherwise unchanged: threads, comments and PR issue comments, as today.

**Constraints**: No new service, workflow, decision store, fallback, switch or dual-run period (FR-005). Preserve the #185 hold, all human gates, permission boundaries and gates' outputs (FR-011). Offline proof only; no live run is authorized.

**Scale/Scope**: Per PR, up to the existing page limits (threads × comments; 30 safe-output replies per round). There are about 1,000 synthetic lock events in the SC-002 fixture.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Status | How this plan complies |
| --- | --- | --- |
| I. Specification before code | Pass | Issue #283 → `specs/283-direct-review-decisions/`. Every change traces to FR-001…FR-012. |
| II. Humans own intent | Pass | Clarify answered by @marvinbuss (P283a). The trust-rule replacement was accepted explicitly (Q4). Implementation waits for `approval: approved`. Legacy ambiguity asks a person, never grandfathers (FR-008). |
| III. Test-first | Pass | Phase 1 of tasks writes the failing synthetic matrix (SC-001, SC-002) and the workflow-extraction tests before the rule changes. |
| IV. One issue, one feature | Pass, noted | The feature *is* the tooling change; it isn't a side effect. As with #215 and #253, harness and workflow edits ship in the feature's own PR. Earlier features' `specs/` directories aren't edited; their contracts are superseded by link from this feature's contract and docs. |
| V. Separation of duties | Pass | Copilot code review, spec-conformance review and CI review this PR. The issue requires independent review. |
| VI. Secure by default | Pass | Permissions don't widen except the pre-check step's read of trusted harness files (`contents: read`, read-only, default-branch revision). Hostile-input cases (unauthorized actor, edited/minimized replies, wrong PR, forged link lines from non-triage authors) are tested. The harness is still loaded from the default branch, never the PR checkout. |
| VII. Simplicity | Pass | One function replaces three rule copies and two history reads. Rejected alternatives are listed below. |

Technology constraints: Python 3 stdlib, `unittest`, `actionlint`, `gh aw compile`, all already used by CI and all available on GitHub-hosted runners.

**Post-design re-check (after Phase 1)**: Still passes. The contract adds one reply line (`Decision E<root>: none`) and reuses four existing ones. Grouped syntax, status codes, the index and the 30-reply limit don't change.

## Project Structure

### Documentation (this feature)

```text
specs/283-direct-review-decisions/
├── plan.md                    # This file
├── research.md                # Phase 0: decisions and rejected alternatives
├── data-model.md              # Phase 1: occurrences, decisions, receipts, states
├── quickstart.md              # Phase 1: offline validation guide
├── contracts/
│   └── decision-rule.md       # Phase 1: the one rule, reply lines, examples
├── checklists/requirements.md
├── questions.md
├── gates.md
└── tasks.md                   # Phase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
tooling/ci/
├── triage_decisions.py        # + none_line(), linked_decisions(); publication checks require the link line
├── triage_sweep.py            # + FindingState, finding_state(); readers switched;
│                              #   − lock_times, awaited_decision/pending_escalation round logic,
│                              #     decisive_boundaries, LABELS_QUERY, _label_locks (attribution use),
│                              #     the label read in _read_review_history; + --precheck
└── ci_recovery_github.py      # review_thread_counts call loses its lock_times argument

.github/workflows/
├── sdd-review-triage.md       # pre-check: github-script → trusted-harness Python step;
│                              # snapshot: inline rule + locks_q/round_start → finding_state;
│                              # prompt: include the supplied decision_line verbatim
├── sdd-review-triage.lock.yml # regenerated with gh aw compile
└── sdd-gates.yml              # unchanged call (--count-review-threads); comment refreshed only if it names round starts

tooling/tests/
├── test_triage_decisions.py   # synthetic matrix (SC-001, SC-002) across all readers
└── test_gates.py              # extraction tests for pre-check and snapshot updated to the new step

docs/
├── process.md                 # "Automated review triage" decisions + "Comparing review history" rewritten
└── setup.md                   # review-history troubleshooting: removed reads, new recovery step
```

**Structure Decision**: Keep the rule in `tooling/ci/triage_sweep.py`, the module every reader already loads from the trusted harness, next to `is_triage_reply`. Put the link-line grammar in `tooling/ci/triage_decisions.py`, which already owns `audit_line`, `recheck_line` and `Handoff`. No new file joins the trusted-harness fetch list.

## Phases

### Phase 0: Research

[research.md](research.md) records R1–R9: the link grammar, unlinked-reply handling, the state precedence, edited decisions, reject in resolved threads, instructions outcome evidence, how the pre-check runs Python, the snapshot's reuse of the rule, and the removal inventory.

### Phase 1: Design

- [data-model.md](data-model.md): entities, validation rules and the state transitions.
- [contracts/decision-rule.md](contracts/decision-rule.md): the rule, the reply lines, the reader obligations, the inline, grouped and legacy examples, and the removal list. Docs link to this contract (FR-012).
- [quickstart.md](quickstart.md): offline commands and expected outcomes.

### Implementation outline (detailed in tasks.md)

1. **Tests first.** Write the synthetic matrix: one fixture per SC-001 case, each asserting the exact `(finding ID, state, decision URL)` set for every reader entry point. Add the 0 vs 1,000 lock-event fixture with a request counter (SC-002). Add the incomplete-read cases, which must show zero writes or dispatches (SC-003). These tests fail against the current code.
2. **Shared rule.** Add `finding_state` and the link grammar. Re-express `pending_decision`, `decision_view`, `review_thread_counts`, `undecided_resolutions`, `gates_stale_since` and `validate_live_decisions` on it, and drop their `locks` parameters.
3. **Remove round inference.** Delete `lock_times`, `decisive_boundaries`, the `LABELS_QUERY` read and the attribution use of `_label_locks`. `verified_review_history` reads threads, comments and the issue timeline once, rechecks the head and reports `labels: "removed"` in its coverage line. Grouped selection checks only the live label (FR-010). `claim_lock_check` stays for preparation, publication and recovery.
4. **Publication.** `check_inline_outputs` and `check_outputs` require exactly one link line per reply, matching the guard's decision or `none` (FR-003). The guard is re-read against the live decision before writing (FR-006). A duplicate delivery whose receipt already exists publishes nothing.
5. **Workflows.** The pre-check becomes a Python step that fetches the trusted harness at the default-branch revision (as publication already does) and runs `triage_sweep.py --precheck`. The snapshot imports the trusted harness and calls `finding_state` per thread; the inline rule copy, `locks_q`, `round_start` and the corroboration block are removed. The prompt passes the exact `decision_line` per thread. Recompile the `.lock.yml`.
6. **Docs.** Rewrite the decision sections and "Comparing review history" with the contract's three examples and the removal list. Update the review-history troubleshooting in `docs/setup.md`.

## Rejected alternatives

| Alternative | Rejected because |
| --- | --- |
| Keep round starts but read one label history only | It still infers what a round read. #185 and #251 show the inference itself disagrees. FR-005 requires its removal. |
| Treat a reply's outcome kind (e.g. "Applied in" after an apply) as a link for legacy findings | This is inference by kind and timing. Q2: A rules it out. |
| Store decision ↔ outcome pairs in the decision index comment | It's a new store and a second source of truth that can drift from the replies. FR-001 forbids it. |
| Keep the JS pre-check and share test fixtures | Two implementations drift. Q5: A chose one Python rule. |
| Make the snapshot call `--count-review-threads` as a subprocess | It needs the same harness anyway. Importing `finding_state` directly avoids a second read of the same threads and keeps one observation per reader (FR-004 "same observation"). |
| Add a feature switch or dual-run comparison | FR-005 forbids switches and dual-run periods. |
| Grandfather every legacy decision that has any later triage reply | This is blanket grandfathering, which the issue rules out. |

## Complexity Tracking

No constitution violations to justify.
