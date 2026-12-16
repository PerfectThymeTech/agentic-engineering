# Data model: Expanded SDD gate details

No persistent data changes. The renderer composes the following existing
parts of one managed SDD status block.

| Part | Source and invariant |
| --- | --- |
| Compact summary | Existing feature snapshot, task progress, action and path counts. Four rows, unchanged escaping and links. |
| Gate details | One initially open disclosure. Preserve the supplied ledger text including feature context, gate sequence, icons, notes, optional Review triage and continuation guidance. |
| Supporting information | Revision and checks or fallback, available artifact links, open questions with reply guidance, and any legacy advisory. None depends on toggle state. |
| Author content | Remains outside the managed block. Existing marked reference handling and refresh guards still apply. |

**Transitions**: Opening a newly rendered description shows both tables.
Collapsing or reopening Gate details changes only its visibility. An eligible
refresh derives both views from current inputs. Identical inputs after the
first replacement cause no second write. Assessment output has no new
disclosure or compact summary.
