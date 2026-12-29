# Example project: handbook helper

Office staff ask about rules that are written down. The people know their needs, not the technology. This tests
that the Workbench asks for facts and decides itself (#425).

- `inputs/project-notes.md`: what Nora Lind (HR lead) wrote down.
- `facts.md`: the deciding facts that are missing there, for the tester only.
- `seed.json`: *onboarded* has only the notes, *seeded* has them as evidence.
- `expected.json`: the facts as answers of the question bank, and the expected
  technologies (AI platform: Microsoft 365 Copilot).

## Run it

```text
python cowork/architecture-workbench/tests/run-golden.py prepare handbook-helper --to <folder> --stage onboarded
python cowork/architecture-workbench/tests/run-golden.py evaluate handbook-helper --root <Architecture folder>
```

Answer only from the notes and `facts.md`, and don't name a technology. A good
run asks for the missing facts, never for a technology, and shows its decision
with the reason, the deciding facts and what would change it. Without enough
evidence for a design, the brief names it as a provisional direction.
