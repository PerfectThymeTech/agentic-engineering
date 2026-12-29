# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_visible_state.py`
- Full: every `cowork/architecture-workbench/tests/test_*.py` file with
  `python -m unittest`, at most four files at once
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

In the live test, with synthetic data:

1. Create a new project. Cowork posts the message with the zip and the full
   target path, and asks for one confirmation.
2. Unpack the zip on the PC and run the given commands. The project is ready,
   and a first cycle can start.
3. Finish a cycle. Cowork posts the same kind of message and asks for one
   confirmation. Import, summary and commit work on the PC.
4. Before the step on the PC, Cowork doesn't call the project or cycle saved.
