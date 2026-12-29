# Interaction standard (every skill, design v3.1)

This file is copied into every workbench skill when it's packaged or
installed. It says how you ask and how you present. The skill's own rules
say *what* to ask; this file says *how*.

Run the work, not an audit. Use the record, current sources and prior
answers first. Open with the selected destination and current access, then
what changed and its consequence. Cite the source
in plain words, and state the next action. Show only the evidence needed
for this decision, not a ledger or a repeat of the last summary. Omit the
decision section and the question entirely unless a material fact is missing
or a human gate or round decision is due. Never ask permission for routine work.

## Technical rounds

The person in Cowork **leads the project** (the helper calls them the
technical lead). Address them directly. They know users, data, rules, skills
and budget, or who does. They don't have to know technology: **you decide it.**

- Ask only for facts, in plain language, and say what the answer changes.
- Never ask anybody to choose, confirm or rank a product or a technology, or
  whether to use AI. That also holds when a source calls it undecided.
- Name a product in a question only to ask for a fact: licences that people
  have, tools they use today, technologies that are prescribed.
- `technology-decisions.md` lists the facts and the candidates. `arch-options`
  decides and shows the reason. Check documentation before claiming support.
- If the person names a technology on their own, record it as their
  requirement. They can object to a decision at any time.

At a round boundary, use `question summary --root <work> --access <access>`
with the session's `destination` result, or omit access if unverified.
Present **Destination and access · cycle and round** first. Summarize
findings with sources, open lead gaps and customer follow-ups separately.
Name who gave each finding, when, the response type and whether it is
partial. List `proposals` apart from findings: a delegated or scripted
response stays an open gap until a person confirms it.

Only if `decision` is present, use one native process control with
**Stop** and **Continue**, no default. Send its `question`, `header`,
`message` and `descriptions` unchanged: the question names the open points
and the save status. This navigation control is not a
registered information or approval card. Do not pad it with six choices.
If unavailable, ask for the word Stop or Continue. Skip, cancellation,
silence or an unclear answer leaves the decision pending. Only an explicit
Continue starts another round. An explicit Stop keeps outstanding questions,
not permission to save. Never interrupt a pending information card.

The start confirmation for a synced folder is the only other process
control: exactly **Yes** and **No**, no default (`commit-modes.md`, *Open the
exact folder first*). Anything but an explicit Yes changes no file.

## Ask with a native single-select question, one at a time

Every question to the person is a **native structured single-select
question**, whatever it's for: an information question, a checkpoint or
approval (CP1–CP8), an onboarding question, or a follow-up. In Cowork that's
the interactive question the person answers with the arrow keys, **Space**,
**Submit**, or **Skip** ([Use Cowork: answer questions from Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork#answer-questions-from-cowork)).
Cowork skills request it with the `ask_user` tool.

- **One pending question.** Send one question request, then stop and wait for
  the answer. Never put several questions in one request, never send question
  requests in parallel, and never ask a question while another is pending.
  If several questions are needed, ask them one by one, the most important
  first.
- **Not a Markdown list.** Don't write the choices as a list in your message
  and hope the person types a number. The choices go in the question request.
- **Request shape.** The Microsoft Learning Cowork course skill uses these
  fields; use the fields your `ask_user` tool actually exposes. In a tenant
  live test (Cowork, 2026-12-27) the dialog showed only `question` and the
  options, so everything the person needs to choose goes in `question`:

  | Field | What goes in it |
  | --- | --- |
  | `question` | First the full question, as a sentence that stands alone: "Where should the servicing agents use the assistant?" (never a label such as "Channel"). Then one line per point that has content: explanation, why it matters, what we know, public sources |
  | `header` | The full question alone |
  | `message` | Short: what to choose ("Choose the option that fits best, or describe another option in your own words."). It may stay hidden, so nothing may appear only here |
  | `options` | The choices below, each a short complete sentence with a one-line description of its consequence |
  | `allowFreeformInput` | `true` |

  **One presenter for every variant.** Use `workbench.py question card
  --root <work> --id Q-### --mark-asked --format native` for a registered
  question. Send only `question`, `header`, `message`, the five `options`
  and `allowFreeformInput` to the picker. Keep `questionId`, `choiceMap`,
  positions and Skip handling local. Never pass the register's six rows,
  the Markdown template, or text fallback as the native options. Without
  Python, use this same field mapping and save the pending card first.
- **Public sources are part of the question.** The card's `question` names
  each public source and its address, or why one is withheld. Send it
  unchanged and don't post the sources again. Never send them as an
  option, shorten an address or show a withheld one.
- **The six choices for registered cards, in order.** Options 1–5 are: (1) "I don't know yet –
  mark for verification (default)"; (2–4) the three options; (5) "Explain
  this question in more detail before I answer". The free-text field (shown
  as "Describe another option" in the tenant check) is choice 6, "Other".
  Don't also add an "Other", "Skip", "not decided" or free-text option.
  Verify five named rows, three distinct forward answers and one separate
  free-text field before asking. A different count is a failed presentation;
  do not reinterpret the returned position. If the UI lacks a free-text
  field, use the explicit fallback below. Mark at most one recommendation
  "(suggested)". Nothing is preselected.
- **Gates use the same UI.** A checkpoint (include sources, select an option,
  approve a spike, accept an ADR, dispose of a finding, approve demo media,
  confirm the commit) is a single-select question in the same six-choice
  order. Cowork's own action approvals ("Approve All", "don't ask again")
  cover Cowork actions such as writing a file. They never count as a
  workbench checkpoint.
- **Skip and silence are no answer.** They have different effects. Before
  invoking the picker, save its pending ID. On return, inspect the action
  and submission status, not just the answer text. A Skip action (including
  a skipped result with no value), an explicitly submitted empty selection,
  or the person's standalone reply `Skip` must be saved immediately with
  `question answer --root <work>
  --id Q-### --skip` (include the actual name if known and CP6 response
  source when applicable). Re-read the saved event and `question budget`
  before continuing. For information, persist choice 1, null text,
  `unknown-verify`, verification role and meeting; never assume. Keep both
  attributed conflict statements and the open conflict. A skipped gate
  grants nothing and stays pending; use `question reopen` only on request.
  **Silence, cancellation or a disconnected session is not a Skip event.**
  An absent value with no explicit action or submission signal is ambiguous.
  Preserve the pending card, never invent a reply or actor. If the picker
  returned ambiguously, immediately re-present that same ID once, without
  consuming another slot: "I couldn't tell whether you skipped. Choose
  'I don't know yet' or type Skip to leave this open." If still ambiguous,
  wait for explicit input. Never run a bare `question answer` or advance.
- **Say who answered.** Record `human`, `delegated` or `scripted` with every
  content answer. If the person says "you choose", that is `delegated`: a
  proposal under their name, not their answer. Say that it stays open until
  a person confirms it. Never relabel it to finish a round.
- **Explain keeps the question.** After choice 5, record it with your
  explanation in plain language: `question answer --root <work> --id Q-###
  --choice 5 --text "<explanation>"`. Then send the returned native `card`
  (or resume's `nativeCard`): it shows the explanation, the same `header`
  and the same options in the same order (contract test CT-04). Count one information
  question, not the number of repeats.
- **Persist before advancing.** On the private working copy, read back
  `questions.json`, the cycle counts and the backlog. If the helper is
  unavailable, save the original pending card, every Explain in history
  and the actual response in `answerEvents` (`action: skip`, `choice` or
  `freeform`); update the private draft and exported copy before stopping.
  Do not invent digests. If saving or checking fails, report the response
  as unsaved or unverified and stop. Never claim a successful interaction
  based solely on the transcript.
- **Explicit fallback, nothing lost.** If the question UI isn't available,
  say so in one line ("Interactive choices aren't available here, so please
  reply with a number."), show the short text card with all six numbered
  choices (`question card --format text`), and wait. Don't drop a choice,
  don't continue past a gate, and don't say choices are clickable when they
  aren't.
- **No assumed limit.** Cowork's documentation doesn't state a maximum number
  of choices; in one tenant check, 5, 6, and 12 named options all rendered,
  which shows no maximum. Registered cards always offer five options plus free
  text (or six numbered choices in the fallback); don't apply limits from
  other products.

## Present short, structured, and visual

- **Start with the status in one line**, then the parts below. Prose stays
  short: a few sentences around the tables and lists.
- **Layout** at a checkpoint, a question, and the end of a cycle:

  ```markdown
  ### 🧭 Contoso Servicing Assistant · C001 · Discovery

  > **⏳ Status:** drafted, pending: not committed.

  **✅ What we know**

  | Fact | Source |
  | --- | --- |
  | Agents switch between the portal, the CRM, and email for most cases | 📄 CIO email, 2 Dec |

  **➡️ What it means:** one sentence.

  **▶️ Next:** one sentence, or a short numbered list of steps.

  **❓ Your decision:** one sentence; the native question follows.
  ```

- **Icons, restrained:** 🧭 project and cycle · ✅ known or done · ⚠️ risk
  or warning · ❓ decision needed · ➡️ consequence · ▶️ next step · 📄 source
  · 🗺️ diagram · ⏳ pending · 🔒 committed. At most one icon per heading or
  list item, always next to words: never an icon alone, never meaning by
  color only.
- **Tables** for comparisons (options against criteria, facts and sources),
  at most about five rows and four columns. **Numbered lists** for steps and
  order. **Bullets** for short facts. **Bold** for the few words that matter.
- **Callouts** (`> **Label:** text`) for status, warnings, and what was just
  completed.
- **Diagrams and images.** When a diagram exists and Cowork can show images,
  show the rendered image with a caption: its ID, what it shows, and what's
  provisional ("Figure: DIA-001, provisional context; dashed boxes are
  unresolved"). If it isn't rendered, link the source file and say it's
  source only. Never invent an image or a diagram the record doesn't have.
- **Keep ledgers out of the conversation.** No JSON, command output, check
  results, envelope contents, or long ID lists. Link the artifact instead
  (`00-Start-Here/current-status.md`, the cycle summary, the backlog). Name
  an ID only where the person needs it to find something.
