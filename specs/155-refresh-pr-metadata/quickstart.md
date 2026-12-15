# Verify PR metadata without editing a PR

From the repository root with Python 3 and Git:

```bash
python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest tooling.tests.test_auto_continue tooling.tests.test_agent_rules
python3 tooling/ci/check_action_pins.py
git diff --check origin/main...HEAD
```

The mocked PR lifecycle must show four mobile lines, an active question
round, paused and automatic continuation, and escalation counts. Check that
only matching run links survive a head change, no result is copied and an
unavailable check read is explicit. Compare successive payloads for custom
titles, legacy previews, preserved checklists and suffixes, race skips and
zero repeated writes. Assessments must not gain a closing keyword.

For a local creation preview on this branch:

```bash
GITHUB_REPOSITORY=PerfectThymeTech/agentic-engineering python3 tooling/ci/status_block.py --ledger-dir specs/155-refresh-pr-metadata --new feat
```

Expect `feat(refresh-pr-metadata): ...`, opening `Closes #155`, the mobile
block and final `Refs #155`. Inspect the corresponding `fix` proposal too.
Run `python3 -m unittest discover -s tooling/tests` for the harness suite.
Review only the PR skill's generated copies after Spec Kit sync. No live
write, new PR, queue entry or merge is needed to exercise these cases.
