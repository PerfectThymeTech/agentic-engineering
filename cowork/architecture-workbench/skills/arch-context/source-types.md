# Source types

Each source in `01-Evidence/sources.json` has a type (design §11.1). The type
sets what you look for and the default confidence of what you extract.
`governance.allowedSourceTypes` in the manifest says which types this project
may use.

| Type | Examples | Extraction focus | Default confidence |
| --- | --- | --- | --- |
| `sharepoint` | RFPs, existing architecture docs, decks | Requirements, constraints, current state | medium |
| `teams` | Channel threads, chats | Decisions, concerns, preferences | low–medium |
| `outlook` | Customer threads | Commitments, constraints, dates | medium |
| `meeting` | Invites, agendas, notes, `meeting-outcome.md` | Topics, attendees, intent | low |
| `transcript` | Meeting transcripts | Statements by speaker, decisions, open questions | medium–high (by speaker) |
| `recording` | Recorded calls (through the transcript or recap) | Same as transcript | medium |
| `workspace` | Prior Cowork outputs | Prior reasoning | as recorded |
| `web-public` | Microsoft Learn, product docs, reference architectures | Capabilities, limits, patterns | medium (date-sensitive) |
| `external-mcp` | GitHub, Azure DevOps, customer systems through MCP | Existing designs, backlog, code | medium |
| `user` | Free-text statements in Cowork | Facts as stated | per user |

## Notes per type

- **Transcripts:** the speaker matters. A statement by the accountable
  customer stakeholder (see `raci.md` and the manifest's
  `customerStakeholders`) can be `confirmed`; the same statement by someone
  else is `medium`. Record questions asked in the meeting as
  `statementType: question`: they're useful candidates for clarification.
- **Meeting invites and agendas** tell you intent, not facts. Keep them
  `low`.
- **Meeting outcome** (`09-Meeting-Packs/<date>-<slug>/meeting-outcome.md`):
  answers given in the meeting. Each answer the accountable stakeholder gave
  is `confirmed` evidence for the question it answers. Tell the orchestrator
  which questions it answers so `arch-clarify` can record them.
- **Web pages:** record the page title, URL, and the date you read it.
  Product capabilities change; mark them `possibly-stale` after 90 days.
- **User statements** come through `arch-clarify` (choice 6, classified as
  new information). The helper registers one `user` source per person.
