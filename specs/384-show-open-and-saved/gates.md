---
feature: 384-show-open-and-saved
issue: 384
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 2
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: in-progress
converge: pending
converge_passes: 0
converge_gap_passes: 0
review_rounds: 0
updated: 2026-12-28
---

# Gate ledger: 384-show-open-and-saved

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Mark a gate as passed only
after its requirements are met. *Who decided* in `REVIEW.md` says what counts
as a person's answer or approval.

| Key | Meaning |
| --- | --- |
| `awaiting` | Who must act next: `human` (open questions), `agent`, or `none` |
| `clarify` | `passed` only when a fresh clarify scan finds **no** remaining questions |
| `analyze` | `passed` only when a fresh analyze pass reports **no** unresolved findings |
| `accepted_risks` | LOW/MEDIUM analyze findings that the human explicitly accepted (listed below) |
| `approval` | The human approved the plan and tasks for implementation |
| `converge` | `/speckit-converge` reported `Converged` |
| `converge_gap_passes` | Nonconverging passes since the last explicit answer to the converge gate, across sessions |
| `review_rounds` | Rounds of automated review triage on the pull request (decisions are in the PR's triage summary comments) |

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-27 — clarify round 1: 2 question(s) posted (P384a)
- 2026-12-27 — clarify round 1 answered: Q1: A, Q2: A (https://github.com/PerfectThymeTech/agentic-engineering/pull/388#issuecomment-8128652627), chosen by the Copilot app under @marvinbuss's standing instruction of 2026-12-25, not his personal answer. AC-001, AC-003, AC-004 and AC-007 made precise: pages never state the save status, so a commit doesn't have to correct them
- 2026-12-27 — clarify scan after round 1: no open question
- 2026-12-27 — analyze pass 1: two LOW findings, both fixed before any approval: data-model.md told users not to use an earlier build, although that build ignores the optional field; the plan named one serial suite command, although the files may run in parallel. No conflict with the constitution
- 2026-12-27 — analyze pass 2: no finding. AC-001 to AC-004 map to T001 and T002, AC-006 to AC-010 to T001 and T003, AC-005 to T001 and T004, all of them to T005. Checked in the code: a commit refuses pending cards, so no stored card digest crosses builds; transfers can't carry Explain; the brief is a review input and isn't changed
- 2026-12-27 — analyze passed after 2 passes; waiting for approval of the design at c41b92b8
- 2026-12-27 — design approved (spec, plan and tasks at c41b92b8) by the coordinating agent under @marvinbuss's standing instruction of 2026-12-26 for plan approvals, posted from his account: https://github.com/PerfectThymeTech/agentic-engineering/pull/388#issuecomment-8128912495 . Not his personal decision; approved_by names the person who gave that instruction. It doesn't cover merging, building or installing
- 2026-12-27 — scope check before implementation: issue #384, the design approved at c41b92b8 and the diff agree; no impact was added. One line outside the planned files: schemas/finding.schema.json must accept agenda.md of a pack as resolving proof, because design item 7 (AC-008) can't be saved without it. Same design and no other behavior, so no gate reopens
- 2026-12-27 — reproduction {"requirement":"specs/169-stabilize-cowork-handoff/spec.md#FR-008","test":"cowork/architecture-workbench/tests/test_visible_state.py::VisibleState::test_the_dialog_shows_why_known_facts_and_sources","revision":"snapshot:0f9652dae9ed1ae9a284e34285017df8427d2e1fd34280ffd8c869ec377cd5fe","expected":"A person reads explanations, sources, open points and the save state before choosing, and the pages of a committed cycle match its state.","actual":"The question field holds only the title; Why it matters is not found in the question.","result":"fail"}
- 2026-12-27 — T001: on the unchanged code 12 of the 13 cases in test_visible_state.py fail, the named one because the question has only its title and no Why it matters. The other one guards an option of an existing decision point, which must stay accepted
- 2026-12-27 — regression {"requirement":"specs/169-stabilize-cowork-handoff/spec.md#FR-008","test":"cowork/architecture-workbench/tests/test_visible_state.py::VisibleState::test_the_dialog_shows_why_known_facts_and_sources","revision":"snapshot:b11dd0a9ab1f7b001a21f94987883b95c3eb1168cab3b67239e205cdcacaa779","expected":"A person reads explanations, sources, open points and the save state before choosing, and the pages of a committed cycle match its state.","actual":"A person reads explanations, sources, open points and the save state before choosing, and the pages of a committed cycle match its state.","result":"pass"}
- 2026-12-27 — T002: test_visible_state.py is unchanged since T001. The named case and all cases for AC-001 to AC-004 pass; the cases for AC-005 to AC-010 still fail, as planned. test_contracts 65, test_discovery_answers 80, test_review_fixes 48 and test_golden_projects 9 tests pass on this code (Windows, Python 3.13)
- 2026-12-27 — T003: all cases for AC-006 to AC-010 in test_visible_state.py pass; only the three texts of AC-005 (T004) are still missing. test_a_commit_confirms_cp8_only_in_the_summary commits a pack: brief and agenda keep their bytes, the read-back is verified, and only the summary gets the CP8 line. With this code test_contracts 65, test_golden_projects 9, test_discovery_answers 80, test_sparse_handoff 12, test_review_fixes 48, test_research_saves 54, test_workbench 56, test_1_3 43 and test_mediated 44 tests pass (Windows, Python 3.13)
- 2026-12-28 — regression {"requirement":"specs/169-stabilize-cowork-handoff/spec.md#FR-008","test":"cowork/architecture-workbench/tests/test_visible_state.py::VisibleState::test_the_dialog_shows_why_known_facts_and_sources","revision":"snapshot:d3d0c67e003054cd3c45b95d6cac80bac186f8982ac7ca9f4f9b46ae5311fa91","expected":"A person reads explanations, sources, open points and the save state before choosing, and the pages of a committed cycle match its state.","actual":"A person reads explanations, sources, open points and the save state before choosing, and the pages of a committed cycle match its state.","result":"pass"}
- 2026-12-28 — T004: all 13 cases of test_visible_state.py pass, the file is unchanged since T001. test_contracts 65, test_workbench 56, test_1_3 43, test_mediated 44 and test_review_fixes 48 tests pass with the new texts (Windows, Python 3.13). lint-artifacts.py --skills, validate-schemas.py --self-check and package-skills.py --layout both --check-only report ok. A search in skills/ and docs/ finds no second post of the sources and no --choice 5 without --text. The complete run on the final code follows in T005
