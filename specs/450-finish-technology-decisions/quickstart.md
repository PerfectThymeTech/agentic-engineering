# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_final_decisions.py`
- Full, once at the end: every `cowork/architecture-workbench/tests/test_*.py`
  file as its own process, at most four at once with low priority
- Skills, schemas and packages: `lint-artifacts.py --skills`,
  `validate-schemas.py --self-check` and
  `package-skills.py --layout both --check-only` in `cowork/architecture-workbench/tools/`

Live test with a test agent only:

1. Prepare `service-desk` with `run-golden.py prepare service-desk --to <folder>
   --stage onboarded`, and say in the first message that a test agent acts.
2. Approve the official documentation once, on the card or in your own words.
3. Answer one deciding question on its card, and give the other fact as a note.
4. The decision is final after the note. Ask for it: the text in the
   conversation equals the output of `option text` and section 4 of the brief.
5. Accept the decision record as "Test agent" and save. Every page says that it's
   a test, and no real name appears as the one who answered or approved.
6. `run-golden.py evaluate service-desk --root <...\Architecture>` passes.
7. Repeat steps 1 to 4 with `handbook-helper`: it becomes final although other
   topics are thin.
