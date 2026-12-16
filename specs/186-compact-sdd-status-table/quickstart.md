# Verify the compact summary

From the repository root with Python 3 and Git, run:

```bash
python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest
git diff --check origin/main...HEAD
```

Run the targeted tests before and after the formatter change. The new
expectations should fail on the old bullets and pass with the table.
Check that the mocked refresh replaces old bullets once, makes no second
write for identical inputs, updates changed values and keeps author text.
Use the full harness command in [the plan](plan.md) in CI.

## Preview without changing a PR

```bash
export GITHUB_REPOSITORY=PerfectThymeTech/agentic-engineering
dir=specs/186-compact-sdd-status-table
python3 tooling/ci/status_block.py --ledger-dir "$dir" --new feat --offline
python3 tooling/ci/status_block.py --ledger-dir "$dir" --new fix --offline
```

Both JSON bodies must follow the [contract](contracts/status-summary.md).
With `gh` signed in and HEAD equal to the current draft head, inspect the
read-only refresh with `python3 tooling/ci/status_block.py --ledger-dir "$dir" --number 187 --preview`.
Do not use another PR as a write target.

## Render and measure

1. Use the generated bodies and synthetic `StatusBlockTest` examples for
   a long review action with mixed counts, a pending question, paused work
   and escaped punctuation. Render the actual Markdown in GitHub's preview
   without submitting, or use GitHub-rendered synthetic Markdown with
   GitHub's Markdown styles in a local browser. Do not add layout overrides.
2. At 320 and 1280 CSS pixels, inspect the summary with Gate details
   closed. Count two header cells and four body rows with two cells each.
   Compare visible text with the input, including backslash followed by
   pipe, and check that line breaks become spaces. Verify the discussion
   destination, inline command, supporting links and question visibility.
3. Check that the table and its scrolling container each have `scrollWidth`
   no greater than `clientWidth` and that all values are readable without
   clipping. Check long values wrap. Expand Gate details once and compare
   the full ledger and guidance with the input.
4. Save any rendered comparisons only in session files. Record observed
   widths, row counts and outcomes in ledger history, not the task list.
   If rendering is unavailable, report that gap rather than treating source
   assertions as a successful layout check.
