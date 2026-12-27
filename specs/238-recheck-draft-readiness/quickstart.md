# Offline validation

From the repository root with Python 3, use the existing fake GitHub
transport and a controlled clock. No live PR, token, dispatch or real sleep
is needed. After approval, first run the new regression against the old
implementation and confirm failure at the missing targeted recheck.

```sh
python3 -m unittest tooling.tests.test_readiness tooling.tests.test_sweep_replay -v
python3 -m unittest tooling.tests.test_continuation_wait tooling.tests.test_auto_continue -v
python3 tooling/ci/check_action_pins.py
```

1. End the last sweep at second 0 with an activity wait. Finish the cloud
   run at +8 and its timeline activity at +10 without another push. Withhold
   scheduled recovery, deliver unrelated completions and follow only the
   recorded dispatch and successful job result. Compare a separate manual
   control. Both must keep the changed-source PR in draft with one updated
   notice and the same verified script line in the PR status after refresh.
2. Repeat with trusted unchanged sources. Expect one ready call, independent
   proof of starts and no duplicate requests under overlapping recovery.
3. Replay the [contract](contracts/recheck.md) with stale or malformed
   identities, lost receipts, a new writer, head changes, each hold, revoked
   approval and failed checks. Expect no unsafe writes or rearmed wait.
4. Keep activity visible for 300 seconds, including slow reads. Expect no
   further polling; finish and verify ordinary recovery still works.

For final validation use CI's complete harness and pinned actionlint step
(`.github/workflows/ci.yml`, excluding generated locks):

```sh
python3 -m unittest discover -s tooling/tests -v
ACTIONLINT_REF=914e7df21a07ef503a81201c76d2b11c789d3fca
go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color .github/workflows/sdd-triage-sweep.yml
```

Capture observed results in ledger history, not in the approved task text.
