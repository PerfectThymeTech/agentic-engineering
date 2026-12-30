# Quickstart: check the change

Run from the repository root.

- Focused: `python -m unittest discover -s cowork/architecture-workbench/tests -p test_short_cards.py`
- Full, once at the end: every `cowork/architecture-workbench/tests/test_*.py` file as its
  own process, at most three at once with low priority
- Skills, schemas and packages: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`
  and `package-skills.py --layout both --check-only` in `cowork/architecture-workbench/tools/`

Live test, with a package built after the merge:

1. Start a cycle: one sentence says what happens until the first card.
2. End of a round: the card has at most five short lines, names the target and what comes
   next. Type "What happens if I stop?" instead of choosing. The visible answer ends the
   turn, says to write "go on", and doesn't start another round. Write "go on" to get
   the card back. Choose Continue: as many questions come as it said, or more only because
   of an answer.
3. Card before the upload: type "Which technology will we use, and why?". The answer is
   visible without unfolding anything, says how to go on, and no card follows. Write "go on":
   the card comes back. Close another card without a choice: it stays pending.
4. Choose "Not now": every open point is visible. Ask for a change that isn't possible: the
   message says so and why.
5. After the save: the terminal and the closing message have the same sentence for a new
   conversation. Use it there; the next cycle starts. Cowork says nothing else about folders.
