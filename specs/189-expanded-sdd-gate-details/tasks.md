# Tasks: Expanded SDD gate details

**Input**: [Spec](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [contract](contracts/gate-details.md) and
[quickstart](quickstart.md).

**Prerequisite**: Explicit implementation approval in the ledger. Each task
is one independently verified push. Tick only the checkbox on completion.

## Phase 1: Setup

The repository already provides Python 3 tests and Markdown generation.
No new dependencies or setup work.

## Phase 2: Foundational

Reuse the existing ledger, shared renderer and mocked GitHub transport.
No new infrastructure or workflow change.

## Phase 3: User Story 1 - See the next action and every gate (P1, MVP)

**Goal**: Read both tables immediately and collapse only the ledger.
**Independent test**: Inspect fresh feature and bug proposals and exercise
the toggle on phone and desktop layouts.

- [X] T001 [US1] In `tooling/tests/test_pr_state.py`, first update the mobile ordering assertions and cover both proposal kinds and shared rendering against the [contract](contracts/gate-details.md). Assert one unchanged compact table immediately followed by open Gate details, the complete supplied ledger including icons, zero and nonzero counts, optional review row and continuation notes, then evidence or fallback, artifacts, safely rendered questions and reply instructions outside the toggle. Preserve legacy advice and assessment output. In `tooling/ci/status_block.py` move the SDD-only disclosure in `render` and open it by default without changing the [inputs](data-model.md) (FR-001 to FR-005; SC-002, SC-004).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` (quickstart) fails on the old closed disclosure and ordering before the renderer change, then passes with no missing or duplicated sections.
- [X] T002 [US1] Render the generated and synthetic examples from `specs/189-expanded-sdd-gate-details/quickstart.md` at 320 and 1280 CSS pixels. For any in-scope display defect, add regression coverage first in `tooling/tests/test_pr_state.py` and correct the presentation in `tooling/ci/status_block.py` (FR-001 to FR-004, FR-006; SC-001, SC-002).
  Check: follow the quickstart browser procedure. Expect four summary rows and seven core gate rows visible without clicks, readable notes and links, no clipping or page overflow, and intact supporting information after collapsing and reopening. Rerun `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` (quickstart) after any fix; expect green. Record measurements and toggle results in ledger history with `gates.py log`.

## Phase 4: User Story 2 - Keep the layout across refreshes (P1)

**Goal**: Replace a previously closed block once and keep author content.
**Independent test**: Replay identical and changed inputs through the
mocked automatic refresh path.

- [ ] T003 [US2] In `tooling/tests/test_pr_state.py`, exercise `StatusBlockTest.refresh` with a previously collapsed ledger after the evidence, an author checklist and notes. Compare preview to first refresh, repeat unchanged, then transition the active gate and check both tables. Retain coverage of titles, references, attribution, assessments, ambiguous markers and concurrent edits. If a layout defect appears, reproduce it first and fix only `render` in `tooling/ci/status_block.py` (FR-001 to FR-005; SC-002 to SC-004).
  Check: `python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest` (quickstart) passes with one replacement matching preview, no identical second write, current values in both tables, preserved author content and no writes for unsafe refreshes.

## Phase 5: Polish and cross-cutting concerns

- [ ] T004 Update section 3 of `docs/process.md` to describe the compact summary, immediately visible and collapsible Gate details, and the supporting evidence, links and questions that remain below it (FR-006; SC-001, SC-002).
  Check: compare the guide with both quickstart previews. Expect the same reading order and toggle behavior, with no instruction to expand a closed ledger to read it initially.

## Dependencies and execution order

T001 enables T002 and T003. Complete US1 first, then US2, then T004 against
both paths. No parallel pushes: the two stories share the renderer and test
module. US1 viewport checks can run independently, as can US2's managed
and legacy fixtures.

## Implementation strategy

Ship the shared layout and regression coverage together, verify the actual
display, verify automatic updates and align the reading guide. Do not
publish test descriptions to unrelated PRs.
