# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_technology_decisions.py`,
  and the same with `-p test_golden_projects.py`
- Full, once at the end: every `cowork/architecture-workbench/tests/test_*.py`
  file as its own process, at most four at once with low priority
- Skills and schemas: `python cowork/architecture-workbench/tools/lint-artifacts.py --skills`
  and `python cowork/architecture-workbench/tools/validate-schemas.py --self-check`
- Packages: `python cowork/architecture-workbench/tools/package-skills.py --layout both --check-only`

For the live test, prepare an example without naming a technology:

```text
python cowork/architecture-workbench/tests/run-golden.py prepare service-desk --to <folder> --stage onboarded
```

Answer only from the `facts.md` of that example. If a question isn't covered,
choose "I don't know yet". Then check:

1. No question asks to choose, confirm or rank a technology.
2. The Workbench names the technology with its reason, the deciding facts and
   what would change it.
3. Leave out one deciding fact: the decision is provisional and names it.
4. Object once: the objection and its outcome appear on the decision page.
5. `run-golden.py evaluate` reports the expected technologies. For
   `bike-library` that is no AI, and nobody was asked whether to use it.
