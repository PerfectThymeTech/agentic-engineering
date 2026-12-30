# Workbench tests

Three layers, from fully deterministic to human-judged:

| Layer | What | How to run |
| --- | --- | --- |
| Unit and contract tests | `workbench.py` rules, the packaging tools, and the contract tests CT-01 to CT-14 against the helper (`test_workbench.py`, `test_contracts.py`, `test_golden_projects.py`) | The check `Project checks` runs all of them. [On Windows](#tests-on-windows), run only a few |
| Golden-project evaluation | Deterministic checks of a **real** cycle run (the skills ran in Cowork, Copilot CLI, or VS Code) | `python3 cowork/architecture-workbench/tests/run-golden.py evaluate <name> --root <Architecture>` |
| Conversational contract tests and rubric | What the model shows and how good its output is | `contract-tests/*.test.md` scripts, scored with `evaluation-rubric.md` |

Run every command from the repository root. Everything uses the Python 3
standard library only.

## Tests in CI

For every pull request, `Project checks` in `.github/workflows/ci.yml` runs
the three checks of skills, schemas and packages, and then every
`tests/test_*.py` on Linux. A new file needs no entry. The summary of the run
says how many tests ran and which were skipped.

While you work, run the files that your change touches, for example:

```text
python -m unittest discover -s cowork/architecture-workbench/tests -p test_save_block.py -v
```

A complete run on a PC takes 35 to 70 minutes and isn't needed.

## Tests on Windows

A few tests need Windows, and CI skips them. Run them on a PC, in about four
minutes:

```text
python -m unittest discover -s cowork/architecture-workbench/tests -k OnWindows -k on_windows -k LocalWriters -v
```

Run them before you merge a change to one of these parts of `workbench.py`:

| Part | Tests |
| --- | --- |
| The PowerShell block that a person runs, and `save` behind it | `RunCommandsOnWindows` |
| Where a project is on the PC, and whether OneDrive syncs that folder | `PcPathOnWindows`, `test_registered_locations_are_read_on_windows`, `test_an_extended_length_path_is_still_synced_on_windows` |
| Renaming, replacing or deleting files that Windows or OneDrive holds | `test_a_briefly_blocked_rename_is_retried_on_windows`, `test_a_short_lock_does_not_stop_a_save_on_windows`, `test_a_lock_of_two_seconds_does_not_stop_a_save_on_windows`, `test_a_copy_of_a_read_only_folder_is_deleted_on_windows` |
| The guard against two programs that write at once | `LocalWriters` (CI tests the Linux half) |

A new test that needs Windows gets `skipUnless(os.name == "nt", ...)` with the
reason, and a name that ends in `_on_windows` (a class: `OnWindows`). The
command then finds it.

## Combined Cowork journey

```text
python -m unittest discover -s cowork/architecture-workbench/tests -p test_research_saves.py -v
```

`ProvisionalBrief.test_integrated_research_rounds_transfer_and_reopen`
starts with one sentence in an isolated synthetic project. It checks
public query terms locally, registers a cited Microsoft Graph capability
after source inclusion, resumes after five lead answers, continues and
skips one card, and stops with separate technical and customer gaps.
It prepares the provisional pack without adding fixture diagrams, simulates
the independent review delivery, preflights and imports one reviewed
transfer, confirms a real local commit and opens the record at a second
mapping as another participant. The test checks the previous answers,
provenance, backlog and customer sheet in C002.

Both that imported save and the direct provisional save stop a child process
after a payload replacement and immediately before and after the pending
manifest. A fresh participant cannot take over. The original operator loses
write access, then regains it and verifies the same save with one CP8.
`CrashRecovery` tests reversion and missing evidence; `SharedVerification`
tests owner restoration and lost completion. `Destinations` uses synthetic
online checks, not a mounted library. Repeat these cases against the
extracted orchestrator and single-skill helpers, not just the source tree.

The surrounding cases reject changed payloads, incorrect bytes, stale or
unapproved writes and replay after conflicting edits. They do not test
actual cloud sync, tenant privileges, live web access or native rendering.
For the observed interaction use Script C in
[`execution-first.test.md`](contract-tests/execution-first.test.md).

## Answers, sources and transfers

```text
python -m unittest discover -s cowork/architecture-workbench/tests -p test_discovery_answers.py -v
```

`test_discovery_answers.py` checks that technical answers reach the brief
with their attribution, that delegated responses stay proposals,
that public sources show their title and address, and that a synced cycle
starts only after a current Yes. It also checks that a transfer applies as a
whole or not at all. `PackagedJourney` extracts one helper from each package
layout and runs the complete discovery with it, including an interrupted
save, a second participant and a cycle from another build. Synced folders
are simulated with an environment variable.

`MediatedChecks` in `test_mediated.py` checks that matching uploads, even
with the manifest last, never count as a saved cycle. Neither file opens a
real record or a live session.

## Pending handoffs

For a **pending** handoff, use the idle golden test base and exact output:

```text
python cowork/architecture-workbench/tests/run-golden.py evaluate NAME --root BASE --draft OUTPUT --user "Test Operator"
```

This runs PC preflight against the base, imports on a private disposable
duplicate and compares the build, cycle, base and draft fingerprints.
`pc-preflight` replaces `committed` only in this mode. A refusal reports
the failed transfer and lists checks not run; it is not a quality score.
An overlay without its base cannot pass. On committed records use the
normal `evaluate NAME --root RECORD` form. Never count file checks as
observed UI, isolation or legibility. Keep the rubric and run evidence
outside the project tree.

`test_review_fixes.py` runs all four synthetic cycles end to end, including
fresh sparse and rich intake, post-discovery handoff, task-output import,
separate CP8 and the unresolved review negative control. These tests simulate
model output and human choices; they don't verify visual quality, reviewer
isolation or tenant behavior. Use a unique run/scenario directory for `--to`
and a separate unique `--work` directory. Preparation refuses existing
records, including the other Woodgrove scenario with the same slug.

`test_1_3.py` covers choice mapping, follow-up dependencies, answer provenance,
separate question counts, conditional fallback routes, recovery and rescheduling,
review receipts, and same-cycle render freshness. CP7b byte changes and
both package layouts are tested in the contract and tooling suites. All
simulated approvals, projects and media are disposable synthetic fixtures.

`ReviewRevisions` exercises the three-round PC handoff with later edits to
a question date, diagram and brief, plus changed supporting evidence,
reversal, absent receipts, replaced reports and stale bases. The synthetic
reviewer records explicit rechecks; these are not observations of reviewer
independence or subjective quality.

## Golden projects (design §26.1)

| Name | Setup | Expected |
| --- | --- | --- |
| `sparse-first-call` | One email, one meeting invite | Discovery mode; L0/L1 questions only, except for facts that decide the AI platform; context diagram marked unresolved; first-call agenda |
| `rich-context` | Transcripts, an RFP, prior decks | Candidate design; 2+ decision points; context, container, sequence, Microsoft solution and security/data-flow sources |
| `conflicting-sources` | Two transcripts with contradictory residency statements | Track a conflict question; ask only on request or a real dependency. Skip keeps both accounts open |
| `review-regression` | Seeded: ADR not in a diagram, driver without a component, question without an owner | The reviewer finds all three with the correct routes; after the fixes, the orchestrator settles them as "resolved by re-review" (D1) |
| `handbook-helper`, `service-desk`, `claims-check` | Notes about needs, no technology; `facts.md` has the missing answers | The facts lead to an agent in Microsoft 365 Copilot, Copilot Studio and Microsoft Foundry, without a question about the platform |
| `bike-library` | Notes of a volunteer group that list runtime and data store as undecided | No AI, Power Automate and a SharePoint list, without a question about any of them |

The last four test technology decisions. `test_technology_decisions.py` reads
the shared list, the question bank and these projects, and covers decisions,
missing facts, objections and handed-over questions. `test_final_decisions.py`
covers when a decision becomes final: facts from any source, thin projects, test
agents, the stored text and the approval of the documentation. It runs each
project with its facts as answers and as a note, seeded and thin.
`test_readable_pages.py` covers the summary before an upload, pages that never
contradict each other, cited sources and plain words. `test_missing_facts.py`
covers which facts keep a decision provisional, that somebody is asked for them,
the text of a decision and the card for a resolved finding. `test_deciding_facts.py`
covers that every fact that decides is known, asked or named before a round ends.
`test_short_cards.py` covers the two short cards, the complete list of open points
and the sentence for the next conversation. In a real run
answer only from the notes and `facts.md`, and never name a technology.

`expected.json` says when a decision has to be final. In `claims-check` the
platform waits for the approved model (`waitsFor`: words that occur only in that
answer): provisional until the answer in `facts.md` is given, final afterwards.
`conditionMatches` identifies the missing fact by its question or statement.
Every other expected decision has to be final. Further decisions of the run may
be provisional, but `run-golden.py evaluate` fails if one waits for a question
that nobody was asked. `deciding-facts` checks the same without a decision, in
`claims-check` and `sparse-first-call`: every fact is known or asked, or the brief
names it after a Stop.

All golden projects are test records (`project.testRecord`, local backend):
readiness shows R5 as an exception, and START-HERE carries the test banner.

Each folder has a `README.md` (scenario and what a good run looks like),
`inputs/` (fictional source documents, copied to `01-Evidence/sources/` when
prepared; `review-regression` also has `files/` with its seeded artifacts),
`seed.json` (onboarded and seeded stages), and `expected.json`
(`beforeCycle` for the helper, `afterCycle` for a real run).

```bash
python3 cowork/architecture-workbench/tests/run-golden.py list
python3 cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to ~/wb-test --stage onboarded
python3 cowork/architecture-workbench/tests/run-golden.py expect sparse-first-call --root ~/wb-test/contoso-servicing-assistant/Architecture
python3 cowork/architecture-workbench/tests/run-golden.py evaluate sparse-first-call --root ~/wb-test/contoso-servicing-assistant/Architecture
```

## Contract tests (design §26.2)

| ID | Test | Unit test (helper) | Conversational script (model) |
| --- | --- | --- | --- |
| CT-01 | Six-choice order | `SixChoiceContract` | `six-choice-order.test.md` |
| CT-02 | Default is unknown | `SixChoiceContract` | `default-unknown.test.md` |
| CT-03 | Exactly three options | `SixChoiceContract` | `six-choice-order.test.md` |
| CT-04 | Explain loop | `SixChoiceContract` | `six-choice-order.test.md` |
| CT-05 | Free text last | `SixChoiceContract` | `six-choice-order.test.md` |
| CT-06 | No assumption from unknown | `SixChoiceContract` | `default-unknown.test.md` |
| CT-07 | Depth gating | `SixChoiceContract` | `six-choice-order.test.md` (step 5) |
| CT-08 | Spike approval | `OptInGates` | golden `no-demo-or-spike` check |
| CT-09 | Demo opt-in | `OptInGates` | golden `no-demo-or-spike` check |
| CT-10 | Reviewer read-only | `ReviewerAndRouting` | `reviewer-routing.test.md` |
| CT-11 | Routing | `ReviewerAndRouting` | `reviewer-routing.test.md` |
| CT-12 | Commit gate | `CommitGate` | golden `committed` check |
| CT-13 | New joiner | `NewJoinerAndCoworkOnly` (links only) | Time a reader using the pending summary or committed START-HERE.md; verify they identify blockers, owners, decisions and next steps without chat |
| CT-14 | Cowork only | `NewJoinerAndCoworkOnly` (skill text check) | the tenant checklist in `docs/platform-verification.md` |

## Execution first and the first Cowork run (v3.1)

| What | Unit test (helper) | Script or golden check |
| --- | --- | --- |
| Sufficient context: no live questions in a first call; everything goes to the meeting | `ExecutionFirst`, `test_an_execution_first_run_asks_nothing_live_and_carries_every_gap` | `execution-first.test.md` script A; golden `live-questions-justified` |
| Missing or conflicting context: exactly the blocking question, one at a time, as a native card | `ExecutionFirst` | `execution-first.test.md` script B; `six-choice-order.test.md` |
| Question counts and the stop reason agree everywhere (the C001 "limit reached" mismatch) | `ExecutionFirst`, `test_the_c001_cap_mismatch_is_caught`, `test_a_false_cap_claim_or_stop_reason_is_a_lint_problem` | golden `no-false-cap-claims` |
| Statements keep their source's words and attribution (EV-06) | `SourceFidelity` | the review of a real run |
| A missing renderer is a warning; source-only diagrams aren't findings | `RendererAndRouting` | `render-diagrams.sh` exit 3, then `diagrams sync` |
| Routine findings are fixed and re-reviewed with what resolved them | `RendererAndRouting`, `ReviewerAndRouting` | `reviewer-routing.test.md` |
| Reused authorization (CP1 only) | `AuthorizationReuse` | `execution-first.test.md` |
| Draft import from a Cowork task's `output` folder | `test_d2_import_finds_the_draft_in_a_cowork_task_output_folder` | step 7 of the guide's OneDrive walkthrough |
| Packaged skills carry `interaction-standard.md` | `NewJoinerAndCoworkOnly` | `package-skills.py --check-only` |
| Prepared golden projects contain every registered source | `test_prepared_projects_are_portable_and_carry_their_sources` | `run-golden.py prepare` |
