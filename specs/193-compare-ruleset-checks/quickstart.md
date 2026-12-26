# Verify the ruleset report

From a trusted checkout root with Python 3.10+, after implementation:

```bash
python3 -m unittest tooling.tests.test_doctor -v
git diff --check
```

The fixtures replace external commands and use temporary files. No login,
network, settings changes or dependency installation are required. Compare
the captured output and exit codes against the [report contract](contracts/report.md)
with other checks passing unless indicated:

| Fixture | Expected result |
| --- | --- |
| #188 snapshot | Only `Dependency review` missing; 1 |
| Split repository and inherited rules across pages on `release/current` | Exact match; 0 |
| Complete empty target | All four missing; 1 |
| Absent local rule, empty local list, or failed later page | Unknown with guidance, no differences; 0 |
| Extra check or stricter provider only | Verified addition; 0 |
| Replacement provider or simultaneous missing and extra checks | Both directions on separate lines; 1 |
| Unrelated failure plus an unknown or stronger policy | Earlier failure preserved; 1 |
| Invalid arguments | Usage error; 2 |

For a manual smoke check, run `python3 -I tooling/repo/doctor.py` and confirm
no branch comparison. Only with existing GitHub CLI access and an explicit
target, optionally run `python3 -I tooling/repo/doctor.py --github --repo OWNER/REPO`
using the actual repository name. Compare the reported branch and sources
against the active repository and inherited rules in GitHub. Inspect other
failures before interpreting the total exit status. Do not edit policy to
recreate a fixture. Use offline tests for compilation and combined mode.
