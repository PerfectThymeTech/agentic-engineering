# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_save_block.py`
- Full: every `cowork/architecture-workbench/tests/test_*.py` file with
  `python -m unittest`, at most four files at once
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

In the live test, with synthetic data:

1. Create a new project. Run the one block unchanged and copy the last line
   into Cowork. Cowork goes on without another question about the save.
2. Finish a cycle. Read the summary in the terminal and answer No. Run the same
   block again and answer Yes.
3. Copy the line with one wrong character first. Cowork asks for it again.
4. In a second cycle, close the window during the import. Run the same block
   again; it continues.
5. Check that Cowork shows no card for the final confirmation and names no
   number of prompts.
6. Delete the folders that the closing message names, then start the next
   cycle.
