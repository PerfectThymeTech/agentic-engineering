# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_visible_state.py`
  and the same with `-p test_contracts.py`
- Full: every `cowork/architecture-workbench/tests/test_*.py` file with
  `python -m unittest`, at most four files at once; one run with
  `python -m unittest discover -s cowork/architecture-workbench/tests` is equal
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

In the live retest, with synthetic data:

1. The first dialog shows the question, why it matters, what is known and the
   sources, and stays readable.
2. **Explain** shows the explanation in the repeated dialog.
3. **Stop or Continue** names the open points and the save state.
4. The full target path appears before Cowork asks to create a folder or
   upload files.
5. After the commit, the brief and agenda have no save status, and the summary
   lists CP8.
