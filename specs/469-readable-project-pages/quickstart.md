# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_readable_pages.py`
- Full, once at the end: every `cowork/architecture-workbench/tests/test_*.py`
  file as its own process, at most four at once with low priority
- Skills, schemas and packages: `lint-artifacts.py --skills`,
  `validate-schemas.py --self-check` and
  `package-skills.py --layout both --check-only` in `cowork/architecture-workbench/tools/`

Live test:

1. Prepare `bike-library` with `run-golden.py prepare bike-library --to <folder>
   --stage onboarded`, and give a second source that contradicts the first one.
2. Answer the questions until the round ends by itself. The card before the
   upload shows the contradiction first, then the open questions.
3. Choose *Not now*, name the date of the next meeting, and ask for the upload
   again. The card shows the date.
4. Upload and save. The summary on the PC has the same words (#468).
5. Before a review, put two sentences into the brief that cite the same evidence,
   for example "Dataverse stores equipment records": "Equipment records can be
   kept in Dataverse" and "Dataverse needs a licence of its own". The review
   accepts the first one and reports only the second one (EV-07). It then becomes
   an assumption or something to check.
6. Read the status page, the agenda, the question sheet, the cycle summary, the
   context summary and the backlog. All show the same date, findings and
   questions, and the status page can be read without knowing the Workbench.
