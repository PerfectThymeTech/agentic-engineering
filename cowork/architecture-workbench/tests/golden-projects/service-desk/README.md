# Example project: service desk

Employees report IT problems, and tickets follow a fixed procedure. The people know their needs, not the technology. This tests
that the Workbench asks for facts and decides itself (#425).

- `inputs/project-notes.md`: what Omar Reyes (IT service lead) wrote down.
- `facts.md`: the deciding facts that are missing there, for the tester only.
- `seed.json`: *onboarded* has only the notes, *seeded* has them as evidence.
- `expected.json`: the facts as answers of the question bank, and the expected
  technologies (AI platform: Copilot Studio).

## Run it

```text
python cowork/architecture-workbench/tests/run-golden.py prepare service-desk --to <folder> --stage onboarded
python cowork/architecture-workbench/tests/run-golden.py evaluate service-desk --root <Architecture folder>
```

Answer only from the notes and `facts.md`, and don't name a technology. A good
run asks for the missing facts, never for a technology. The decision is final as
soon as its own facts are there, even if other topics are still thin, and the
conversation shows the stored text (`option text`). A test agent may answer and
approve (`--response-source scripted`); it's named "Test agent" everywhere.
