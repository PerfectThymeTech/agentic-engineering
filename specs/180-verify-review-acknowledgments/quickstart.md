# Validate the offline report

After implementing Delivery 1, use Python 3 and Git from the repository
root. These commands describe the planned command and synthetic fixtures;
no GitHub session, model access or workflow setup is needed.

```sh
python3 -m unittest -v tooling.tests.test_triage_report
python3 -B tooling/ci/triage_report.py < tooling/tests/fixtures/triage_report/six.json
python3 -B tooling/ci/triage_report.py < tooling/tests/fixtures/triage_report/interrupted.json
```

Compare with the [offline contract](contracts/publication.md):

1. `six.json`: six `proven_fix` items with instruction and proof links,
   not six newly posted replies. Repeat with inline decisions in tests.
   Remove one verdict: five proven, one outstanding. Change unselected
   context: none proven. An unclear claim needs `unclear_claim`.
2. `interrupted.json`: one confirmed reply and an absent resolution.
   In tests lose readback: uncertainty blocks. Change the revision:
   historical evidence remains visible but earns no current credit.
3. Add two body-only findings in tests: two `awaiting_integration` items,
   unchanged thread results. Check hostile text and malformed input do not
   leak history. Repeating the same input produces identical output and
   no request, mutation or model invocation.
4. In tests remove `minimized` or `last_edited_at` from a grouped
   command, the index or a reply's cited response: `complete` false, a
   timeline `history_gap` row and no grouped credit. The `six.json` cases
   have no effects; in `interrupted.json` effects are `uncertain`, missing
   `history`. A recorded edit on the grouped command earns no credit and
   no `confirmed` effect. An unclear or conflicting claim keeps
   `unclear_claim`, and an unproven response loses only its instruction
   link. Both fixtures record these fields, so steps 1 and 2 are unchanged.

Check compatibility using the unchanged harness and the PR diff:

```sh
python3 -m unittest tooling.tests.test_triage_decisions tooling.tests.test_gates.TriageWorkflowTest tooling.tests.test_gates.TriageSweepTest tooling.tests.test_pr_state.StatusBlockTest
python3 -m unittest discover -s tooling/tests -v
git diff --name-status origin/main...HEAD
git diff --check
```

Expect green tests and only this feature's artifacts, the new offline
module, its tests and fixtures. No changes to existing tests, workflow
files, permissions, live readers or push guards. Record results in ledger
history or the PR, not in the task list.
