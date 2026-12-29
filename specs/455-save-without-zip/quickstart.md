# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_direct_upload.py`
- Full: every `cowork/architecture-workbench/tests/test_*.py` file with
  `python -m unittest`, at most four files at once
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

In the live test, with synthetic data:

1. Create a new project. The last card names the number of files and the full
   folder, Cowork shows one prompt, and nothing has to be unpacked.
2. Run both blocks unchanged in a PowerShell window. The project is ready. An
   agent without a terminal writes the evidence file by hand.
3. Finish a cycle. The folder is visible above the prompt, and the PC path
   isn't asked again.
4. In the prompt, uncheck two files. Cowork names exactly these two and offers
   only them again.
5. On the PC, import while a file is still missing. The message names it, and
   the same block works after the sync.
6. Commit with the second block, then delete `Architecture-drafts/<cycle>`.
