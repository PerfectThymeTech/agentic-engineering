# Contract: Main SDD description

For a feature or bug, the first block under `### SDD status` is a
GitHub Markdown table with this shape (values vary):

| Field | Status |
| --- | --- |
| **Stage** | Review · round 1 |
| **Tasks** | 9/9 |
| **Next** | Reviewers: review this revision |
| **Changes** | 10 feature artifacts · 4 test paths · 8 other paths |

- A blank line separates the table from adjacent content. No bullet copy
  of the summary remains. The two columns have four data rows even when
  a value includes a literal pipe, backslash, CR, LF or CRLF.
- Literal text remains readable without introducing Markdown blocks.
  A review discussion remains a working link and `@copilot continue`
  remains inline code. Preserve [value semantics](../data-model.md).
- Keep revision/check evidence, artifacts, open questions and reply
  instructions below the table when applicable. Preserve any legacy
  advisory. Keep the full ledger and its existing continuation guidance
  under the initially closed **Gate details** disclosure.
- Do not change title, checklist, attribution, reference handling, marker
  boundaries, exit behavior or the proposal JSON shape. No table is added
  to assessment output. Retain all existing refresh skip conditions.
