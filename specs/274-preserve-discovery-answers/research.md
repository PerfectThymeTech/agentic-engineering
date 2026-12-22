# Research: discovery answers and safe saves

Findings come from the code at `eb92edf5`, the settled decisions in
[#233](../233-cowork-research-shared-saves/plan.md) and the maintainer's
clarify answers. This work used no live session. The separate pilot supplied
these [observations](#pilot-observation-created-files).

## Reported gaps checked against the code

| Report | Verdict | Evidence in `tools/workbench.py` |
| --- | --- | --- |
| The brief has no answers | Confirmed | `_handoff_documents` adds research and open questions, never answered ones. |
| A valid test URL is rejected | Confirmed | `cmd_destination` sets the folder to `None` for test records, then compares it with the supplied URL. |
| Every answer is `user-stated` | Confirmed | `apply_answer` sets it for choices 2 to 4 and 6, and refuses a response source outside CP6. |
| A cycle can start without a sync check | Partly | Real records already need one-hour evidence with `syncCurrent` before the lock. Nothing asks about other writers, and test records skip the check entirely. |
| The source card lacks title and URL | Confirmed | `_attributed` prefers the publisher, and the CP1 card lists no sources. |
| Read-only work cannot be moved | Confirmed | `cycle import` takes a complete draft folder. Nothing carries only sources and answers with attribution. |

## Decisions

### Store delegated and scripted responses as proposals

- **Decision**: Keep the event, leave the question `unknown-verify`.
- **Rationale**: Budget, prerequisites, open information and maturity all use
  `answered()`. An unanswered status is safe in every one of them.
- **Alternatives**: A new question status needs changes in every reader. A
  lower confidence on an accepted answer would still unblock decisions.

### Keep a scripted CP6 response open for a person

- **Decision**: Store a scripted CP6 response as a proposal on the same card.
  The card becomes `unknown-verify`, and `question ask` shows the same card
  again for a person's answer without `question reopen`.
- **Rationale**: Review finding E5020900844 showed that a scripted CP6
  response set the card to `answered`. `apply_answer` then refuses a later
  person's answer, and the card reads like a completed checkpoint. This broke
  FR-004 and the first plan's CP6 exception. The maintainer chose the same
  card, with no reopen, on 2026-12-22.
  `_pending_gates` already counts `unknown-verify` cards, and adding the next
  CP6 card for a finding already supersedes a skipped one.
- **Alternatives**: Keep the card `asked`. That blocks every other card
  (`another card is pending`), and a new review after the routed fix leaves a
  pending card that `mark_asked` won't show and `add_item_with_rules` won't
  replace. Requiring `question reopen` adds a second card, which the
  maintainer ruled out. The withheld fix in `da0451d` needed it.
- **Confirmed**: In analyze round 3 on 2026-12-22 the maintainer chose the
  card shown again with the same ID and digest (Q1: A). The maintainer also
  kept the proposal out of the brief, on the card, among pending gates and in
  `scriptedRoutes` (Q2: A). Because `_check_cp6` skips `asked` cards today,
  T021 keeps a route listed while its card is shown again.

### Require the response type on the command line

- **Decision**: Refuse a content answer without `--response-source`.
- **Rationale**: A default of `human` would repeat today's problem quietly.
- **Alternatives**: Record `unknown` for new answers. This fails FR-003.
  Internal Python calls keep an explicit named-person default, because they
  are the helper's own interface and not a conversation.

### Extend the existing evidence file

- **Decision**: Add `singleWriter` to `--mapping-evidence`.
- **Rationale**: The hour limit, person, record, location and cycle binding
  exist, and every lock and cycle change already calls the check.
- **Alternatives**: A second confirmation file or a stored flag in the record
  would mean two answers to one question. A flag in the shared record would
  also be a write before the check. A technical exclusivity test is not
  possible: sync clients give no cross-device lock.

### Put source details in the message and in a separate text field

- **Decision**: The same generated text appears in both.
- **Rationale**: The pilot showed that a card may not display everything. The
  assistant can post the field before the card without rewriting it.
- **Alternatives**: Put addresses in the choices. Choices have fixed meaning
  and length limits, and one choice may cover several sources.

### Move one JSON transfer set

- **Decision**: One file with a digest, applied to a private working copy.
- **Rationale**: Reuses the normal start, source, evidence and answer rules,
  then the normal review and save.
- **Alternatives**: Reuse `cycle import`. It needs a complete drafted record
  and a build-compatible helper in the chat, and gives no per-item
  attribution. Writing into the shared record is excluded by the spec. An
  archive with attachments adds unpacking risks and is not needed for public
  sources and answers.

### Limit transferred sources to public pages

- **Decision**: Refuse customer and private sources in a transfer set.
- **Rationale**: Their permission checks need the person's access at the
  destination. A person's own statements still transfer as answers.
- **Alternatives**: Transfer private references. That would carry locations
  outside their protected context.

### Judge folder and connector access separately

- **Decision**: List them as separate save choices. Offer the connector only
  for the already allowed, separately authorized synthetic sample.
- **Rationale**: The pilot session had an empty task folder, yet its connector
  created a file. The helper still could not see that folder, so it could
  not validate or publish a cycle there.
- **Alternatives**: Treat an empty folder as "no access". This is false.
  Offer the connector for a cycle. Its missing guarantees are below.

### Keep the version

- **Decision**: Stay on the unreleased 2.0.0 candidate.
- **Rationale**: The build ID already separates builds and pins open cycles.
- **Alternatives**: 2.1.0 changes 13 roles without a release to compare with.

## Pilot observation: created files

Reported by the separate live pilot, with identifiers left out:

- The cloud-folder picker gave a reference but no mounted task folder.
- After the person confirmed the destination, the OneDrive connector created
  one new 43-byte synthetic note, set to fail on a name conflict, with one
  native approval.
- A fresh connector download and the synced copy on the PC both matched the
  source exactly.
- The approval card did not name the location. Its details matched the
  intended parent folder.
- The upload and the item lookup returned no version tag. The download did.

A later scratch test added:

- Two content files and then a manifest were uploaded one at a time. The first
  download of each and a separate read of the synced PC copy matched exactly.
- Creating a file under an existing name, set to fail on a conflict, was
  refused. The original was intact and no renamed copy appeared.
- Every attempt needed its own native approval.
- A second download in the same conversation reused the earlier copy, so it
  is not fresh proof on its own.
- An item query showed the current version tag and a quickXorHash, not a
  SHA-256.

This shows separate creates and one refused duplicate. It does not prove
conditional or atomic replacement, an exclusive lock, one save of several
files, recovery, or a check from a fresh session. A version tag seen in a
query is not bound to downloaded bytes. `cloudVerified` stays false.

## Limits that only a live session can settle

- Whether Cowork shows the full card message, or needs the separate text.
- Whether a two-option question renders with only Yes and No.
- Which file tools and writable folders a given session offers.
- Whether the assistant posts the source text immediately before the card.
- Conditional or atomic replacement, an exclusive lock, competing edits, one
  save of several files and fresh-session checks through the connector.
