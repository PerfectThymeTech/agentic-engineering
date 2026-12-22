# Workbench helper contract

Changes to existing commands and one new command. JSON output, exit codes and
error conventions stay the same. A refusal changes no file and gives one next
step.

## `question answer`

- `--response-source human|delegated|scripted` is required with choices 2, 3,
  4 and 6. Skip and Explain do not need it.
- `delegated` and `scripted` return `status: unknown-verify` and
  `proposal: true`, with empty `created`, `depth` and `unblocked`.
- Source, decision and demo approvals accept only `human`. CP6 accepts
  `human`, or `scripted` on a test record.
- A scripted CP6 response returns `status: unknown-verify` and
  `proposal: true`, with empty `created`, `depth` and `unblocked`. The finding
  is unchanged. A second scripted response on that card is refused.
- `question ask` shows a CP6 card that holds a scripted proposal again, with
  the same ID and card digest, while its finding and review are current. No
  `question reopen` is needed. The person's answer then follows the normal
  CP6 rules.
- `finding dispose` accepts only a human CP6 answer. A scripted choice 2 with
  `--disposition open` still returns `scripted: true` and no approval.
  `scriptedRoutes` lists the finding until a person answers its card,
  including while the card is shown again.
- `scripted` is refused outside test records.
- Confirming a proposal uses `--from-request --response-source human`.

## `question summary`

Each finding adds `by`, `at`, `responseSource` and `status`. A new
`proposals` list holds delegated and scripted responses. They also stay in
their existing gap list. Checkpoint cards are never in `proposals`: a CP6
card that holds a scripted proposal is listed in `pendingGates` instead.

## `question card`

- Cards that request source inclusion or rely on public research add
  `sources` and `sourceText` in the `native` and `json` formats. The native
  `message` contains `sourceText` unchanged. `text` and `markdown` print it
  before the choices.
- `sourceText` has one line per source: ID, title and address. A withheld
  source has its ID and the reason.
- Cards with no public source are unchanged.
- A source-inclusion card with only withheld sources is refused.

## `approve --checkpoint CP1`

An inclusion is refused for a public source that has no title or no safe
public address.

## `destination`

- A test record accepts `--sharepoint-url` when it equals the recorded
  location. Output has `testRecord: true` and `location: "test"`. A real
  record has `location: "shared-library"`.
- With only a local location recorded, a supplied web address is refused and
  the next step says to open the recorded local folder.
- A mismatch returns `expected` and `actual` for the record ID or folder. An
  address that is not a clean folder address is never repeated.
- The command stays read-only and `cloudVerified` stays false.

## Start confirmation

Every operation that takes or releases a lock, starts, imports, discards or
publishes a cycle checks the
[confirmation](../data-model.md#start-confirmation) first. Missing, expired,
refused or mismatched confirmation gives:

- the question: "Is OneDrive up to date, and is nobody else editing this
  project right now?"
- the next step: check the sync status and ask other participants, then answer
  again.

Owner, pending verification and recovery checks keep their current order and
messages. Confirmation never bypasses them.

## `transfer`

| Command | Behavior |
| --- | --- |
| `transfer pack --root RECORD --file ITEMS --out FILE` | Reads the record, checks that the items name its record ID and current cycle, checks each item, adds identity, base, counts and digest and writes one new private file. Never writes to the record, inside it or in a synced folder. Never overwrites. |
| `transfer show --file FILE` | Checks the file and returns the summary: sources with titles and addresses, every finding with its source, answers with respondents, response types and status, proposals, open items, the digest and one confirmation question. |
| `transfer apply --root WORK --file FILE --digest DIGEST --confirmed-by NAME` | Applies the whole set to an open private working copy, or nothing. Refuses a shared record as target. |

`apply` checks everything on a private copy before it replaces any working
file. It restores the original files if a replacement fails. It records CP1
for the listed sources with the confirming person's name. It grants nothing
else. Answers keep the original respondent, time and response type.

If the chat cannot run Python, it writes the items file, including the record
ID and cycle it read. `pack` then runs on the PC. The digest covers the file
from that point only, and `show` says so.

## `mediated`

`check` and `compare` keep their arguments, results and exit codes. A matching
comparison of one or more created files never changes `check` from `unsupported`.
