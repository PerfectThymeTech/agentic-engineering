# Validate the trigger audit

From the repository root with Python 3, use synthetic data only. No tokens,
live dispatch or network access are needed for the focused tests.

```sh
python3 -m unittest tooling.tests.test_sweep_replay -v
python3 -m unittest tooling.tests.test_actions_latency -v
python3 -m unittest tooling.tests.test_gates.TriageSweepTest tooling.tests.test_auto_continue tooling.tests.test_continuation_wait -v
python3 -m unittest tooling.tests.test_ci_recovery tooling.tests.test_ci_recovery_github -v
```

Check the #201 comparison independently:

```sh
python3 tooling/repo/actions_latency.py --repo example/project \
  --window 2026-12-16T10:00:00Z 2026-12-16T11:00:00Z \
  --compare 2026-12-16T11:00:00Z 2026-12-16T12:00:00Z \
  --replay tooling/tests/fixtures/actions_latency/comparison.json
```

Expect three started jobs and 29 runner-seconds per push on both sides.
Unavailable intervals are not zero. This checks measurement conventions,
not #204 savings.

## After implementation

Repeat the sweep tests and compare the same scenario rows against the
[contract](contracts/comparison.md). Ignore test harness wall time.

- Confirm six triages, one notice and two relays in the original nine
  outcomes. Suppressing a notification must not erase the underlying fact.
  Check that two PRs on one SHA are both discovered even with no PR hints.
- Compare a job skip with a prevented creation. Confirm a lost or cancelled
  substitute exposes missing work, and a stale head or human stop prevents a
  write. Test the same cases with late reviews, missed conflict-era requests,
  grouped and inline replies, and review enforcement active and inactive.
- For an action without a deadline, accept +60 seconds and reject +61
  even if median delay improves. Do not extend the 20-second review check,
  ten-minute wait and final check, five-minute shutdown wait, one-minute
  relay or next-observation CI limits at 20 minutes and two hours.
  Disabled CI recovery does nothing; enabled recovery sees failures and
  clean completions. Queue revisions never start PR work.
- Compare the final workflow to the decision. If nothing qualifies, confirm
  no filter changed and each missing #205 handoff is documented. Otherwise
  verify the exact filter, both avoided counts and how to undo it.

## Existing harness

[CI](../../.github/workflows/ci.yml) runs `python3 -m unittest discover -s tooling/tests -v`
with its dependency-review fixture, `python3 tooling/ci/check_action_pins.py`,
`shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
`Invoke-ScriptAnalyzer -Path tooling -Recurse -Severity Error,Warning`,
`go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color "${files[@]}"`
with CI's pinned ref and non-lock workflow list, and
`gh aw compile --validate --no-check-update` with no generated drift.
Use CI's configured environment for these checks. Project checks have no
additional build. Require green checks before merge.
