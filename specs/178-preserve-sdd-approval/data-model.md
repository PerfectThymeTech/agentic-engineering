# Approval data and transitions

## Inputs

| Record | Identity and invariants |
| --- | --- |
| Request | `Request.repository`, `Request.pr`, `Request.issue`, `Request.feature` (path) and `Request.pass` identify one approval round. `Request.R` is the full commit SHA first publishing its sole open approval question. `Request.D` is the full SHA named in the question, R's parent with the same design. |
| Answer | `Answer.ID` is the immutable comment ID on `Answer.pr` matching the request. `Answer.author_id`, `Answer.login`, `Answer.account_type` and `Answer.permission` identify a verified human writer. `Answer.created_at` and `Answer.updated_at` must match. `Answer.command` must explicitly approve `Answer.R` directly or through one verified preceding notice. `Answer.notice_id` and `Answer.notice_time` are required together for notice linkage only. |
| Approval | `Approval.C` is the first pending-to-approved commit for active R, with an answered question and matching parent request. `Approval.approved_by` matches the verified login, `Approval.approval_request` matches R and `Approval.approval_reply` matches the answer ID. Later logs cannot replace C. These editable references are not evidence by themselves. Log the reply permalink and D. |
| Design history | `History.revisions` is the ordered, complete originating PR history from R through the head for this decision, including C and merge results. `History.first_material` identifies the first proven material revision per affected artifact, absent if none. Preserve every affected gate even after reversions. Incomplete history is never clean. |
| Boundary | `Boundary.kind` is publication or recording. `Boundary.event_id` and `Boundary.push_id` identify one authenticated server event and push. `Boundary.repository_id`, `Boundary.ref` and the request PR bind its origin. `Boundary.before` and `Boundary.head` are full SHAs of the verified ref transition. `Boundary.time` is the server event time, never a Git date. Require a separate record for each boundary of a recorded decision. |
| Coverage | `Coverage.source` identifies the authenticated source; `Coverage.interval` is the complete decision window; `Coverage.guarantee` is independently verifiable evidence that the source exposes every relevant push/ref update throughout that interval. Page exhaustion, elapsed time and Git timestamps do not satisfy the guarantee. Missing or unverified coverage requires fresh, revision-specific human review and `review required`; a human decision alone never proves coverage or permits runtime retention. |
| Authority | `Authority.account_id` and `Authority.login` identify the commenter. `Authority.state` is verified writer, verified non-writer or unknown. Only a verified writer can decide. An unknown relevant role blocks; do not manufacture a permission record. |
| Ledger snapshot | `Ledger.revision` is the immutable candidate SHA, `Ledger.path` the owned ledger, `Ledger.mode` the regular file mode, `Ledger.bytes` the exact original contents. A missing, unsafe, replaced or changed ledger cannot establish approval. |
| Artifact | `Artifact.path` is feature-relative; compare regular file `Artifact.mode` and `Artifact.bytes` at D and in the candidate. Require `spec.md`, `plan.md`, `tasks.md`, `data-model.md` and the union of paths recursively under `contracts/`. No contracts on either side is valid. |
| Task | Preserve ordered `Task.phase`, unique `Task.ID`, `Task.instruction` and `Task.continuations`. Only `Task.tick` may change on existing tasks. For appends, `Task.source` identifies one obligation in D; `Task.verification` copies the uniquely linked approved check and outcome [inline](contracts/approval.md#appended-work). |
| Result | `Result.decision` is retained, reopened, review required or not approved. Report `Result.D` if known, `Result.next_action`, `Result.earliest_gate` if a reset applies, and ordered `Result.differences`. Validation is separate. |
| Difference | `Difference.path` identifies the artifact; `Difference.old_location` and `Difference.new_location` give line ranges where present. `Difference.change` describes the edit and `Difference.rule` gives the exact rule or reason. |

## State transitions

These are **staged verifier** decisions, not states of the installation
workflow. [Delivery stage](contracts/approval.md#delivery-boundary) is a
reviewed change boundary, not a flag, ledger key or inferred capability.
The [authority to build](plan.md#authority-to-build-2026-12-18)
is a separate human decision under trusted SDD, not a new runtime state,
ledger bypass field, or substitute for evidence.

| Condition | Agent action | Independent gate |
| --- | --- | --- |
| No current approval | Keep pending; only the analyze approval step can record a verified answer | Existing draft/merge requirements, never report retention |
| Verified, all changes permitted | Retain attribution, D, references and design gates; continue normal task checks | Report retained; evaluate all other gates |
| Changed specification or new scope | Reopen clarification and every later gate | Block stale approval |
| Changed plan, data model or contract | Reopen tasks, analysis and approval | Block stale approval |
| Changed task content, order or unsupported additions | Reopen analysis and approval; if scope expands reopen from clarification | Block stale approval |
| Missing evidence or uncertain comparison | Stop and request human review; identify missing proof or uncertain change. Never continue on the claimed approval | Block, including on drafts claiming approval |

Use the earliest reset across all known material differences, even alongside
uncertainty. Set affected gates to `pending`, clear active `approved_by`,
`approval_request` and `approval_reply`, and reset implementation and
convergence if started. Preserve history and counters; apply the existing
scope-change rule for convergence gap passes. Never erase a prior decision
or restore it by reverting text. For uncertainty alone, leave historical
evidence intact, set `awaiting=human` with an actionable question and block
work until verification succeeds or analysis obtains a new decision.
CI reports required actions without editing the ledger.
