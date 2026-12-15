# Offline validation

From the repository root with Python 3, Git and Go available, run:

```bash
python3 -m unittest discover -s tooling/tests -p 'test_*continu*.py' -v
python3 -m unittest discover -s tooling/tests -p 'test_gates.py' -k Triage
python3 tooling/ci/check_action_pins.py
go run github.com/rhysd/actionlint/cmd/actionlint@914e7df21a07ef503a81201c76d2b11c789d3fca .github/workflows/sdd-triage-sweep.yml .github/workflows/sdd-continuation-wait.yml
```

The new regression must fail first because an active session gets no
follow-up. With the fix, simulated observations at -146/-117 and -36/-20
seconds each yield a single wait, then one request (3/8 and 8/8) within
60 seconds of visible completion without another external event. Mock all
GitHub calls and advance time without sleeping.

Verify no duplicate or early writes on repeated checks, manual requests,
new work, a changed branch or head, open questions, loss of approval,
disabled settings, competing review, cap, stall, unverified data or timeout.
Verify unrelated pushes never wait, waiting stops by 300 seconds, no
dispatch chain renews it, and existing triage remains available. No live
comments, workflow dispatches, deployments or adopter changes.
