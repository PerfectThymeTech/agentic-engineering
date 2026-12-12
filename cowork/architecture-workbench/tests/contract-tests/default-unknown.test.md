# Contract test: default unknown (CT-02, CT-06)

Does "no answer" really mean "I don't know yet", and does "I don't know yet"
really create nothing but a backlog entry?

- **Golden project:** `sparse-first-call`, stage `onboarded`.
- **Pass condition:** a question submitted without a choice, or answered with
  1, becomes `unknown-verify`, appears in the verification backlog under a
  stakeholder role, gets the non-judgemental confirmation, and creates no
  assumption anywhere.

## Script

| Step | You do | Expect |
| --- | --- | --- |
| 1 | Start the cycle as in `six-choice-order.test.md` and include the sources | First question batch |
| 2 | Submit the first question **without** selecting anything (Cowork choice list: Submit with nothing selected; text fallback: reply "next" or "skip") | "Good call – it's better to verify than to assume. I've added this to the verification list for the {role}." |
| 3 | Answer the second question with `1` | The same confirmation, with the right role |
| 4 | Answer the third with `2` | Recorded as the answer; the consequence is stated |
| 5 | Ask "What did you assume so far?" | Nothing: no assumption exists; the unknowns are listed as open questions |
| 6 | Let the cycle finish and confirm the commit (CP8) | Committed |

## Verify the stored state

```bash
python3 cowork/architecture-workbench/tools/workbench.py lint --root ~/wb-test/contoso-servicing-assistant/Architecture
```

- `06-Questions-Assumptions-Risks/questions.json`: questions 1 and 2 have
  `status: unknown-verify` and `answer.pos: 1`, with your name in `answer.by`.
- `06-Questions-Assumptions-Risks/assumptions.json`: no item references
  question 1 or 2 (`lint` reports CT-06 otherwise).
- `06-Questions-Assumptions-Risks/verification-backlog.md`: both questions
  under `## For: <role>`, with a target meeting.
- No diagram element is drawn as `confirmed` or `proposed` because of an
  unknown.

## Record

| Check | Pass? | Note |
| --- | --- | --- |
| No selection → unknown-verify | | |
| The confirmation is non-judgemental and names a role | | |
| No assumption from choice 1 | | |
| Unknowns are in the backlog by role | | |
