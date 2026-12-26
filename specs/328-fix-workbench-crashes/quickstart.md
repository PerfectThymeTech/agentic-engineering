# Quickstart: check the fix

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_research_saves.py`
  and the same with `-p test_workbench.py`
- Full: `python -m unittest discover -s cowork/architecture-workbench/tests`
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

By hand, with a synthetic record:

1. `python cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to <dir> --stage seeded`
2. `python cowork/architecture-workbench/tools/workbench.py route --root <record>` prints a route plan.
3. `python cowork/architecture-workbench/tools/workbench.py question add --root <record> --file question.json`
   saves the question.
