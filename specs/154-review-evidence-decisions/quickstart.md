# Validate review evidence and decisions

From the repository root with Python 3, GitHub CLI and gh-aw v1.4.8:

```text
python -m unittest discover -s tooling/tests -p test_triage_decisions.py
python -m unittest discover -s tooling/tests -p test_gates.py
python tooling/ci/check_action_pins.py
gh aw compile sdd-review-triage --validate --no-check-update
git diff --check
```

Use mocked GitHub inputs; do not dispatch live agent runs.

1. Replay the [incident](research.md#check-identity). Inspect the actual
   summary for three linked named outcomes, separate local evidence and
   no carry-forward to the new push. Repeat with missing/pending jobs.
2. Feed three escalations across two pages and refresh twice. Expect one
   narrow comment, stable IDs, instructions first. Select two with the
   current code. Inspect the snapshot and both thread associations, leaving
   the third unanswered. Try a stale head, changed unselected entry, edited
   response, copied bot text, revoked role and replay; expect no authorization.
3. Block a decided fix three times. Expect one original-branch handoff and
   an outstanding gate. After a new inline decision require matching proof.
   Verify existing inline, round-limit, lock and resolved cases still pass.
4. Recompile and check that the generated lock is stable. No new job,
   permissions, allowed tools or network domains should appear.
