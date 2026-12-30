---
feature: 521-clearer-experiments-demos
issue: 521
awaiting: agent
clarify: passed
clarify_rounds: 0
plan: done
tasks: done
analyze: passed
analyze_passes: 3
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: in-progress
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-30
---

# Gate ledger: 521-clearer-experiments-demos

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

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-30 — design drafted from issue #521, the live-test report r8 and the guidance of the coordinating session of 2026-12-30
- 2026-12-30 — clarify passed without a question: a scan of scope, data, interaction, edge cases and wording found nothing that issue #521 doesn't settle
- 2026-12-30 — analyze pass 1, independent and read-only against the code: 2 findings (1 HIGH, 1 MEDIUM). HIGH: an entry edited in after the start would switch a capability on within a cycle; fixed in the design with the list in the marker. MEDIUM: answers from a request were counted as shown cards; fixed in design item 2 and T002
- 2026-12-30 — analyze pass 2, independent and on the corrected design: no finding. Every FR and SC has a task; no conflict with the constitution
- 2026-12-30 — analyze passed after 2 passes; waiting for approval of the design at 72f95c92
- 2026-12-30 — approved for implementation: Q1: A for the design at 72f95c92 with the fix for the HIGH finding (https://github.com/PerfectThymeTech/agentic-engineering/pull/527#issuecomment-8222913342), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26
- 2026-12-30 — scope compared before implementation: issue #521, the design at 72f95c92 and the current artifacts agree
- 2026-12-30 — T001 and T002 done in one commit, because both change the same functions and test file: 14 new tests failed first and pass now, with test_contracts (68), test_direct_upload (52), test_research_saves (56) and test_final_decisions (90, one phrase check corrected in the text). test_save_block (56): one test failed once, because a skill file was edited during the run and the build ID covers it; it passes alone, and the full run repeats it. contracts/cli.md: the example of --from-request also needs --response-source human, as the helper already requires
- 2026-12-30 — T003 in part: arch-spike, arch-demo, arch-context, arch-adr, arch-options, arch-review, arch-visualize, arch-onboarding, the guide, the design and the changelog are changed; arch-orchestrator, arch-clarify, arch-discovery and interaction-standard.md wait for #516. The two storyboard points from the review of #523 are taken in. The walk from quickstart.md with a real prototype and video ends in a saved cycle: 0 cards for whether, 2 answers from the request, both switched on in the project only after the save
- 2026-12-30 — independent review of the code: 5 findings (1 HIGH, 4 MEDIUM), all fixed, each with a test: the check before the last review works again without a marker; a wrong enabled entry is refused in words; a CP3 card can't be answered from a request; the skills check whether the work is on before they record a request; the command test also notices misspelled names. A name without options stays a short mention, also with workbench.py in front
- 2026-12-30 — FR-005 (a clear request replaces the card for whether there is an experiment or a demo) is waiting for the owner's confirmation, not decided: checkpoints.md and design section 9.4 reserve this change for the owner, and the approval of 72f95c92 didn't take that rule into account. It is taken out of the code, texts and tests here and comes back as one commit of its own, so that it can be reverted without the rest. T002 is open again until then; its other half, the reworded demo choice, stays
- 2026-12-30 — scope reduced on the coordinating session's instruction of 2026-12-30: FR-005 (a clear request replaces the card for whether) leaves this pull request and follows separately after the owner's answer. All gates reopened, because spec.md, plan.md and the wording of T002 change
- 2026-12-30 — clarify passed without a question: the smaller scope opens nothing that issue #521 or the instruction doesn't settle
- 2026-12-30 — analyze pass 3, independent and on the reduced design at 062e334e: no finding; no leftover in the design, code, tests or the two skills
- 2026-12-30 — approved for implementation: Q2: A for the design at 062e334e, which is the first one without FR-005 (https://github.com/PerfectThymeTech/agentic-engineering/pull/527#issuecomment-8227322980), decided by the coordinating agent under @marvinbuss's standing approval of 2026-12-26
- 2026-12-30 — T002 done: the reworded demo choice with the old codes, 2 tests. T003 done: the shared texts are changed too, every command in the skills passes the parser; the walk from quickstart.md with a real prototype and video ends in a saved cycle with 2 cards for whether, lint reports nothing, and both are switched on in the project only after the save
- 2026-12-30 — correction: the changes in arch-orchestrator, arch-clarify, arch-discovery and interaction-standard.md were committed by mistake with the approval question in d72e1ab8, shortly before the answer Q2: A. Their content is unchanged since then and is part of the approved design (plan item 3); nothing else was implemented in between
- 2026-12-30 — last independent check of the diff: 2 findings (MEDIUM), both in the texts and fixed. The hard rule of the orchestrator demanded the choice before the skill that now asks for it runs; and with experiments off, a material uncertainty is recorded as a risk again
- 2026-12-30 — Copilot review, first batch: 4 comments, 3 fixed. An enabled entry for something that was already on is dropped at the import, with a test; the diagram in design section 17.1 follows the new order; the description names the smaller scope. question-contract.md stays, because it lists the stored codes, which don't change
- 2026-12-30 — T004 done: base c5ec3523 is taken in; the later ba6ea1ce only adds documentation and has no conflict. Full local run at ef8bfb82: 962 tests in 21 modules passed, 1 skipped; lint-artifacts --skills, validate-schemas --self-check and package-skills --layout both --check-only exit with 0. The walk from quickstart.md with the final code ends in a saved cycle
