# Approval data and transitions

## Inputs

| Record | Identity and invariants |
| --- | --- |
| Request | `Request.repository`, `Request.pr`, `Request.issue`, `Request.feature` (path) and `Request.pass` identify one approval round. `Request.R` is the full commit SHA first publishing its sole open approval question. `Request.D` is the full SHA named in the question, R's parent with the same design. |
| Answer | `Answer.ID` is the immutable comment ID on `Answer.pr` matching the request. `Answer.author_id`, `Answer.login`, `Answer.account_type` and `Answer.permission` identify a verified human writer. `Answer.created_at` and `Answer.updated_at` must match. `Answer.command` must explicitly approve `Answer.R` directly or through one verified preceding notice. `Answer.notice_id` and `Answer.notice_time` are required together for notice linkage only. |
| Approval | At the latest transition into `approved`, `Approval.approved_by` matches the verified login, `Approval.approval_request` matches R and `Approval.approval_reply` matches the answer ID. These editable references are not evidence by themselves. Log the reply permalink and D. |
| Artifact | `Artifact.path` is feature-relative; compare regular file `Artifact.mode` and `Artifact.bytes` at D and in the candidate. Require `spec.md`, `plan.md`, `tasks.md`, `data-model.md` and the union of paths recursively under `contracts/`. No contracts on either side is valid. |
| Task | Preserve ordered `Task.phase`, unique `Task.ID`, `Task.instruction` and `Task.continuations`. Only `Task.tick` may change on existing tasks. For appends, `Task.source` identifies one obligation in D; `Task.verification` copies the uniquely linked approved check and outcome [inline](contracts/approval.md#appended-work). |
| Result | `Result.decision` is retained, reopened, review required or not approved. Report `Result.D` if known, `Result.next_action`, `Result.earliest_gate` if a reset applies, and ordered `Result.differences`. Validation is separate. |
| Difference | `Difference.path` identifies the artifact; `Difference.old_location` and `Difference.new_location` give line ranges where present. `Difference.change` describes the edit and `Difference.rule` gives the exact rule or reason. |

## State transitions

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
