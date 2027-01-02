# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_live_run_findings.py`
- Full: every `cowork/architecture-workbench/tests/test_*.py` file with
  `python -m unittest`, at most four files at once
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

In the live test, with synthetic data:

1. Start a cycle in a project without a meeting date, name a date in the chat
   and ask for the meeting pack. After the commit, `START-HERE.md`,
   `current-status.md` and the agenda show it.
2. Close a major finding in the last review round. The committed agenda doesn't
   list it.
3. Use Cowork's own Skip button on a question card. The question stays open for
   verification, and the next card follows without another question about it.
4. Stop after a round with more than five open questions. The ones without any
   answer are named first.
