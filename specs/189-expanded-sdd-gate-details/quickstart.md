# Verify expanded Gate details

Use Git, Python 3 and a browser from a checkout of this feature. Run from
the repository root after approval. Do not edit a live PR for these checks.

## Regression and refresh

```bash
python3 -m unittest tooling.tests.test_pr_state.StatusBlockTest
git diff --check origin/main...HEAD
```

Run the focused suite before and after the renderer change. Confirm the new
checks fail on the old order and closed disclosure, then pass. Exercise the
mocked `--number` path with a previously collapsed block, surrounding author
text and a checklist. Verify one replacement matching preview, no second
write for identical inputs, and an updated summary and ledger after a gate
transition. Check unchanged assessment output and refused unsafe refreshes.

## Generate without publishing

```bash
export GITHUB_REPOSITORY=PerfectThymeTech/agentic-engineering
dir=specs/189-expanded-sdd-gate-details
python3 tooling/ci/status_block.py --ledger-dir "$dir" --new feat --offline
python3 tooling/ci/status_block.py --ledger-dir "$dir" --new fix --offline
```

Inspect both JSON bodies against the [contract](contracts/gate-details.md).
Include synthetic refreshed examples with active questions, long notes,
nonzero counts, optional review rounds, continuation and check links.

## Render and interact

1. Render the generated Markdown in a GitHub preview without submitting,
   or use GitHub-rendered synthetic examples in a browser with GitHub
   Markdown styles and no layout overrides.
2. At 320 and 1280 CSS pixels, load each view fresh. Before clicking, verify
   the compact table has two columns and four rows, followed immediately
   by open Gate details with three columns and seven core rows. Compare
   labels, icons, counts, optional rows and notes against the input.
3. Verify the page and summary have no horizontal overflow, inspect each
   table for clipped or missing content, and check link destinations and
   readable wrapping. Collapse and reopen the ledger: only its contents
   should hide and return. Evidence, links and actual questions stay visible.
4. Record widths, row counts, toggle and refresh observations in ledger
   history or research, not in tasks. Keep screenshots outside the repo.
   Report unavailable rendering as a gap, not a pass.
