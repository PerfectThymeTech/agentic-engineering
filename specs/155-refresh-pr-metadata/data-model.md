# PR metadata inputs and ownership

| Input | Fields and rules |
| --- | --- |
| `Revision.identity` | Repository and server, PR number, base SHA, checked-out head SHA, live head SHA. Never publish a mismatched head or compare against an unknown base as if it were complete. |
| `Gate.snapshot` | Kind, numeric issue, phase, awaiting, rounds/passes, task totals, pause. Show converge separately when implementation finished but convergence has not. Only count tasks the ledger recognizes. |
| `Questions.open` | Read open front matter and question headings, text and recommendations only. Ignore template examples and answered questions. An open round for the current gate takes priority over its completed count. |
| `Review.counts` | Reuse unresolved/escalated counts if available; link the PR conversation for a decision. Missing counts are unknown, not a zero or a review approval. |
| `Changes.scope` | Count owned feature artifacts, recognizable tests and other changes against the base. Do not print raw paths or classify every non-artifact as implementation. |
| `Check.evidence` | Head SHA and an allowed same-host repository run link. Skip malformed or unrelated records and make partial data explicit. No copied success state. |
| `PR.metadata` | Title, body, state and one ordered status pair. A managed reference is a separate, uniquely marked exact issue line. No ownership by legacy title shape. |

Lifecycle: create a proposal for a new feature; on refresh classify as
managed, legacy, assessment or unsafe. Compare the result with live text.
Unchanged or unsafe proposals produce no write. A detected race discards
the proposal; the next normal refresh starts from scratch.
