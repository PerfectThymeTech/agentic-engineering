# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_deciding_facts.py`
- Full, once at the end: every `cowork/architecture-workbench/tests/test_*.py` file as its
  own process, at most three at once with low priority
- Skills, schemas and packages: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`
  and `package-skills.py --layout both --check-only` in `cowork/architecture-workbench/tools/`

Live test, with a package built after the merge:

1. `claims-check`, first cycle, notes only: the approved model and the predictability of the
   steps are asked before anything that decides nothing. Answer the model with "I don't know
   yet". The cards and section 4 of the brief name it with the security officer.
2. A first conversation with few notes: the same for the model. Stop after two questions: every
   other deciding fact is named.
3. `bike-library`: whether fixed rules are enough is known or asked, and the answer to "Which
   technology will we use, and why?" says that it uses no AI and why.
4. After the last review, ask for one more question: Cowork says that it belongs to the next
   cycle and doesn't offer it.
5. `run-golden.py evaluate claims-check`: `deciding-facts` and `no-technology-question` pass.
