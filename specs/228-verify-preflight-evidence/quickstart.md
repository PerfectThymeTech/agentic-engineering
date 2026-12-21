# Validate ordinary recovery after implementation

Use Python 3, Git and the repository's installed Spec Kit version on a
clean disposable copy of the reviewed revision. Run from its root. The
new module below is planned, not present at design time.

```sh
specify extension add --dev tooling/speckit/extensions/agentic --force
python3 -m unittest tooling.tests.test_ordinary
python3 -m unittest tooling.tests.test_gates.GatesLedgerTest tooling.tests.test_auto_continue tooling.tests.test_checkpoint_replay
```

Require byte parity of extension Python sources and installed modules.
Use a temporary bare remote and disposable worktrees only. The tests
launch `.specify/extensions/agentic/scripts/python/ordinary.py` in
separate processes for every [event](contracts/ordinary.md), using
recorded or synthetic native response shapes and the real local Git
history. No network, dispatch, publication to GitHub or live experiment.
Do not count replay as native authentication.

1. Verify `resume` then `before` for an approved task without context or
   credit data. Expect exit 0, ordinary `consistent` only. Repeat with
   stale and favorable readings. Change one mandatory fact between
   processes, including refusal, stale attempt, replacement writer,
   untrusted approval, base rename, failed or rerunning check, wrong merge
   parents and missing pages. Expect exit 1, reason, actor and no write.
2. At 12 minutes respect the ordinary timer; below it stop new work.
   Compare safe `save` with a dirty tree, altered tip and lost ownership.
   Interrupt before push and after fixture acceptance. Check `confirm`,
   discard the checkout, resume and verify exactly the [expected IDs](data-model.md#recovery-transitions).
   Read both status formats with missing observations. Assert no repeat
   publication, no duplicate completion and no write on takeover.
3. Test phase end, tasks ten/eleven, requests eight/nine, no progress,
   duplicate wakes and convergence pass five across restarts. Compare
   the [18-task traces](spec.md#measurable-outcomes) with and without
   interruption, overlapping jobs and incomplete timing records.
4. Keep the existing selector rejection and offline refusal green.
   Record the exact revision, commands, outcomes and evidence limitations
   in ledger history or on the PR. If the host cannot independently verify
   ownership, report that gap; do not claim positive cloud admission or
   enable #244.
