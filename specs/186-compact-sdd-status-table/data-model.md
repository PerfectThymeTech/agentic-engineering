# Data model: Derived summary

The summary is a view of one SDD snapshot, not a new persisted object.
Field names are unique, ordered and fixed. Each has one display value.

| Field | Existing inputs and meaning |
| --- | --- |
| Stage | Effective phase and applicable round or pass, including the open question round when it matches the phase. |
| Tasks | Completed/total tasks, or `No tasks listed` when the total is zero. |
| Next | Existing action for questions, approval, a human decision, review, automatic continuation, a pause or ongoing work. |
| Changes | Existing scope for changed paths: unavailable, empty, feature-only or counts of artifacts, tests and other paths. |

Values may wrap visually but cannot create additional rows or columns.
Questions, revision evidence, artifact links and the ledger stay outside
these values. Review actions may contain a link; paused work may contain
an inline command.

**Lifecycle:** A new proposal gets one table. An eligible refresh replaces
the owned region, whether the old summary used bullets or a table. With
identical inputs a second refresh requires no write. An ambiguous region,
conflicting issue or concurrent edit remains ineligible. No gate transitions
are driven by displaying this view.
