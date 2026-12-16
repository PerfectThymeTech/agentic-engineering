# Research: One summary across creation and refresh

## Where the table belongs

**Decision:** Change the final formatting in `feature_summary` only.
`build_block` calls `render` for `--new feat`, `--new fix` and `--number`.
Only an SDD snapshot enters the summary path. `render` already separates
the summary from evidence and Gate details with blank lines. See
[status_block.py](../../tooling/ci/status_block.py) and the
[workflow refresh step](../../.github/workflows/sdd-gates.yml#L259-L279).

**Why not a one-off edit or a second renderer?** The next automatic refresh
regenerates the marked region. A second path would require keeping two
formats synchronized. The workflow already loads PR-specific harness
changes when `tooling/ci` changes. No trigger or workflow edit is needed.

## Cell boundaries

**Decision:** Format each value once. Normalize embedded line breaks to
spaces. Protect literal backslashes before protecting pipes so that a
backslash immediately before a pipe cannot expose a separator. Verify
rendered text as well as row shape. Preserve the intentional discussion
link and inline continuation command. The fields are computed from stage,
counts and fixed messages, not question bodies or raw filenames.

**Why not escape all Markdown or split lines on every pipe?** Blanket
escaping would display link syntax as text; naive splitting mistakes
escaped pipes for columns. Test exact expected rows with adversarial
values, then inspect cells in rendered output. See the
[GFM table examples](https://github.github.com/gfm/#tables-extension-).

## Verification

**Decision:** Extend [StatusBlockTest](../../tooling/tests/test_pr_state.py#L610)
using its existing temporary ledgers, mocked GitHub calls and captured
writes. Test real layout separately with rendered synthetic examples at
phone and desktop widths. Keep visual evidence in session files.

**Why not snapshots alone?** Source text cannot detect a horizontally
scrolling table inside a fitting page. A live write is unnecessary for
these checks and would risk overwriting unrelated PR content.
