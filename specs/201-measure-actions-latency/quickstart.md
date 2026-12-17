# Validation guide: Actions latency

After implementation, run from the repository root with Python 3. The
deterministic comparison needs neither credentials nor network access.

```sh
python3 -m unittest tooling.tests.test_actions_latency -v
python3 tooling/repo/actions_latency.py --repo example/project \
  --window 2026-12-16T10:00:00Z 2026-12-16T11:00:00Z \
  --compare 2026-12-16T11:00:00Z 2026-12-16T12:00:00Z \
  --replay tooling/tests/fixtures/actions_latency/comparison.json
```

Repeat for identical Markdown. Check 12/4 and 6/2 both yield 3 jobs per
push. Verify the review's 180 and 480 seconds and a pause's 60 and 300
seconds appear separately. Find a spillover retry under its original run,
not as a new run. Check unavailable evidence never appears as measured zero.
The [contract](contracts/report.md) defines the input and output.

For live use, with existing GitHub CLI read access, substitute an accessible
repository and recent UTC bounds. For example, to inspect the issue sample:

```sh
python3 tooling/repo/actions_latency.py --repo PerfectThymeTech/agentic-engineering \
  --window 2026-12-16T22:17:20Z 2026-12-17T00:17:20Z
```

Inspect a slow job via its link. Compare job creation, start and finish,
not workflow start. Expect gaps if records expired or permissions are
limited; live totals are not a fixture. No writes or extra grants are needed.

Before deciding, match workflow, event, job, attempt and workload coverage.
Retain an optimization only if equivalent comparisons support the intended
benefit without losing required handoffs. Investigate gaps before diagnosing
a regression. For a confirmed regression, revert the optimization through
a separate reviewed change and repeat with comparable windows. The report
itself neither reverts changes nor establishes causation.
