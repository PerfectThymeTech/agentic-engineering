# Terminal contract

`python3 -I tooling/repo/doctor.py --github --repo OWNER/REPO` adds the
comparison to the existing report, also when combined with `--compile`.
Neither `--repo` alone nor `--compile` alone enables it.

One line per applicable outcome, using existing status prefixes. List all
affected checks and known restrictions on that line. `VERIFIED` confirms
the stated finding, not necessarily a match. Illustrative mixed report:

```text
FAILED   main: missing required checks: "Dependency review" (any provider) - verify default-branch rules in Settings > Rules > Rulesets
VERIFIED main: additional or stricter requirements: "Legal review" (provider 42) - confirm inherited policy with the organization owner
```

Other examples, each from a separate run:

```text
VERIFIED release/current: required checks match exactly
FAILED   main: missing provider restriction: "Build" (expected 42, actual any) - verify the required check source in Rulesets
UNKNOWN  main: no local required checks declared - verify the checkout's tooling/repo/rulesets/main.json
UNKNOWN  main: effective rules unavailable - check branch rules and read access with an administrator
UNKNOWN  default branch unavailable - verify the target repository and its default branch
```

Combine missing checks and missing pins into one missing line if both occur.
An alternative provider produces both missing and additional findings.
Use fixed reasons, quote check names and escape unsafe display characters;
never print raw responses, stderr, credentials or unrelated metadata.
`FAILED` anywhere yields exit 1, otherwise 0; invalid arguments remain 2.
No line claims a job ran, a particular PR can merge, or classic protection
was evaluated.
