# Repair state and evidence

The existing SDD ledger is the durable progress record. An optional `repair`
field defaults to `none` for legacy SDD ledgers. Assessments are unchanged.
The value is never an authorization. Preserve earlier history rather than
rewriting a failed pass or storing raw logs.

| Record | Identity and facts | Validation |
| --- | --- | --- |
| Obligation | Repository and PR, issue, approved revision, comparison ordinal, stable defect IDs and unmet outcomes, supporting run/job/attempt and tested target, expected checks, permitted edits, task matches, remaining blockers | Distinct IDs, complete evidence and reproducible failures. A repeated observation of the same obligation does not create a new pass. |
| Question | Original PR comment ID, creation time, exact published head, base and tested revision, obligation and evidence references, explicit authorization and refusal syntax, conflicting replies it replaces (if any) | Posted after the ledger stop, linked to the current checks. Recheck the original, not a quote or status copy. Replace stale questions explicitly; never recycle IDs. A replacement lists every conflicting reply. |
| Approval receipt | PR comment ID, author, time, presentation or `approve` form, approval question and design revision | Unedited, write-access author, `@copilot approve` or `@copilot <presentation-id> Qn: A` posted after the approved revision's prompt reached the PR and before the approval commit (Q17); otherwise stop. |
| Decision | Original reply ID and link, actor ID and login, time, question ID, exact selected IDs or refusal, replacement question where applicable | Human authority verified at use. Only a new answer to the replacement question resolves a conflict. Record immutable references, not reusable permission. |
| Writer and result | PR-bound implementing identity, native run and attempt, publication route and its changed-head rejection evidence, starting head, task, permitted delta, before/after evidence, publication outcome and resulting revision | Identity (run and attempt) and changed-head rejection proven before the first edit, otherwise stop. Compare with independently observed ownership, actual diff and remote history. Store the resulting head in subsequent evidence, never inside its own commit. |
| Publication record | PR comment ID by the writer, question, selected defects, run, attempt, starting head, change digest (SHA-256 over sorted path and blob ID or deletion, Q18) | Posted immediately before the single send (Q13); its existence marks the grant used for every later session and workspace. Reconcile against the remote commit and delta, never retry. |
| Completion proof | Canonical full-pass ledger record: ordinal, type `full`, `next=eligible`, approval, head, base, tree, hosted check runs and attempts | Parsed by one shared validator used by the merge check, SDD gates and readiness. Counts only after the latest entry into `verification-due`, before the return to `none`, and while only the feature ledger differs from `tree`. |

## Contract fields

`Ledger.repair` takes only the states below. The obligation row defines
`Obligation.identity`, `Obligation.failures` and `Obligation.scope`.
The question row defines `Question.id` and `Question.target`; the decision
row defines `Decision.source` and `Decision.selection`. The writer and result
row defines `Writer.identity`, `Writer.capability`, `Result.delta` and
`Result.publication`; the publication record row defines `Publication.record`
and the completion proof row `Completion.proof`. These are logical fields,
not a second persistence format.

## Transitions

| From | Event | Result |
| --- | --- | --- |
| `none` or `verification-due` | Confirmed in-scope CI failure at a convergence stop | `repair-required`; invalidate any completion claim, leave convergence in progress and retain human blockers. |
| `repair-required` | No answer, refusal, missing authority, conflicting replies, unproven capability or interruption | Remain blocked, with the precise reason. A refusal does not reopen itself. |
| `repair-required` | Valid current reply, exclusive writer and proven changed-head rejection | Permit only named work for this evaluation. Do not change the remote head to record a grant. |
| `repair-required` | Verified correction published | Record consumption with the task. If any defect remains without consumption or disproval evidence, stay `repair-required` and re-evaluate on the new head; otherwise enter `verification-due`. |
| `repair-required` | A later hosted attempt passes on the same inputs (defect disproved) | Retire that defect and its stale question with the superseding evidence, without a grant; keep other defects outstanding; enter `verification-due` only when none remain. |
| `verification-due` | Session resumes with no applicable hold | Run the ordinary full final pass; request and consume no grant. |
| `verification-due` | Fresh full comparison satisfies ordinary convergence criteria | Record the canonical completion proof, then return to `none` via normal convergence. No readiness or merge decision follows from this transition alone. |

Both non-default states exclude `converge=converged`. While an obligation
is open, `awaiting=human` must not be cleared to route a repair, and a
repair commit changes only `repair` (one allowed transition) and appended
history. Entering `verification-due` requires consumption or disproval
evidence for every outstanding defect. After a verified correction recompute
who must act from **all** outstanding stops;
return to normal agent verification only when no human stop remains.
Repair transition, consumption, disproval, stop and completion-proof records
count only inside the ledger's `## History` section; the same text elsewhere
(for example under `## Accepted risks`) is ignored. Unknown state,
inconsistent evidence or lost history stops advancement.
Scope drift invalidates the decision and returns to the earliest affected
design gate, preserving the obligations and all counts for reassessment.
