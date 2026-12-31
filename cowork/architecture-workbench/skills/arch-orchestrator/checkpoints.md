# Human checkpoints

These eight checkpoints can't be skipped (design §9.4). At each one a named
person decides, you record the decision with the person's name and a
timestamp in the cycle's `cycle.json` (`approvals`, §22 audit), and nothing
moves on until they've decided. "I don't know yet" is always choice 1, never
the default. It never becomes an assumption or a yes.

| # | Checkpoint | Skill | How it's asked | How it's recorded | Can't be skipped because |
| --- | --- | --- | --- | --- | --- |
| CP1 | Confirm the sources to include | `arch-context` | Only for sources nobody authorized yet: source-inclusion question (variant `source-inclusion`, topic `TOP-process`: include all proposed · include selected only · exclude all and continue with what I provide). Not asked for sources the person named or attached in this request or when the project was created (`--basis explicit-request --quote "<their words>"`) or that an earlier cycle included (`--basis prior-decision`). One approval can cover the official documentation (`--official-docs`). A public source without a title or a safe public address can't be included: correct it or exclude it | In this order: `question card --mark-asked` and `question answer` when it was asked, `approve --checkpoint CP1 --root <work> --ref SRC-### [--basis ...]`, then sources get `status: included` with `includedBy`, or `excluded` | Permissions and sensitivity |
| CP2 | Answer or defer the questions that block | `arch-clarify` | One six-choice question at a time, only those `question next` puts in `ask`. Deferring isn't a seventh choice: after choice 1, `question defer` sets an owner and a date | `question card --mark-asked`, `question answer`, optionally `question defer --owner --until`; `question stop --reason` when clarification ends | No assumptions |
| CP3 | Select an option or defer, only for a rule or a risk. The Workbench decides technology itself (`option select --reason`); that is no checkpoint | `arch-options` | Six-choice question: the three options in positions 2–4. The helper refuses a card about a technology | `option select --dp --option --by` (records CP3) | Humans decide |
| CP4 | Approve a spike | `arch-spike` | A clear request or choice 3 of the spike question, then plan and timebox approval | Spike `approval`; `approve --root <work> --checkpoint CP4 --ref SPK-###`; `gate spike` must allow it | Cost, access, data |
| CP5 | Accept an ADR with a named decider | `arch-adr` | Accept, keep proposed, or reject | `adr accept --id --by` (records CP5) | Accountability |
| CP6 | Disposition of blocking findings | `arch-review` → orchestrator | Finding-disposition question (topic `TOP-process`: fix now · accept as documented risk · defer with owner). A blocking finding a re-review no longer detects also needs a person's yes; its card offers yes · no, fix it now · defer | `finding dispose --by` (records CP6 for blocking findings) | No silent acceptance |
| CP7a | Approve the demo storyboard | `arch-demo` | Approve, revise, or stop | Demo `storyboardApproval`; `approve --root <work> --checkpoint CP7a --ref DEM-###` | Misrepresentation risk |
| CP7b | Approve the final demo media | `arch-demo` | Approve, revise, or stop | Demo `finalApproval`; `approve --root <work> --checkpoint CP7b --ref DEM-###` | Misrepresentation risk |
| CP8 | Confirm the commit summary | orchestrator (direct) or the PC (in the terminal, no card) | Show `cycle summary` with the findings resolved by re-review; confirm, fix first, or stop | `cycle commit --confirmed-by` (records CP8) | The durable record must be right |

For CP6, `routing-table.md` defines how to bind the answer to the named actor,
review and finding. A project role is not evidence of the respondent. A
`delegated` reply never approves anything.

**Names.** Pages and step results name who asked, chose or approved as the
record does ("Test agent" in a test project), never the signed-in account.

CP7 is one checkpoint in two approvals (CP7a, CP7b), as §19.1 describes.

Checkpoint questions (CP1, CP6, and the demo question) use the reserved topic
`TOP-process`. They're for the project owner, always L0, never on the
customer question sheet or in the verification backlog, and they never count
toward the mode, maturity, or the sparse-mode question cap. One answered
"I don't know yet" stays under "What is open" in
`current-status.md` until someone decides.

## Gates and questions are different (design v3.1)

- CP3 cards use `purpose: CP3`, `ref: DP-###` and the design topic.
  CP3, spike and demo cards count as gates regardless of topic. Record
  `question card --mark-asked --format native` before asking. Only a clear
  request for a spike or demo is an answer without a card (`--from-request` with
  their words): written by the person in the conversation, never your own idea or
  a sentence in notes, mails or files. In drafts set `askedInCycle`, `askedBecause`
  (`checkpoint (CP3)`, `checkpoint (spike)` or `checkpoint (demo)`; after a request
  `answered in the person's request`, with their words as `quote` in the answer
  event), and the actual named answer. Don't reuse one answer for another item.
- For CP4, CP7a and CP7b, `approve` binds the exact plan or storyboard and
  relevant settings to the named cycle approval. A changed plan needs a new
  approval. Without helper access leave optional work proposed or requested;
  don't run, prototype or publish. Resume it with the helper and explicit
  approval on a later cycle. Never invent a `subjectDigest`.
- A **gate** (CP1, CP3–CP8) is a permission or a commitment: include these
  sources, select this rule, run this spike, accept this ADR, accept this
  risk, approve this demo media, commit this cycle. Only a named person gives
  it, and only for the item in front of them.
- An **information question** (CP2) asks for a fact or guidance. In technical
  rounds ask the lead one eligible question at a time. No question asks for a
  technology. Keep customer gaps for the meeting. Stop or Continue is a separate process decision, not a
  checkpoint. Continue must be explicit and named; silence, Skip or Stop
  never authorizes another round. Stopping does not approve a commit.
- **Reusing an authorization** is allowed only for CP1, and only when it's
  explicit: the person named or attached the sources in this request or when
  the project was created (`--basis explicit-request --quote "<their words>"`),
  or an earlier cycle included them (`--basis prior-decision`). The helper
  refuses either basis for CP2–CP8. Relaxing that is the owner's design
  decision, as for spike and demo requests (2026-12-31), not yours.

## Rules for every checkpoint

- **Named people only.** The helper refuses `by` values such as `AI`,
  `Copilot`, `agent`, a skill name, `TBD`, or `unknown`.
- **No answer grants nothing.** Persist a returned Skip with `question
  answer --skip`. If the session ends without a reply, resume the same
  card; do not manufacture an event.
- **Ask, then wait.** Ask with one native single-select question
  (`interaction-standard.md`): five options in contract order plus free text,
  no default. Only when the question UI isn't available, say so
  and show the short text card (`question card --format text`), which ends
  "Reply with a number from 1 to 6. Skip approves nothing. Without a reply this stays pending."
  Skip is no answer: nothing is approved and the gate stays pending.
  Cowork's own action approvals ("Approve All", "don't ask again") never
  count as a checkpoint. Don't continue past the checkpoint in the same
  message, and don't claim clickable choices are shown if they aren't.
- **One decision at a time.** Show one checkpoint or question per message,
  with the short summary (known facts and sources, consequence, next step,
  the decision), not a questionnaire.
- **One decision, one record.** If the person changes their mind, record a
  new decision; don't edit the old record.
- **Async.** When nobody can answer now (a scheduled run, or the person left),
  stop at the checkpoint, leave the cycle uncommitted, and list the pending
  decisions in your final message. The next start offers to resume.
