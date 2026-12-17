# Approval data and transitions

## Inputs

| Record | Identity and invariants |
| --- | --- |
| Request | Repository, PR, issue, feature path, analyze pass, question commit **R**, full design commit **D**. R is the first publication of the single open approval question for that pass. D is its parent and names exactly the design in R. |
| Answer | Immutable GitHub issue-comment ID, PR, author ID and login, account type, authorization evidence, creation and update times, exact command and link to R. A notice, if used for linkage, has its own ID and publication time. |
| Approval | Latest transition into `approved` on the originating PR, with `approved_by`, request commit and answer ID. Use `gates.py set` for the `approval_request` and `approval_reply` references and `log` the permalink and D. Never treat these editable fields as proof. |
| Artifact | Relative path, regular file mode and bytes at D and in the candidate. Required: `spec.md`, `plan.md`, `tasks.md`, `data-model.md`. Include the union of all paths recursively under `contracts/`. No contracts on either side is valid. |
| Task | Ordered phase, unique task ID, completion state, instruction and continuation lines. An appended instruction refers to a unique obligation in D, not another addition. |
| Result | Decision, D if known, next action, earliest affected gate, and ordered differences (path, old/new location, change and rule). Validation is not a field of the approval decision. |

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
