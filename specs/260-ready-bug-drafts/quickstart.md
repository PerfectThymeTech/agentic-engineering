# Quickstart: validate bug-draft readiness

Run everything from the repository root. No network or token is needed;
the tests replay GitHub with offline fixtures.

## 1. Regression suite

```bash
python3 -m unittest discover -s tooling/tests -p 'test_readiness.py' -v
```

Expected: every test passes, including:

- the candidate check accepts a `bug` closing issue and still rejects
  none, `assess:idea` and an ambiguous feature directory;
- a converged `copilot/*` draft closing a `bug` (plus `sdd:triage`) issue
  is promoted exactly as the feature fixture is;
- a converged draft whose closing issue has neither request-type label,
  or has `assess:idea`, gets **Manual action required** with the `issue`
  reason in both the summary and the PR status, and is not promoted;
- closed, local, exempt and paused cases stay silent;
- a draft made ready at the `issue` PATCH boundary gets exactly one body
  PATCH, no cleanup write and no tracking notice, and the summary-only
  race line; a moved revision, an edited or moved notice, a failed or
  unusable post-write read (including one missing a compared revision field) or a PATCH that raised gets the neutral line
  instead.

## 2. Full tooling suite

```bash
python3 -m unittest discover -s tooling/tests
```

Expected: no regressions elsewhere (status block, notify, gates).

## 3. Live check after merge (maintainer)

1. Let a cloud SDD bug converge with every gate passed and mandatory checks
   green.
2. Run **Actions → SDD triage sweep → Run workflow** on the default branch
   with `pr=<number>`.
3. Expect the PR to leave draft and the status to show **Ready**. For a draft
   whose issue lacks both request-type labels, expect **Manual action
   required** naming the closing issue type.
