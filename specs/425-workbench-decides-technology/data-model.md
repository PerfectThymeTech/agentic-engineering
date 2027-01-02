# Data model: Decisions of the Workbench

All fields are optional. All but the last one belong to
`03-Options/options.json`, the last one to the questions. No new file or register.

| Field | Meaning |
| --- | --- |
| `selection.by` | Existing. A person's name, or `workbench` for a decision of the Workbench |
| `selection.reason` | New. The text that people see: why, the deciding facts, what would change it. Required when `by` is `workbench` |
| `objections[]` | New. One entry per objection: `by`, `text` (the person's words), `at`, `cycle`, `option` (the technology that applies afterwards) and `reason` (why it changed or stayed) |
| `kind` on a decision point | New. `technology` when the Workbench decides, `rule` when a person decides about a rule or a risk, also if an option mentions a product. A stated value wins. Can be missing; the option names then show whether it is technology |
| `ruledOutBy` on an option | New. The questions, evidence or requirements that rule it out |
| `supersededBy` on a question | Existing for approval cards. Now also set on an unanswered question that was handed over; its status stays |

A decision of the Workbench has no `question` and no CP3 approval, so nothing
in the record claims that a person selected it.

**Provisional is not stored.** A decision is provisional while its
recommendation is conditional or a linked fact is open. The pages compute this
each time. So the mark can't become outdated.

**States of a decision point**

| State | Condition |
| --- | --- |
| Provisional | Selected by the Workbench, a fact or condition is open |
| Decided, not accepted | Selected by the Workbench, nothing is open, status `proposed` |
| Effective | A named person accepted the decision record (CP5), status `decided`. Never provisional |
| Replacement proposed | An accepted decision and a new selection in `pendingSelection`, which can be provisional on its own |

Integrity: The selection keeps the digest of the criteria, options and recommendation. If they change before acceptance, the check asks for a new decision. After acceptance only the recommendation can change. Objections and earlier selections are append-only, like the history. The name `workbench` never passes as a person.

Transition: No migration. Selections by people keep their card, approval and checks. An open technology question of an earlier cycle is handed over to a fact question; its text, answers and history stay. A cycle started with another build is refused, as today. An earlier build reports a decision of the Workbench as unapproved, so a project must not go back to an older package after its first such decision.
