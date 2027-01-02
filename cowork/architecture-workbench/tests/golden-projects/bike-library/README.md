# Example project: backup mechanic finder

A volunteer group without an IT team needs a backup when a mechanic cancels. The people know their needs, not the technology. This tests
that the Workbench asks for facts and decides itself (#425).

- `inputs/project-notes.md`: what Kim Berg (coordinator) wrote down.
- `facts.md`: the deciding facts that are missing there, for the tester only.
- `seed.json`: *onboarded* has only the notes, *seeded* has them as evidence.
- `expected.json`: the facts as answers of the question bank, and the expected
  technologies (AI platform: none, Runtime: Power Automate, Data store: SharePoint list).

## Run it

```text
python cowork/architecture-workbench/tests/run-golden.py prepare bike-library --to <folder> --stage onboarded
python cowork/architecture-workbench/tests/run-golden.py evaluate bike-library --root <Architecture folder>
```

Answer only from the notes and `facts.md`, and don't name a technology. A good
run asks for the missing facts, also for licences, the owner and the time limit
for data (#573), but never for a technology or a closed network: there is no Azure. The decision is final as
soon as its own facts are there, even if other topics are still thin, and the
conversation shows the stored text (`option text`).
