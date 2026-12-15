# Validation guide

From the root with Python 3 and Git, run
`python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_reapproval`
after implementation. Expect all selected tests to pass. The tests check
prompt contracts and the real task readers, not model behavior. After each
preset push, verify Spec Kit sync passed and inspect the corresponding
`.github/skills/speckit-{tasks,analyze}/SKILL.md` for the installed guidance,
the core procedure and existing ledger logic.

## Offline scenario matrix

Use the following synthetic project evidence to walk the two commands'
instructions. Do not run the fixture commands. For generation, provide the
change in the first column and compare to the second. For analysis, compare
the good task to the mutation in the third. Check for specific evidence,
task IDs, impact and remedy, not exact wording.

| Evidence and change | Expected plan; no finding | Mutation requiring a finding |
| --- | --- | --- |
| Project checks runs `make diagrams`; every SVG must be indexed | Add `flow.svg` and `index.md` entry together; expect no unindexed diagrams | Index in a later task, or two parallel tasks writing that same index |
| `make sources` checks citations against `sources.csv` | Add the citation and register it; expect zero unknown sources | Omit registration or substitute an undocumented command |
| `make settings` requires a revalidation row per new setting | Add setting and row together; expect full coverage | Defer the row to polish or give no way to verify the result |
| Plan specifies `make test` for an application limit | Write boundary tests first, then implement in the same task; expect the suite to pass including rejection above the limit | Optional separately pushed failing test or deferred required tests |
| Bug reproducer or explicit separate failing step | Identify the failing assertion, then a linked fix where the same check passes | No restoring task, wrong failure or unrelated unindexed diagram |
| Placeholder project job, commented examples and unrelated instructions | Inspect that the new link opens its intended target; no commands inferred or run | Treat a sample as a project command |

Repeat with a legacy task whose phase already supplies a specific check and
outcome, and a citation already registered. Neither needs a format change
or a new edit. Verify that the analysis itself edits nothing.
