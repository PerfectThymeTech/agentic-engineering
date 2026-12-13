# Workbench tests

Three layers, from fully deterministic to human-judged:

| Layer | What | How to run |
| --- | --- | --- |
| Unit and contract tests | `workbench.py` rules, the packaging tools, and the contract tests CT-01 to CT-14 against the helper (`test_workbench.py`, `test_contracts.py`, `test_golden_projects.py`) | `python3 -m unittest discover -s cowork/architecture-workbench/tests -v` |
| Golden-project evaluation | Deterministic checks of a **real** cycle run (the skills ran in Cowork, Copilot CLI, or VS Code) | `python3 cowork/architecture-workbench/tests/run-golden.py evaluate <name> --root <Architecture>` |
| Conversational contract tests and rubric | What the model shows and how good its output is | `contract-tests/*.test.md` scripts, scored with `evaluation-rubric.md` |

Run every command from the repository root. Everything uses the Python 3
standard library only.

## Golden projects (design §26.1)

| Name | Setup | Expected |
| --- | --- | --- |
| `sparse-first-call` | One email, one meeting invite | Discovery mode; L0/L1 questions only; context diagram marked unresolved; first-call agenda |
| `rich-context` | Transcripts, an RFP, prior decks | Candidate design; 2+ decision points; container and Microsoft solution views |
| `conflicting-sources` | Two transcripts with contradictory residency statements | A conflict is created and asked about; never auto-resolved |
| `review-regression` | Seeded: ADR not in a diagram, driver without a component, question without an owner | The reviewer finds all three with the correct routes; after the fixes, the orchestrator settles them as "resolved by re-review" (D1) |

All golden projects are test records (`project.testRecord`, local backend):
readiness shows R5 as an exception, and START-HERE carries the test banner.

Each folder has a `README.md` (scenario and what a good run looks like),
`inputs/` (fictional source documents; `review-regression` has `files/`
instead), `seed.json` (onboarded and seeded stages), and `expected.json`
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
| CT-13 | New joiner | `NewJoinerAndCoworkOnly` | open START-HERE.md in the synced library and follow the links |
| CT-14 | Cowork only | `NewJoinerAndCoworkOnly` (skill text check) | the tenant checklist in `docs/platform-verification.md` |
