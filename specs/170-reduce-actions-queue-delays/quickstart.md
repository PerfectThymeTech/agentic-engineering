# Validate the sweep offline

Run from the repository root with Python 3, Git, Bash, Go and the existing
harness tools. Do not dispatch a live workflow, post test comments or start
an agent. The tests use synthetic events, mocked GitHub calls and fake time.

```bash
python3 -m unittest discover -s tooling/tests -p 'test_sweep_replay.py' -v
python3 -m unittest discover -s tooling/tests -p 'test_gates.py' -k TriageSweepTest
python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py'
python3 tooling/ci/check_action_pins.py
go run github.com/rhysd/actionlint/cmd/actionlint@914e7df21a07ef503a81201c76d2b11c789d3fca .github/workflows/sdd-triage-sweep.yml .github/workflows/sdd-continuation-wait.yml
git diff --check origin/main...HEAD
```

1. Compare the baseline and proposed [metrics](contracts/sweep.md#measurement).
   Include a burst with a running publication, overlapping independent PRs,
   a shared SHA, irrelevant events, missed requests and genuine decisions.
   Confirm identical required effects, fewer runs, allocations and wait
   seconds, and one allocation for a numbered sweep.
2. Exercise invalid input, opt-out, fork, stale head, duplicate dispatch,
   changed identity, unavailable history, human takeover and delayed listing.
   Expect no new authority or duplicate publication. A disabled or repeated
   continuation wait must take no runner.
3. Verify the twenty-second review limit, early completion, a stale timeline,
   timeout and both shutdown races with no later activity. Expect one trusted
   continuation within one simulated minute of completion in each race.

The broader Linux [CI workflow](../../.github/workflows/ci.yml) runs
`python3 -m unittest discover -s tooling/tests -v` with its pinned dependency
review fixture, ShellCheck on the harness scripts, PSScriptAnalyzer on
`tooling`, action pin checks, actionlint on non-lock workflows and
`gh aw compile --validate --no-check-update` with a clean lock diff. No
agentic source or compiled workflow should change. Record unavailable
prerequisites separately from results; local replay does not establish
live GitHub scheduling behavior.
