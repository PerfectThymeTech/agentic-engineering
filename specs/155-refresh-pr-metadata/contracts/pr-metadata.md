# PR metadata contract

## Creation

`python3 tooling/ci/status_block.py --ledger-dir DIR --new feat` (or `fix`)
prints a proposal without writing to GitHub. Use a scope from the feature
slug without the numeric prefix and a single-line description from the spec
title. The PR skill supplies the issue kind, preserves the repository template
and adds stage-neutral intent. Include:

1. `Closes #N` on the first line.
2. The explanation and exactly one `<!-- sdd-status:start -->` through
   `<!-- sdd-status:end -->` pair containing the generated snapshot.
3. Author content, checklist, continuation guidance and any Copilot suffix.
4. A dedicated `<!-- sdd-refs -->` line immediately followed by `Refs #N`
   as the last nonblank line.

## Refresh

Keep `--number N --ledger-dir DIR` and `GITHUB_REPOSITORY`,
`GITHUB_SERVER_URL`, `GH_TOKEN` compatible. A read-only preview must not
patch. Read the open PR, verify revision and issue, generate against that
snapshot, re-read before a changed write, and patch only owned content.
Preserve a custom title. Move an exact owned footer after a newly appended
suffix, never arbitrary author references. Legacy status-only PRs get an
advisory preview in the block, not title or footer changes. Skip unmarked,
ambiguous or conflicting input. Never manufacture `Closes` on assessments.

Show stage/round, progress, next action and change scope on separate lines,
then revision/check links, questions and artifact links, then the collapsed
ledger. Open questions take precedence over a generic action, escalation
over ordinary review, and the existing continuation decision over a manual
pause hint. Unavailable evidence is explicit. Keep assessment rendering.

No effect on readiness, gates or reviews. No write for unchanged output,
closed or foreign PRs or a detected race. Surface errors through a diagnostic,
not a false success. The gate workflow's refresh remains non-blocking.
