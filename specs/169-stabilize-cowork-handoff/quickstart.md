# Validation guide

From the repository root, use Python 3 and fresh private local directories.
Do not prepare inside an active installation or use real project records.

```text
python -m unittest discover -s cowork/architecture-workbench/tests -v
python cowork/architecture-workbench/tools/validate-schemas.py --self-check
python cowork/architecture-workbench/tools/lint-artifacts.py --skills
python cowork/architecture-workbench/tools/workbench.py build-info
python cowork/architecture-workbench/tools/package-skills.py --out NEW_EMPTY_DIRECTORY
```

1. First reproduce missing receipts, lost Skip, stale history, a missing
   acceptance dependency and concurrent local acquisition on baseline copies.
   Require refused invalid inputs and exactly one winner after correction.
2. On a clean export of the candidate commit, repeat the commands, compare
   archives and extracted contents with a second build, and run `build-info`
   from both layouts. A changed companion file must fail verification.
3. Exercise fresh sparse, conflict, rich and blind-review drafts through
   the packaged helper. For each use `cycle preflight --record BASE --draft
   OUTPUT --user "Test Operator"` then `cycle import` with the same arguments
   and `--work NEW_PRIVATE_WORK`. Confirm pending, not committed. Check
   separate `cycle stage` on a duplicate and use the [contract](contracts/handoff.md).
   Never repair output by hand. Run three-cycle supersession and failure
   recovery only on separate disposable fictional simulations.
4. Report actual live observations separately. Only after authorized access
   to the verified candidate, confirm standard Claude Opus 5.5 before each
   submission and on every resume. Stop on ambiguity, Auto, Fast or reversion.
   Check actual picker, persistence, visual legibility and all four handoffs.
   Record blockers privately; do not infer a live pass from simulation.
