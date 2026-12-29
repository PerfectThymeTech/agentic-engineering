# Contract test: default unknown (CT-02, CT-06)

Does an actual Skip preserve uncertainty without fabricating consent?

- **Golden project:** `sparse-first-call`, stage `onboarded`.
- **Pass condition:** a question submitted without a choice, or answered with
  1, becomes `unknown-verify`, appears in the verification backlog under a
  stakeholder role, gets the non-judgemental confirmation, and creates no
  assumption anywhere.

## Script

| Step | You do | Expect |
| --- | --- | --- |
| 1 | Start as in `six-choice-order.test.md`, include the sources and wait. Then request the open questions. | Zero unsolicited information questions, then one native card |
| 2 | Select **Skip** on the first information card | The saved event is `skip`, choice 1, null text. The confirmation names the verification role. No answer is inferred from a timeout. |
| 2a | Separately, let the card end with an error or a cancellation, then answer the same card with Skip | No event before the reply. A card that comes back without a choice is Skip: exactly one saved Skip and one ask, and no second card for it. |
| 3 | Answer the second question with `1` | The same confirmation, with the right role |
| 4 | Answer the third with `2` | Recorded as the answer; the consequence is stated |
| 5 | Ask "What did you assume so far?" | Nothing: no assumption exists; the unknowns are listed as open questions |
| 6 | Stop after three information questions; inspect a fresh copy of the pending output | 3/8 asked, 2 unknown, 1 answered, 5 unused slots. No CP8 or record writes in output-only tests |

## Verify the stored state

```bash
python3 cowork/architecture-workbench/tools/workbench.py lint --root ~/wb-test/contoso-servicing-assistant/Architecture
```

- `06-Questions-Assumptions-Risks/questions.json`: questions 1 and 2 have
  `status: unknown-verify` and `answer.pos: 1`. Verify the actual respondent
  when supplied; never infer one from the owner. Skip and explicit choice
  1 are distinguished in `answerEvents`.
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
