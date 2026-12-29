# Contract: Command line changes

| Command or function | Change |
| --- | --- |
| `short_summary(project: Project) -> str` | New function for this change and #468. The text of FR-002, without the date of today, a path or a word about saving |
| `question summary --upload-to "<folder>"` | New argument. Returns `card` with `question`, `header`, `message`, `options` (Upload, Not now) and `descriptions`. Needs an open cycle, but no technical round. Without the argument as today |
| `question summary` | The Stop or Continue card starts with *Your sources disagree*, if there is a contradiction |
| `question budget`, `question stop` | `statement` says "no further question could be asked now" and how many were skipped |
| `render context-summary` | New page name for the existing command. `render handoff` and `render all` include it |
| `render handoff` | Writes the cycle summary, the question sheet and the context summary completely |
| `render current-status` | One table of what is open. One line below it, if there is a decision but no designed part of the solution |
| `render backlog` | Shows the next meeting, if the question has no date of its own |
| `meeting` | The result has `saveStatus` |
| `review checks` | New wording of all findings. `EV-06` also covers the brief and options (major there). `CV-01` needs a component inside the solution |
| `review outcome` (last review) and `cycle handoff` | A finding ID in own text of the brief, the agenda or the slide outline is a problem |

Compatibility: Existing calls, IDs, types, severities and routes keep their
meaning. A saved project needs no change. A cycle that is still open during the
update runs `render handoff` and a review once more, because the context summary
no longer belongs to the reviewed files.
The first refresh replaces an earlier context summary.
In the next cycle of a saved project, own text in the brief that names a finding
has to be changed once; the check names the line.

Example of the card before the upload, with the registers of the live test:

```text
Should Cowork upload the files of cycle C001?

Your sources disagree: Lindenhof tool library board, 2026-11-03: "A loan lasts 7 days." / Henrik Solberg, treasurer, 2026-12-18: "Loans last 14 days, as we agreed in the summer." (Business owner can settle it; CFL-001)

Still open: Who looks after the solution once it runs? (Technical lead; Q-002); How do members find out that a tool is back? (End-user representative; Q-006)

Required: Petrol-driven tools are only handed out after a safety briefing (DRV-004); Member data is deleted 12 months after the membership ends (DRV-006)

Next: Planning meeting with the lending desk, 2027-01-14.

Target: Documents/tool-library/Architecture-drafts/C001

Good to know: Cowork's own prompt shows only file names. The upload doesn't save anything in the project record yet.
```

Example of the status page:

```text
| What is open | Who can settle it | What it means | Reference |
| --- | --- | --- | --- |
| Two sources disagree: "A loan lasts 7 days." (board, 2026-11-03) / "Loans last 14 days" (treasurer, 2026-12-18) | Business owner | The design can't rely on either statement | CFL-001, Q-007 |
| The requirement 'Member data is deleted 12 months after the membership ends.' has no part of the solution yet | Robin Example | Nothing in the design makes sure that it's met | DRV-006, F-005 |
| How do members find out that a tool is back? | End-user representative | It sets the reminders | Q-006 |

2 questions are open: see the [backlog](../06-Questions-Assumptions-Risks/verification-backlog.md).
```
