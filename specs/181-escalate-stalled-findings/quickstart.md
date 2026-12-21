# Validate per-finding escalation

After implementation, from the repository root on Linux with Python 3,
Node, Bash and the CI-pinned `gh aw` CLI, use the existing offline mocks.
No live comments, model calls, branch pushes or permission changes.

```bash
python3 -m unittest tooling.tests.test_triage_decisions tooling.tests.test_sweep_replay
python3 -m unittest tooling.tests.test_gates.TriageWorkflowTest \
  tooling.tests.test_gates.TriageSweepTest tooling.tests.test_gates.NotifyTest
```

Compare the **sets of IDs, actions, evidence and next actors**, not just
counts, across pre-check, locked snapshot, guard, sweep, index, notice
and gates where applicable. Use the [contract](contracts/triage.md).

| Replay | Expected observation |
| --- | --- |
| Same new routine defect in rounds 1, 4, 20; repeat with security-sensitive work | Identical disposition and tier within each set; security still strong. |
| Duplicate reports, rename, failed pre-push assertion, two more distinct failed corrections, reopening | Three failures total; no fourth repair. Delayed stale evidence and repeated checks add none. |
| Substitute the starting checkout, wrong attempt or unrelated assertion for the matching CI job | Unknown, not a failure or refund. Stop and name the missing evidence. |
| Reversal, protected change, intent, uncertain identity, missing proof | Stop on first evidence of each; show one next action. No false success on partial or spoofed history. |
| 29 evaluations, one no-fix retry, overflow, explicit decisions | Exactly 30; no automatic evaluation 31. Authorized instructions still processed; overflow visible. |
| Replay a fully stopped batch with no agent, then add one authorized instruction | One durable audit per stop, linked index rows and matching blockers. Only the instruction proceeds. |
| Late fix, stalled item, answered item and scope change together | Independent outcomes; no dropped decisions. Verify body/inline overlap after #185. |
| Change head or writer before publication; interrupt after push, reply, resolution, index edit or notice | No stale consent or duplicate effect. Outstanding required work still blocks; recover missing effects only. |
| Cancel after verifying intent, before or after sending; hide the receipt until the next sweep | Show uncertainty for those keys only. No second send; late receipt settles delivery without changing the gate. |
| Repeated inline `sdd:remind`, edit, quote, grouped or unauthorized request; then material change | One reminder for the unchanged eligible thread, none for invalid input. Same pending decision and gate; one new delta for the change. |

Replay identical histories against a test-only old cutoff baseline and
the proposed behavior. Count distinct prompts by finding and decision
transition, separating cutoff-only, actual ambiguity, other safety stops,
budget and unknown; report reminders separately. For one new verifiable
finding and one scope decision in round four, expect cutoff-only **1 → 0**
and actual ambiguity **1 → 1**. Record observed counts and limitations in
ledger history, not as predictions based on the consumer sample.

For final verification follow [CI](../../.github/workflows/ci.yml), including
its dependency-review fixture, ShellCheck, PSScriptAnalyzer and pinned Go
actionlint invocation for non-lock workflows. Regenerate the triage lock
with the pinned compiler, then check for drift from the committed result:

```bash
python3 -m unittest discover -s tooling/tests -v
python3 tooling/ci/check_action_pins.py
gh aw compile --validate --no-check-update
git status --porcelain -- .github/workflows .github/aw
```

Expect passing tests, valid pins and no generated changes on recompilation.
Report unavailable prerequisites separately from failed assertions.
