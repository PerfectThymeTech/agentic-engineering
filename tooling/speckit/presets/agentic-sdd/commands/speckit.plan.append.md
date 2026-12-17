
## Agentic SDD: ledger update

After writing the plan or its outputs (including `data-model.md` and
contracts), if `approval=approved` run
`python3 tooling/ci/approval.py --feature-dir <FEATURE_DIR> --pr <PR> --apply`.
Return with gates unchanged on `retained`; otherwise stop and follow the
reported reset or human review. Do not reset by filename.

Only for a previously unapproved design, after `plan.md` is written successfully:

1. Run
   `python3 .specify/extensions/agentic/scripts/python/gates.py set --feature-dir <FEATURE_DIR> plan=done`
   (use `python` if `python3` is unavailable).
2. If the plan changed, set `tasks=pending analyze=pending approval=pending
   approved_by=` even if analysis is still in progress. If `implement` is not
   `pending`, also set `implement=pending converge=pending`, so the changed
   plan is implemented and converged again. If `questions.md` has open
   analyze questions, mark them `status: superseded` and record that the plan
   changed; do not treat them as answered. Set `awaiting=agent` when those
   questions are superseded. Regenerate tasks and repeat analysis and approval.
3. Run `gates.py log --feature-dir <FEATURE_DIR> "plan created or updated"`.
