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

## First regression

Start with two approved, ordered tasks in the same phase. Publish the
tested first task and its tick to the fixture remote, drop the response
and discard the checkout. With a fresh synced checkout, a valid ordinary
timer and mandatory observations but **no optional telemetry**, run the
installed `resume` subprocess. Expect exit 0, `consistent`, only the
first ID confirmed and only the second ID in scope and next. Assert no
repeat work or publication. A successful `status` alone cannot pass.

## Host and installed checks

Exercise the [host procedure](contracts/ordinary.md#host-verification)
with separate recorded host and GitHub reads around the installed child.
Assert two independent reads for each eligible resume, before and save.
Keep the child input valid while removing the host binding, replaying a
different assignment or changing ownership, attempt, approval, checks
or a tip on the final read. Even a consistent child must not permit work
or preservation. Require inspection only, a reason and the next actor.
Check the positive control with matching observations and no side effects.

Record the native source contract and independently verifiable provenance
separately from fixture outcomes. If only public correlations or replay
are available, report **host binding unavailable**, not cloud success.
Without a provider (the shipped default), host `resume`, `before` and
`save` must each return `stop`, a reason, the maintainer and no task
(SC-006). Live host integration waits for verified native publisher
identity, an [activation prerequisite](research.md#activation-prerequisites).

```sh
python3 - <<'EOF'
import sys
from pathlib import Path
sys.path.insert(0, "tooling/ci")
import ordinary_host
feature = Path("specs/228-verify-preflight-evidence")
for result in (ordinary_host.resume(feature), ordinary_host.before(feature, "T010"),
               ordinary_host.save(feature, "T010")):
    assert (result["result"], result["actor"], result["task"]) == ("stop", "maintainer", None), result
    assert result["reason"] == "Native host binding unavailable; inspect only", result
print("inspection only")
EOF
```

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
   Add a base integration after confirmed work: accept the exact clean
   merge; stop for the maintainer on extra content or a resolved conflict.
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
