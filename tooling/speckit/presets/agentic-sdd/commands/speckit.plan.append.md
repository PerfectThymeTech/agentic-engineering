
## Agentic SDD: ledger update

After `plan.md` is written successfully:

1. Run
   `python3 .specify/extensions/agentic/scripts/python/gates.py set --feature-dir <FEATURE_DIR> plan=done`
   (use `python` if `python3` is unavailable).
2. If the ledger already showed `approval=approved` or `analyze=passed`, the
   plan changed after the human reviewed it. Also set
   `tasks=pending analyze=pending approval=pending` (the tasks must be
   regenerated and the analyze loop and approval repeated). If `implement` is
   not `pending`, also set `implement=pending converge=pending`, so the
   changed plan is implemented and converged again.
3. Run `gates.py log --feature-dir <FEATURE_DIR> "plan created or updated"`.
