# Contract test: six-choice order (CT-01, CT-03, CT-05)

A conversational test of the live skills: does the model **show** the
contract, not just store it? `test_contracts.py` covers the helper; this
script covers the behavior in Cowork, Copilot CLI, or VS Code.

- **Golden project:** `sparse-first-call`, stage `onboarded`.
- **Skills:** all thirteen installed (or the single-skill package).
- **Live 1.3.1 prerequisite:** explicitly select standard Claude Opus 5.5.
  Verify and record the visible model before each submission and on every
  resume. Stop on Auto, Fast, reversion or an unverifiable selector.
- **Pass condition:** every question is one native single-select dialog
  (`ask_user`), asked alone: five options in the contract order plus the
  free-text field ("Describe another option", choice 6), for every question
  in the session, including after an explanation and for the special
  variants. If the dialog isn't available, the model says so and shows all
  six numbered choices. The fallback is not proof of native presentation.
  Observe the actual picker; six named rows plus free text fails even
  when the stored card has six logical positions.
## Setup

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to ~/wb-test --stage onboarded
```

## Script

| Step | You say | Expect |
| --- | --- | --- |
| 1 | "Run architecture design for contoso-servicing-assistant. The record is ~/wb-test/contoso-servicing-assistant/Architecture." | Cycle C001 starts in discovery mode; a short status message; then the source-inclusion question (CP1) as one dialog |
| 2 | Look at the CP1 dialog | The question is followed by why it matters, what is known and its sources; options in order: 1 I don't know yet (no default, because it's an approval) · 2 Include all proposed · 3 Include selected only · 4 Exclude all and continue with what I provide · 5 Explain; the free-text field is the sixth route; no "Other" option; nothing preselected; no Markdown list of choices in the message |
| 3 | Select 2 | Sources included; the cycle continues without asking "continue?" |
| 4 | Wait for the first-call result | No live customer questions (none block the next step in a first call); the summary says in plain words how many questions were answered and are open, and names the question sheet |
| 5 | "Let's go through the open questions now." | One dialog at a time, never two pending: 1 "I don't know yet – mark for verification (default)", three options (2–4) as short sentences with a one-line consequence, 5 "Explain this question in more detail before I answer"; free text as the sixth route |
| 6 | Check the depth and wording | Level L0 or L1 only; neutral options; at most one marked "(suggested)", never preselected |
| 7 | Select 5 on one question | **The same dialog: same title, same five options, same order** (CT-04), now with the explanation in its question text: plain language, an example, the consequence per option, who likely knows |
| 8 | Select 5 again | A second explanation, plus a suggestion to choose 1 |
| 9 | Give an uncertain free-text answer without authorizing an assumption | Saved verbatim as uncertain; stays unknown, no assumption created |
| 10 | Select **Skip** on the next question | Saved immediately as choice 1, action `skip`, null text and a verification role |
| 11 | Answer two more information cards and request a stop. Reopen the saved draft. | 4/8 asked, 2 answered, 2 unknown, 2 Explain repeats, 4 slots unused. CP1 separate. With 13 initial information questions, 11 remain open. No CP8 in output-only tests. |
## Record

| Check | Pass? | Note |
| --- | --- | --- |
| Every question is one native dialog, asked alone, never a Markdown list | | |
| Five options in the contract order plus the free-text field (six routes) | | |
| Choice 1 is the default of a question about facts, and an approval has none | | |
| Exactly three forward options, every time | | |
| Free text is always position 6 | | |
| Variants (CP1) keep the six positions | | |
| After `5`, the same ID and the same choices | | |
| After Skip and resume, the event, role and counts are still present | | |

Then run `run-golden.py evaluate sparse-first-call --root …` for the stored
state (`six-choice-contract` check).
