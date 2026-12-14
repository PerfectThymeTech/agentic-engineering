# Interaction standard (every skill, design v3.1)

This file is copied into every workbench skill when it's packaged or
installed. It says how you ask and how you present. The skill's own rules
say *what* to ask; this file says *how*.

Run the work, not an audit. Use the record, current sources and prior
answers first. Lead with what changed and its consequence, cite the source
in plain words, and state the next action. Show only the evidence needed
for this decision, not a ledger or a repeat of the last summary. Omit the
decision section and the question entirely unless a material fact is missing
or a human gate is due. Never ask permission for routine work.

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
  check (Cowork web, 2026-12-14), the full question in `question` became the
  dialog's visible title, so put the full question there (and in `header`):

  | Field | What goes in it |
  | --- | --- |
  | `question` | The full question, as a sentence that stands alone: "Where should the servicing agents use the assistant?" (never a label such as "Channel") |
  | `header` | The same full question |
  | `message` | Short: what to choose ("Choose the option that fits best, or describe another option in your own words."), the facts that matter with their sources, and what the answer changes |
  | `options` | The choices below, each a short complete sentence with a one-line description of its consequence |
  | `allowFreeformInput` | `true` |

  `workbench.py question card --format native` builds this request for a
  registered question.
- **The six choices, in order.** Options 1–5 are: (1) "I don't know yet –
  mark for verification (default)"; (2–4) the three options; (5) "Explain
  this question in more detail before I answer". The free-text field (shown
  as "Describe another option" in the tenant check) is choice 6, "Other".
  Don't also add an "Other" option. Only if a question UI has no free-text
  field, add "Other – type your own answer" as option 6. Mark a recommended
  option "(suggested)". Nothing is preselected in the dialog: "default"
  means what Skip and no reply do (choice 1), so never preselect or assume
  another option.
- **Gates use the same UI.** A checkpoint (include sources, select an option,
  approve a spike, accept an ADR, dispose of a finding, approve demo media,
  confirm the commit) is a single-select question in the same six-choice
  order. Cowork's own action approvals ("Approve All", "don't ask again")
  cover Cowork actions such as writing a file. They never count as a
  workbench checkpoint.
- **Skip and silence are no answer.** For an information question, Skip or
  no reply means choice 1: marked for verification, nothing assumed. For a
  gate, nothing is approved and the gate stays pending. Never treat Skip,
  silence, or an inferred fact as an approval.
- **Explain keeps the question.** After choice 5, explain in plain language,
  then ask the same question again: the same `header`, the same options in
  the same order (contract test CT-04).
- **Explicit fallback, nothing lost.** If the question UI isn't available,
  say so in one line ("Interactive choices aren't available here, so please
  reply with a number."), show the short text card with all six numbered
  choices (`question card --format text`), and wait. Don't drop a choice,
  don't continue past a gate, and don't say choices are clickable when they
  aren't.
- **No assumed limit.** Cowork's documentation doesn't state a maximum number
  of choices; in one tenant check, 5, 6, and 12 named options all rendered,
  which shows no maximum. The workbench always offers five options plus free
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
