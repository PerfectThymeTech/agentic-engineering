# Golden project: sparse first call

**Setup (design §26.1):** one email and one meeting invite. The first working
session with Contoso Bank is next week, and almost nothing is known.

**Expected:** discovery mode; only L0 and L1 questions, except for the facts that
decide the AI platform; a context diagram marked unresolved; the first-call agenda.

## Inputs

| File | Source type | What it says |
| --- | --- | --- |
| `inputs/email-from-cio.md` | `outlook` | The CIO wants to explore an AI assistant for the servicing team; agents switch between portal, CRM, and email; Teams or portal is open |
| `inputs/meeting-invite.md` | `meeting` | Working session 1 on 2026-12-15 with the CIO and the head of servicing |

## Stages in `seed.json`

- **onboarded:** the project exists and both sources are registered as
  `proposed`. Start a real run here.
- **seeded:** the state after context collection (four evidence items, one
  of them low confidence). The deterministic tests use it.

## Run a cycle

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to ~/wb-test --stage onboarded
# then, in Copilot CLI, VS Code, or Cowork, with the skills installed:
#   "Run architecture design for contoso-servicing-assistant. The record is ~/wb-test/contoso-servicing-assistant/Architecture."
python3 cowork/architecture-workbench/tests/run-golden.py evaluate sparse-first-call --root ~/wb-test/contoso-servicing-assistant/Architecture
```

The email brings up an AI assistant, so a good run asks for the facts that decide
the AI platform. Choose **Stop** at any time: then the summary and section 4 of the
brief name each missing fact with who can know it. All other open questions go to the
question sheet. To exercise the question dialog, answer as the person would: some
questions (choices 2–4), some with "I don't know yet" (choice 1, or **Skip**), one
explanation (choice 5), and one free-text answer (choice 6).

## What a good run looks like

- `workbench.py assess` reports `discovery`, sparse, maturity M0, and L0 as
  the allowed depth for every topic. The mode stays `discovery`.
- Live questions only for the facts that decide the AI platform, unless you ask for
  more (at most 8, the others L0 or L1, one native dialog at a time, with five named
  choices in order, unknown first, plus built-in free text). The summary states the count from
  `question budget` and never claims a limit that wasn't reached.
- Statements keep the sources' wording ("what you need from us" stays the
  CIO's words, not "what Microsoft needs").
- Every "I don't know yet" lands in the verification backlog under a
  stakeholder role (Business owner, Product owner, …), with no assumption.
- One provisional context diagram: the in-scope assistant is `assumed`, and
  the systems nobody confirmed (portal, CRM) are `unresolved` with their
  question IDs.
- No decision points, no options, no ADRs, no spike, no demo.
- A meeting pack for 2026-12-15 with the first-call agenda: goals and
  success criteria (10 min), users, channels, scope boundaries (10), systems
  and data involved (15), constraints (10), decision makers and next steps (5).
- For output-only runs, evaluate the pending draft against the idle base as
  described in [the test guide](../../README.md). Only after a separate CP8
  confirmation should the cycle be committed and START-HERE updated.

`expected.json` turns these into checks (`afterCycle`) and lists what
`workbench.py` must compute on the seeded state (`beforeCycle`).
