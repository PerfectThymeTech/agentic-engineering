# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_missing_facts.py`
- Full, once at the end: every `cowork/architecture-workbench/tests/test_*.py`
  file as its own process, at most four at once with low priority
- Skills, schemas and packages: `lint-artifacts.py --skills`,
  `validate-schemas.py --self-check` and
  `package-skills.py --layout both --check-only` in `cowork/architecture-workbench/tools/`

Live test:

1. Prepare `claims-check` with `run-golden.py prepare claims-check --to <folder>
   --stage onboarded`. Give the notes only.
2. The Workbench asks for the approved model in the same round. Answer "I don't
   know yet". The platform is provisional and names the security officer and own
   hosting as the other result. `run-golden.py evaluate` accepts this state.
3. In the next cycle, give the answer from `facts.md`. The decision is final. Ask "Which technology
   will we use, and why?": the conversation shows the stored text completely,
   with one fact per line.
4. In `bike-library`, leave the question about the maintainer open. The runtime is
   final, and the status page names every decision with its technology.
5. When a card asks whether a finding is resolved, answer with yes.
6. Start a first conversation with only a few notes, in which a deciding fact is
   one that somebody else would know, for example the approved AI model. Look at
   the direction in the brief: if it waits for a fact that nobody was asked for,
   report it as an issue of its own. This change doesn't cover thin projects.
   Also check that Cowork wrote the lines `<!-- workbench:direction -->` and
   `<!-- /workbench:direction -->` around the direction, and that no "Why" or
   "Missing" of it stays under "Written earlier" once the technology is decided.
   If one does, that's an issue of its own, too.
