# Blockers and approvals: controlled verification of the locked stages

**Feature**: [spec.md](spec.md) (FR-017) · **Procedure**: [contracts/procedure.md](contracts/procedure.md)

This file lists the separate future approvals and the open blockers in
front of any verification run. It runs nothing and authorizes nothing.
No stage is verified, and the procedure stays unverified until a run
that this file doesn't authorize produces an approved report.

Every run refuses at V1 (`overlap coverage uncertain`, FR-004, Q24) until
the independent review accepts an overlap method (B9c), so no run can
take place while that blocker is open.

## Approvals

Each approval is independent. Granting one implies no other approval, and
none of them is granted by this file. Approving this feature's
documentation tasks (P258g Q25) is none of them.

| ID | Approval | Owner | Precondition | State | Implies |
| --- | --- | --- | --- | --- | --- |
| A1 | Design approval of this procedure | Repository maintainer | Its own decision after the documentation tasks; not the approval to implement them | open | implies no other approval |
| A2 | Review-report approval (`review/report.md`, FR-014) | Repository maintainer | A submitted, revision-bound independent review report (T004, T005) | open | implies no other approval |
| A3 | Verification-round feature: its own issue, gates and merge | Repository maintainer (issue and merge); its implementing agent under SDD | A2; its own human gates | open | implies no other approval |
| A4 | #257 merge, its implementation and its digest file | #257's maintainer and feature (`specs/254-review-history-diagnostic`) | #257's own gates | open | implies no other approval |
| A5 | Each Level 1 run | Authorizing maintainer, under #257's run authorization | A4; one authorization per run | open | implies no other approval |
| A6 | Written authorization for exactly one Level 2 run | Authorizing maintainer | A2, A3, A4, every blocker below cleared, and all planned Level 1 runs completed or recorded as not happening (FR-004, Q3) | open | implies no other approval |
| A7 | Approval of that run's report | Repository maintainer | A `complete` post-run check with no unexpected effect (FR-012a) | open | implies no other approval |
| A8 | Any decision to resume #185 | Repository maintainer | Its own decision; no other approval or report grants it | open | implies no other approval |

## Blockers

| ID | Blocker | Owner | Cleared by |
| --- | --- | --- | --- |
| B1 | #257 not approved or merged | #257's maintainer | #257's approval and merge; T003 confirms the merge and compares its reused parts with `1bd0d58` |
| B2 | Verification-round feature not opened | Repository maintainer | Opening its SDD issue after A2 (A3) |
| B3 | Independent review pending after #257 (Q9) | Repository maintainer, who starts the reviewers | T002 packet, then T004 and T005 after B1 |
| B4 | Publication-reader verdict (R4, FR-002) | Independent reviewers | An explicit R4 verdict in the review report (T004); if rejected, publication stays unverified (infeasible under current constraints) |
| B5 | Level 1 ordering (Q3) | Authorizing maintainer | All planned Level 1 runs completed or recorded as not happening, before A6 (FR-004) |
| B6 | Execution of the offline fixture catalog (Q15) | Verification-round feature | Executing all fixtures of [contracts/fixtures.md](contracts/fixtures.md) offline in that feature |
| B7 | Rate-limit pre-funding feasibility (Q16), including the unmeasured 250 step-request estimate and the gates runs' own use G | Verification-round feature | Measuring both and showing the pre-funding rule of [Cap accounting](spec.md#cap-accounting-q6) can be applied; until then the run refuses (`rate limit reserve`) |
| B8 | Availability of the authorized `run_number` (Q11) while other triage runs start | Verification-round feature | Showing the authorized `run_number` can be bound before another start takes it; otherwise the run refuses |
| B9a | Gates-run attribution feasibility (FR-009a, Q19): deciding attribution within the caps and deadlines, and how often other bot-writing runs are active before or during the window | Verification-round feature | A method the independent review (R5) accepts; if infeasible, every gates-run write stops the run, and FR-009a is never relaxed |
| B9b | Whether an FR-009 or related gates run on #185 would request reviews or post a notice (Q19) | Verification-round feature | Showing it doesn't; either effect stops the run or blocks the report |
| B9c | Whether any method shows that V1's separate status lists missed no run (Q22, Q24) | Verification-round feature | A method the independent review (R5) accepts; until then every run refuses at V1 with `overlap coverage uncertain` |
| B9d | Whether the post-run check's five single-page reads suffice (Q20) | Verification-round feature | Showing they cover every effect after V4 and on the linked issue; otherwise the check is `incomplete` and A7 is blocked |

After the independent review, its report's blocker list is authoritative.
Blocker status changes go to ledger history (`gates.py log`) or the pull
request, not to this file (Q13).
