# Data model

Changes add optional fields. Existing records are read without rewriting.

## Response type

Entity `AnswerEvent`.

| Field | Where | Rule |
| --- | --- | --- |
| `responseSource` | `answerEvents[]` in the question register | `human`, `delegated` or `scripted`. Required for new content answers. Missing on older events, which are shown as "response source unknown" and still count as recorded. |
| `respondedAt`, `transfer` | same event | Only on transferred answers: the original time and the transfer ID. |

- `scripted` is accepted only in test records.
- `delegated` names the person who delegated the choice.
- CP6 approvals in `cycle.schema.json` stay `human` only.
- A scripted CP6 event is a proposal on the card. It never fills `answer` and
  never backs an approval.

**Proposal** (derived, not stored): the last answer event of an unanswered
question, when that event is `delegated` or `scripted` and carries content.

| From | Response | To |
| --- | --- | --- |
| open, asked or explained | `human` content | answered, or the current free-text outcome |
| open, asked or explained | `delegated` or `scripted` content | `unknown-verify` with a proposal |
| `unknown-verify` with a proposal | `human` content | answered; the event history remains |
| CP6 `asked` (test record) | `scripted` | `unknown-verify` with a proposal; the finding is unchanged |
| CP6 `unknown-verify` with a proposal | `question ask` | `asked`, same card ID and digest |
| CP6 `asked` with a proposal | `human` response | the normal CP6 outcome; the scripted event remains |
| CP6 with a proposal | `scripted` | refused |
| any open state | Skip | unchanged behavior |

## Answer entry in the brief

Derived from answered, non-checkpoint questions that are not obsolete:
question, current answer text, respondent, date, source (asked, volunteered
or transferred, plus response type), status (complete or partial) and ID.
Grouped by topic in taxonomy order, then by ID. Text is flattened to one line
and cannot form markup, links or a generated-block marker.

## Source reference

Entity `SourceReference`.

`sourceId`, `title`, `url` and `publisher` for each public source behind a
card. A withheld entry has `sourceId` and `reason`, never the unsafe address.
Private sources appear without a link under the existing attribution rules.

The helper does not open pages. A card shows the recorded address and, for
research, the date it was consulted. If a page has moved, the existing freshness
mark on its evidence applies.

## Start confirmation

Entity `StartConfirmation`.

The existing private `--mapping-evidence` file, valid for one hour.

| Field | Real record | Test record in a synced folder |
| --- | --- | --- |
| `operator`, `observedAt`, `validUntil`, `localRoot`, `recordId`, `currentCycle` | required | required |
| `syncCurrent: true` | required | required |
| `singleWriter: true` | required for writes | required for writes |
| `method`, `access`, `sharepointRoot`, R5 and R6 | required | not used |

It stays outside the record and synced storage. Reads need no `singleWriter`.
It names the current cycle, so a completed save ends it and the participant is
asked again before the next cycle.
A test record elsewhere needs no file.

## Transfer set

Entity `TransferSet`.

`transfer.schema.json`, one private file outside the record.

| Field | Rule |
| --- | --- |
| `format`, `id`, `createdAt`, `buildId` | Known format; the ID is random. `buildId` is information only. |
| `recordId`, `project`, `customer`, `initiative` | Must match the working copy. |
| `baseCycle`, `baseDigest`, `baseFilesDigest` | Must match the working copy's own base. |
| `sources[]` | Local key, type `web-public`, title, clean address, publisher and dates. |
| `evidence[]` | Local key, source key and the existing research fields. |
| `questions[]` | Local key and full text for a question the record does not hold. |
| `answers[]` | Question ID or key, choice, text, classification, respondent, time and response type. |
| `open[]` | Questions left unanswered, for the summary. |
| `counts`, `digest` | Counts per list, and a digest of everything else. |

Refuse the whole set when any reference is missing, a key or question
repeats, a count or digest differs, the target question is already answered,
the base differs, the ID or digest was applied before or an item breaks an
existing rule.

**Trace** (`TransferSet.transfers`): the open cycle records `transfers[]` with the ID, digest,
confirming person, time and created IDs. Created sources, evidence, questions
and answer events carry the transfer ID. This lets recovery detect an
interrupted transfer even when it only added an unanswered question.

## Save choice

Entity `SaveChoice`. Guidance only; nothing is stored.

| `access` | Can | Cannot | Next step |
| --- | --- | --- | --- |
| Attached writable task folder | Hold private output; hold a record only if the helper can read and write it there | Prove rights, sync or a cloud copy | Check the exact folder, then use the existing mode rules |
| Link or cloud reference without a folder | Identify a destination | Give the helper files to read or write | Synced desktop handoff |
| Read-only copy | Support reading, research and answers | Start or save a cycle | Transfer set, then the synced desktop handoff |
| The assistant's own file tools | Create new files one at a time, each with its own platform approval, and refuse an existing name, when seen in this session | Replace safely, protect from other writers, save a cycle or verify it | Separately authorized synthetic sample only; otherwise the synced desktop handoff |

Each row is judged on its own evidence in the current session. A missing
folder says nothing about the connector, and a connector says nothing about
the folder. Uploading several files, even with the manifest last, is not a
save. Only the first download in a conversation, or a separate read of the
synced copy, counts as a fresh comparison.
