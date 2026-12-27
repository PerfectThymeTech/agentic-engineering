# Research: Expanded SDD gate details

## Keep the existing disclosure, open by default

**Decision**: Use `<details open>` and the existing `Gate details` summary.
Leave blank lines around the Markdown payload and after the closing tag.

**Rationale**: [GitHub's formatting guide](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections)
documents `open` for this purpose. The [live answer](spec.md#clarifications)
requires the toggle. This is a rendering choice, not a stored user preference.

**Alternatives**: A fixed heading removes the toggle. Changing only the
attribute leaves evidence and questions between the tables.

## Move the whole ledger in the shared renderer

**Decision**: Move the feature-only disclosure immediately after the summary
in `tooling/ci/status_block.py:render`. Keep the existing ledger payload.

**Rationale**: Both `--new` and `--number` call `build_block`, which supplies
the ledger after continuation handling. The `SDD gates` workflow already
calls `--number` in `.github/workflows/sdd-gates.yml`. The ledger producer,
`render_status` in `tooling/speckit/extensions/agentic/scripts/python/gates.py`,
includes context, seven core rows, an optional Review triage row and
applicable question or pause guidance. The separate actual questions and
reply instructions in `render` belong outside the toggle.

**Alternatives**: Rebuilding just seven rows would lose context and optional
notes. A second workflow formatter would drift, and editing a PR by hand
would not last through refresh.

## Verify structure and visible behavior separately

**Decision**: Extend `StatusBlockTest` and measure GitHub-rendered examples.

**Rationale**: The mobile test currently expects revision evidence immediately
after Changes and a closed disclosure at the end. Its fake GitHub transport
can check exact writes without changing a live PR. Source assertions alone
cannot establish whether a table renders, wraps or toggles on a small screen.

**Alternatives**: A new browser dependency or custom styling would test a
different environment from a GitHub description. Use the existing browser
and unmodified GitHub styling instead.
