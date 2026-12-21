# Research: same-revision acknowledgments

## Delivery 1: what can be checked offline?

**Decision:** Replay recorded evidence in a separate, non-publishing command
against `main` at `d2e215c`. Treat findings as conditional on the snapshot,
not authenticated claims about GitHub today. Keep the output out of live gates.

**Why:** [The parser and selection rules](../../tooling/ci/triage_decisions.py#L255-L286)
can use recorded access and an existing index. In contrast, the
[sweep dispatcher](../../tooling/ci/triage_sweep.py#L818-L851) can read
runs and rotate failed claims. The [reply check](../../tooling/ci/triage_sweep.py#L296-L305)
requires bot identity and the last footer, but [completion text](../../tooling/ci/triage_decisions.py#L87-L101)
alone cannot establish full checkout identity or resolution. Use explicit
recorded run and job observations instead.

**Rejected:** A workflow summary changes live behavior (Q11). Inferring
thread identity from review prose could suppress valid independent results
(Q13). Mutating ambiguous claims conflicts with #253 (Q14).

## Historical research: deferred integration only

The remaining notes describe the earlier publisher proposal. They are not
Delivery 1 instructions or prerequisites.

### Where can the model be skipped?

**Decision:** Use the existing triage lock and its inline Python snapshot
on the default-branch workflow. Keep the sweep as a dispatcher and index
owner. Route eligible native-event work to that trusted workflow rather
than publishing from a PR revision.

**Why:** [The lock](../../.github/workflows/sdd-review-triage.md#L668-L701)
already fences the PR, captures checks and waits for its opening gate
run. Its token can read Actions run evidence and write review threads,
but has no contents permission. [Activation and agent](../../.github/workflows/sdd-review-triage.md#L1516-L1528)
already depend on `run_agent`. `finish` releases the lock even after a
failure. A dispatch is not a model request.

**Rejected:** Calling a cheap model still incurs a request. Running before
the lock races event triage. Downloading Python from the PR is untrusted;
fetching private repository files in the lock would need new permissions.
Do not import code from a gate run or its artifacts.

### What establishes proof or completion?

**Decision:** Join an authenticated finding-specific triage review record
to re-read passing jobs for the exact tested head. Keep this distinct from
the new instruction and confirmation of each write. Preserve the original
selection fingerprint in the existing claimed index, not a second store.

**Why:** [Q1 and Q4](spec.md#clarifications) require prior proof and
whole-group validity. [View.choose](../../tooling/ci/triage_decisions.py#L255-L285)
binds the code to the full context. Even triage's own reply changes that
context. [The sweep](../../tooling/ci/triage_sweep.py#L697-L773) already
joins original responses to thread history. Its authenticated footer test
is necessary but does not, by itself, prove the fix or a resolution.

**Rejected:** A green job can have tested the merge ref. A handoff,
short SHA, copied text, unverified index or closed thread alone cannot
establish the link. Issuing a new command on retry or ignoring changed
unselected entries would defeat the single-use rule.

### Which changes belong in Git?

**Decision:** Reconstruct round history from authenticated summaries and
receipts; keep design records in Git. Enforce the restriction on actual
proposed commits before safe outputs, not just in the prompt.

**Why:** [The #216 job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50036283945/job/154254686832)
failed to replay `0565259` (record round 3) against `9e22d74` in the
feature ledger. The conflict canceled later outputs. The lock already
counts [round summaries](../../.github/workflows/sdd-review-triage.md#L1378-L1383);
[the publication guard](../../.github/workflows/sdd-review-triage.md#L592-L624)
runs after detection. Preserve its ordering and existing tokens.

**Rejected:** Rebasing a counter change still creates a competing writer.
Trusting only a prompt or a claimed file list does not constrain the patch.
Counting workflow starts double-counts retries and includes skipped jobs.

### Integration baseline

Plan against `7f46fc7`. [#185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185)
is still open: recheck its merged finding identity, receipt and blocker
contracts before implementation. A body-only finding is not a thread.
Preserve [#181](https://github.com/PerfectThymeTech/agentic-engineering/issues/181)'s
ownership of escalation thresholds, #165's writer exclusions and #206's
refresh scheduling. Do not assume any open proposal is deployed.
