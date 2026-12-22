---
feature: 274-preserve-discovery-answers
issue: 274
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 4
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 6
converge_gap_passes: 3
review_rounds: 1
updated: 2026-12-22
---

# Gate ledger: 274-preserve-discovery-answers

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Don't mark a gate as passed
on the human's behalf.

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

- 2026-12-22 — specified from issue #274; base feature/cowork-architecture-workbench at eb92edf; no pull request opened because none was requested
- 2026-12-22 — clarify round 1: 4 answered by @marvinbuss, 0 deferred; Q3 first answered B, then corrected to A with Yes/No only; Q4 answered as one confirmation of one summary
- 2026-12-22 — clarify passed after 1 round; fresh scan found no remaining questions
- 2026-12-22 — plan created or updated
- 2026-12-22 — plan updated: pilot evidence that a connector can create one file without a mounted folder; spec unchanged
- 2026-12-22 — tasks created or updated
- 2026-12-22 — tasks completed: guidance files, field citations and rejected alternatives added before analysis
- 2026-12-22 — analyze pass 1: 6 findings (2 high, 3 medium, 1 low) put to the maintainer
- 2026-12-22 — analyze pass 1 resolved by @marvinbuss: I1=A, U1=A, corrections=A; spec, plan artifacts and tasks refreshed
- 2026-12-22 — plan artifacts updated: pilot evidence on separate creates, refused duplicate and reused downloads; spec unchanged by it
- 2026-12-22 — analyze passed after 2 pass(es); waiting for approval
- 2026-12-22 — approved for implementation by @marvinbuss
- 2026-12-22 — implement session: T001-T003 (Phase 3: User Story 1); the assignment keeps all phases in this one local session, logged phase by phase, without pushes
- 2026-12-22 — T001: content answers name their response type; baseline 308 tests, now 318, all passing; skills lint and schema self-check passed
- 2026-12-22 — T002: brief lists 'Answers from this project' and separate proposals; full suite 325/325 with T003 included
- 2026-12-22 — T003: round summary matches the brief and lists proposals; full suite 325/325
- 2026-12-22 — implement session: T004-T005 (Phase 4: User Story 2)
- 2026-12-22 — T004: T004 done: source cards list titles and addresses, unsafe ones are withheld with a reason; full suite passed with T005 (332 tests)
- 2026-12-22 — T005: T005 done: CP1 refuses to include a public source that can't be shown; full suite 332 tests passed
- 2026-12-22 — implement session: T006-T007 (Phase 5: User Story 3)
- 2026-12-22 — T006: destination recognizes a test record's own location and explains mismatches; full suite 337/337
- 2026-12-22 — T007: T007 done: start confirmation checked for lock, start, import, discard and publish; full suite 343 tests passed, skills lint passed
- 2026-12-22 — implement session: T008-T010 (Phase 6: User Story 4)
- 2026-12-22 — T008: T008 done: transfer pack and show with 12 tests. Full suite of 355 tests passed, after updating the two schema counts from 15 to 16.
- 2026-12-22 — T009: T009 done: 12 transfer apply tests and the full suite (367 tests, 8 modules) pass; schema self-check ok
- 2026-12-22 — T010: T010 done: guidance in both package layouts, guide example runs; full suite (369 tests, 8 modules) and skill lint pass
- 2026-12-22 — implement session: T011 (Phase 7)
- 2026-12-22 — T011: T011 done: save choices per kind of access in commit-modes.md and the operating guide; full suite 371 tests passed, skill lint clean
- 2026-12-22 — implement session: T012-T013 (Phase 8)
- 2026-12-22 — T012: T012 done: journey passes with the helper from both package layouts and equal build IDs; transfer history also survives handoff and import (one-off check); a proposal stays unknown-verify and is confirmed with --from-request, not queued again; full suite 372 tests passed
- 2026-12-22 — T013: T013 done: full suite 372 tests passed; four golden projects prepare; schema self-check, skill lint and both package layouts pass; one build ID across 13 role archives, the single fallback and the combined archive
- 2026-12-22 — implementation complete
- 2026-12-22 — converge pass 1: 5 gaps confirmed from independent read-only review; T014 to T018 appended
- 2026-12-22 — T014: generated blocks escape all register text; hostile text covered for the brief, meeting pack and decision pages
- 2026-12-22 — T015: CP1 order is ask, answer, approve, then source status; the documented order is tested end to end
- 2026-12-22 — T016: one address check for cards, approvals, transfers and the brief; hidden parameters and private networks withheld
- 2026-12-22 — T017: T017 done: repeated findings and already recorded answers are refused; open outcomes listed as notAnswered; 27 transfer tests and the packaged journey pass
- 2026-12-22 — T018: T018 done: registered sync locations, macOS cloud storage and a test record's own location count as synced; 10 start confirmation tests pass
- 2026-12-22 — converge pass 2: T014 to T018 closed; one gap (extended-length Windows paths) appended as T019
- 2026-12-22 — T019: T019 done: extended-length and share paths compare as equal; 11 start confirmation tests pass
- 2026-12-22 — converge pass 3: T019 closed; 383 tests pass; one Low gap in the confirmation file check appended as T020
- 2026-12-22 — T020: T020 done: a confirmation file inside the record is refused in both path forms; start confirmation tests pass
- 2026-12-22 — converged after 4 pass(es); tests green
- 2026-12-22 — review round 1: 3 applied, 1 rejected, 1 escalated
- 2026-12-22 — review round 1 verification: offline Linux Workbench unittest suite passed (386 run, 2 Windows-only skips), including both packaged layouts and golden-cycle tests; schema self-check and skills lint passed. Live Cowork and connector behavior were not tested.
- 2026-12-22 — maintainer repair batch: merged triage round 1, whose 3 applied fixes match E5020900944, E5020901111 and E5020901176; E5020901016 stays rejected (not reproduced). CP6 change for E5020900844 withheld: plan.md:86 keeps CP6 rules unchanged, so it awaits the escalated triage decision
- 2026-12-22 — converged after 5 pass(es); tests green (386 Workbench tests, 2 Windows-only skips; skill lint, schema self-check, both layouts)
- 2026-12-22 — maintainer design revision for E5020900844 (PR comment 7961553122): scripted CP6 response becomes a proposal on the same card; plan decision 9, data model, contract, research and quickstart updated; tasks, analyze, approval, implement and converge reopened
- 2026-12-22 — tasks: added Phase 12 (T021-T023) for the scripted CP6 proposal
- 2026-12-22 — analyze pass 3: 2 finding(s) posted as questions
- 2026-12-22 — analyze round 3 answered by @marvinbuss: Q1 A (same CP6 card shown again, no reopen), Q2 A (proposal on the card, pendingGates and scriptedRoutes, not the brief); applied to plan decision 9, contract, research and T021
- 2026-12-22 — analyze passed after 4 pass(es); waiting for approval
- 2026-12-22 — approved for implementation by @marvinbuss (PR comment 7965272833, analyze round 4 Q1: A, at 8e5bb3c; scope T021-T023)
- 2026-12-22 — T023 quickstart rerun on Linux at 04bd503: full Workbench suite 391 tests OK (2 Windows-only skips), test_discovery_answers 80 OK incl. ScriptedCheckpoint CP6 row and PackagedJourney in both layouts, test_research_saves 52 OK, golden list and prepare+expect OK for all four projects, schema self-check OK, skill lint OK, package-skills --layout both no problems; 14 extracted helpers (13 roles + single) share build ebb055cc4dc684be12714f271d9e2230f5c8e026f311a1d992f975e0e0043c50 and skill versions 2.0.0
- 2026-12-22 — converged after 6 pass(es); tests green (pass 6 after T021-T023: 391 Workbench tests OK, 2 skips; skill lint and schema self-check OK)
