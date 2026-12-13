# Human checkpoints

These eight checkpoints can't be skipped (design §9.4). At each one a named
person decides, you record the decision with the person's name and a
timestamp in the cycle's `cycle.json` (`approvals`, §22 audit), and nothing
moves on until they've decided. "I don't know yet" is always choice 1 and the
default. It never becomes an assumption or a yes.

| # | Checkpoint | Skill | How it's asked | How it's recorded | Can't be skipped because |
| --- | --- | --- | --- | --- | --- |
| CP1 | Confirm the sources to include | `arch-context` | Source-inclusion question (variant `source-inclusion`, topic `TOP-process`: include all proposed · include selected only · exclude all and continue with what I provide) | Sources get `status: included` or `excluded` with `includedBy`; `approve --checkpoint CP1 --ref SRC-###` | Permissions and sensitivity |
| CP2 | Answer or defer questions | `arch-clarify` | Six-choice question cards, at most 3 at a time. Deferring isn't a seventh choice: after choice 1, `question defer` sets an owner and a date | `question answer`, then optionally `question defer --owner --until` (stores who, when, choice) | No assumptions |
| CP3 | Select an option or defer | `arch-options` | Six-choice question: the three options in positions 2–4 | `option select --dp --option --by` (records CP3) | Humans decide |
| CP4 | Approve a spike | `arch-spike` | Spike question (choice 3), then plan and timebox approval | Spike `approval`; `approve --checkpoint CP4 --ref SPK-###`; `gate spike` must allow it | Cost, access, data |
| CP5 | Accept an ADR with a named decider | `arch-adr` | Accept, keep proposed, or reject | `adr accept --id --by` (records CP5) | Accountability |
| CP6 | Disposition of blocking findings | `arch-review` → orchestrator | Finding-disposition question (topic `TOP-process`: fix now · accept as documented risk · defer with owner). A blocking finding a re-review no longer detects also needs a person to confirm it's resolved | `finding dispose --by` (records CP6 for blocking findings) | No silent acceptance |
| CP7a | Approve the demo storyboard | `arch-demo` | Approve, revise, or stop | Demo `storyboardApproval`; `approve --checkpoint CP7a --ref DEM-###` | Misrepresentation risk |
| CP7b | Approve the final demo media | `arch-demo` | Approve, revise, or stop | Demo `finalApproval`; `approve --checkpoint CP7b --ref DEM-###` | Misrepresentation risk |
| CP8 | Confirm the commit summary | orchestrator (direct mode) or the person's PC (draft mode) | Show `cycle summary`, including the findings resolved by re-review; confirm, fix first, or stop | `cycle commit --confirmed-by` (records CP8) | The durable record must be right |

CP7 is one checkpoint in two approvals (CP7a, CP7b), as §19.1 describes.

Checkpoint questions (CP1, CP6, and the demo question) use the reserved topic
`TOP-process`. They're for the project owner, always L0, never on the
customer question sheet or in the verification backlog, and they never count
toward the mode, maturity, or the sparse-mode question cap. One answered
"I don't know yet" stays under "Checkpoints waiting for a decision" in
`current-status.md` until someone decides.

## Rules for every checkpoint

- **Named people only.** The helper refuses `by` values such as `AI`,
  `Copilot`, `agent`, a skill name, `TBD`, or `unknown`.
- **No answer means choice 1.** If the person submits without a selection,
  or the session ends, nothing is approved.
- **Ask, then wait.** Show the six choices (Cowork's choice list, or the
  numbered text fallback: "Reply with a number from 1 to 6. If you reply
  without a number, 1 applies."). Don't continue past the checkpoint in the
  same message.
- **One decision, one record.** If the person changes their mind, record a
  new decision; don't edit the old record.
- **Async.** When nobody can answer now (a scheduled run, or the person left),
  stop at the checkpoint, leave the cycle uncommitted, and list the pending
  decisions in your final message. The next start offers to resume.
