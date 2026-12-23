# Contract: independent review checklist (FR-018)

The repository's usual review agents and the maintainer who merges check these
items. The author of the check doesn't tick them.

## Identity binding

- [ ] Starts are matched by event node ID, actor account ID and the Bot actor
  type, never by login, count or time alone.
- [ ] The trusted actor constants are GitHub Actions' bot, and the tests pin
  them.
- [ ] The authorization author is bound by account ID across the comment and
  the permission lookup.

## Isolation

- [ ] The workflow has only `workflow_dispatch`, runs only on the default
  branch, attempt 1, with read permissions only.
- [ ] No pull request code or input is executed. The input goes through `env`
  and must be digits.
- [ ] No existing reader, gate, triage or sweep file changed (FR-015).

## Budgets

- [ ] Each limit in FR-009 is checked before every request, and tests reach
  each one.
- [ ] Nothing retries, and no limit can be raised at run time.

## Sanitized output

- [ ] Every path prints exactly one line from [output.md](output.md).
- [ ] Tests feed hostile values (logins, IDs, tokens, bodies) and find none of
  them in the output.
